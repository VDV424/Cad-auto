import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

from app.cad.cadquery_generator import CadQueryGenerator
from app.cad.exporters import CADExporter
from app.config import settings
from app.geometry.features import FeatureDetector
from app.geometry.ortho_aligner import OrthoAligner
from app.geometry.primitives import PrimitiveExtractor
from app.plugins.host import set_latest_active_model
from app.storage import JobStore
from app.vision.annotation_parser import AnnotationParser
from app.vision.deskew import BlueprintDeskewer
from app.vision.ocr_engine import OCREngine
from app.vision.preprocessor import ImagePreprocessor

logger = logging.getLogger("cad-automation.pipeline")

SUPPORTED_RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def _bounds_from_lines(lines: List[Dict[str, Any]]) -> Tuple[float, float]:
    if not lines:
        return 100.0, 100.0
    x_values = [point for line in lines for point in (line["p1"][0], line["p2"][0])]
    y_values = [point for line in lines for point in (line["p1"][1], line["p2"][1])]
    return max(max(x_values) - min(x_values), 1.0), max(max(y_values) - min(y_values), 1.0)


def _build_feature_tree(
    primitives: Dict[str, List[Dict[str, Any]]], features: Dict[str, List[Dict[str, Any]]], depth: float
) -> List[Dict[str, Any]]:
    width, height = _bounds_from_lines(primitives.get("lines", []))
    tree = [
        {"id": "op_1_sketch", "type": "Base Sketch", "parameters": {"width": width, "height": height}},
        {"id": "op_2_extrude", "type": "Extrusion", "parameters": {"depth": depth}},
    ]
    for index, hole in enumerate(features.get("holes", []), start=3):
        parameters = {"x": hole["center"][0], "y": hole["center"][1]}
        if hole["type"] in {"counterbore_hole", "threaded_or_counterbore_hole"}:
            parameters.update(
                {
                    "inner_radius": hole["inner_radius"],
                    "outer_radius": hole["outer_radius"],
                    "diameter": hole["inner_radius"] * 2,
                }
            )
            operation_type = "Counterbore Hole"
        else:
            parameters.update({"radius": hole["radius"], "diameter": hole["radius"] * 2})
            operation_type = "Simple Hole"
        tree.append({"id": f"op_{index}_hole", "type": operation_type, "parameters": parameters})

    offset = len(tree) + 1
    for index, fillet in enumerate(features.get("fillets", []), start=offset):
        tree.append(
            {
                "id": f"op_{index}_fillet",
                "type": "Fillet",
                "parameters": {"radius": fillet["radius"]},
            }
        )
    return tree


@lru_cache(maxsize=1)
def _ocr_engine() -> OCREngine:
    """Reuse the OCR model instead of loading it for every reconstruction."""
    return OCREngine()


def _extract_annotations(image: Any) -> List[Dict[str, Any]]:
    parser = AnnotationParser()
    ocr_tokens = _ocr_engine().extract_text(image)
    return [parser.parse_text(token["text"]) for token in ocr_tokens if token.get("text")]


def _generate_solid_exports(
    generator: CadQueryGenerator,
    primitives: Dict[str, List[Dict[str, Any]]],
    features: Dict[str, Any],
    inferred_3d: Dict[str, Any],
    script: str,
    job_id: str,
    store: JobStore,
) -> Dict[str, str]:
    script_path = settings.OUTPUT_DIR / f"{job_id}.py"
    script_path.write_text(script, encoding="utf-8")
    outputs = {"py": str(script_path)}

    try:
        shape = generator.build_workpiece(primitives, features, inferred_3d)
        for file_format in ("stl", "step"):
            path = Path(CADExporter.export_cad(shape, settings.OUTPUT_DIR / job_id, file_format))
            if path.exists() and path.stat().st_size > 0:
                outputs[file_format] = str(path)
    except (ImportError, Exception) as exc:
        store.append_log(job_id, f"CadQuery solid export notice ({type(exc).__name__}); generating lightweight 3D mesh for web simulation viewer.")
        try:
            from app.cad.mesh_fallback import MeshFallbackGenerator
            stl_path = settings.OUTPUT_DIR / f"{job_id}.stl"
            MeshFallbackGenerator().generate_stl(primitives, features, inferred_3d, stl_path)
            if stl_path.exists() and stl_path.stat().st_size > 0:
                outputs["stl"] = str(stl_path)
                store.append_log(job_id, "Generated 3D mesh simulation output for interactive viewport.")
        except Exception as fallback_exc:
            logger.warning("Fallback STL generation failed for job %s: %s", job_id, fallback_exc)

    return outputs


def _maybe_run_vlm(image: Any, enabled: bool, store: JobStore, job_id: str) -> Dict[str, Any]:
    if not enabled:
        return {"enabled": False, "reason": "local-first mode"}
    if not (settings.OPENAI_API_KEY or settings.GEMINI_API_KEY):
        store.append_log(job_id, "VLM analysis was requested but no provider key is configured.")
        return {"enabled": False, "reason": "no provider key"}

    from app.models.remote_models import RemoteVLMConnector

    store.append_log(job_id, "Running one budgeted cloud VLM analysis pass.")
    schema_prompt = (
        "Analyze this mechanical drawing. Return only a compact JSON object with keys: "
        "material, manufacturing_notes, dimensions, tolerances, and summary. "
        "Use at most 12 concise items across all arrays and do not infer unreadable dimensions."
    )
    try:
        result = RemoteVLMConnector("Cloud-VLM", device=settings.DEFAULT_DEVICE).extract_structured_json(
            image, schema_prompt
        )
        return {"enabled": True, "result": result}
    except Exception:
        logger.exception("VLM analysis failed for job %s", job_id)
        store.append_log(job_id, "VLM analysis was unavailable; deterministic reconstruction completed without it.")
        return {"enabled": False, "reason": "provider request failed"}


def process_job(job_id: str, store: JobStore, enable_vlm: bool = False) -> None:
    """Run the deterministic reconstruction path and record an honest job outcome."""
    job = store.get_job(job_id)
    if job is None:
        return

    try:
        drawing_path = Path(job["file_path"])
        if drawing_path.suffix.lower() not in SUPPORTED_RASTER_EXTENSIONS:
            raise ValueError("Only PNG and JPEG blueprints can be reconstructed in this build.")

        store.append_log(job_id, "Preprocessing and deskewing blueprint image.")
        preprocessor = ImagePreprocessor()
        corrected_image = BlueprintDeskewer().correct_perspective(preprocessor.read_image(str(drawing_path)))
        preprocessed = preprocessor.preprocess_image(corrected_image)

        store.append_log(job_id, "Extracting line, circle, and arc primitives.")
        primitives = PrimitiveExtractor().extract_all(preprocessed["cleaned"])
        detected_holes = FeatureDetector.detect_concentric_holes(primitives["circles"])
        edges = FeatureDetector.detect_fillets_and_chamfers(primitives["lines"], primitives["arcs"])
        features = {"holes": detected_holes, **edges}

        store.append_log(job_id, "Parsing OCR annotations and estimating extrusion depth.")
        annotations = _extract_annotations(preprocessed["color"])
        inferred_3d = OrthoAligner().map_2d_to_3d({}, annotations)
        depth = float(inferred_3d["extrusion_depth"])
        feature_tree = _build_feature_tree(primitives, features, depth)

        generator = CadQueryGenerator()
        cad_code = generator.generate_script(primitives, features, inferred_3d)
        outputs = _generate_solid_exports(generator, primitives, features, inferred_3d, cad_code, job_id, store)
        metadata = {
            "annotation_count": len(annotations),
            "primitive_counts": {name: len(values) for name, values in primitives.items()},
            "vlm": _maybe_run_vlm(preprocessed["color"], enable_vlm, store, job_id),
        }

        completed_job = store.update_job(
            job_id,
            status="completed",
            features=feature_tree,
            cad_code=cad_code,
            outputs=outputs,
            metadata=metadata,
            error=None,
        )
        store.append_log(job_id, "Reconstruction completed. Available exports reflect generated files only.")
        if completed_job:
            set_latest_active_model(
                {"job_id": job_id, "cad_code": cad_code, "features": feature_tree, "outputs": outputs}
            )
    except Exception as exc:
        logger.exception("Pipeline failed for job %s", job_id)
        store.update_job(job_id, status="failed", error=str(exc))
        store.append_log(job_id, f"Processing failed: {exc}")
