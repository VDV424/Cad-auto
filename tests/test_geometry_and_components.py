import unittest
import numpy as np
from app.geometry.features import FeatureDetector
from app.geometry.ortho_aligner import OrthoAligner
from app.geometry.primitives import PrimitiveExtractor, LineSegment, Circle, Arc
from app.cad.assemblies import AssemblyManager, AssemblyComponent
from app.cad.feature_tree import FeatureTree
from app.cad.cadquery_generator import CadQueryGenerator
from app.vision.annotation_parser import AnnotationParser
from app.vision.deskew import BlueprintDeskewer
from app.plugins.host import PluginConnectionManager, set_latest_active_model, get_latest_model, latest_active_model

class TestGeometryAndComponents(unittest.TestCase):
    def test_concentric_holes(self):
        circles = [
            {"center": (50.0, 50.0), "radius": 5.0},
            {"center": (50.5, 50.2), "radius": 10.0},
            {"center": (150.0, 150.0), "radius": 8.0},
        ]
        holes = FeatureDetector.detect_concentric_holes(circles)
        self.assertEqual(len(holes), 2)
        cbore = next(h for h in holes if h["type"] == "counterbore_hole")
        self.assertEqual(cbore["inner_radius"], 5.0)
        self.assertEqual(cbore["outer_radius"], 10.0)

    def test_detect_fillets_and_chamfers(self):
        lines = [
            {"p1": (0, 0), "p2": (10, 10), "length": 14.14, "angle": 45.0},
            {"p1": (0, 0), "p2": (100, 0), "length": 100.0, "angle": 0.0},
        ]
        arcs = [
            {"center": (20, 20), "radius": 15.0, "start_angle": 0.0, "end_angle": 90.0}
        ]
        res = FeatureDetector.detect_fillets_and_chamfers(lines, arcs)
        self.assertEqual(len(res["fillets"]), 1)
        self.assertEqual(len(res["chamfers"]), 1)

    def test_detect_patterns_circular(self):
        holes = [
            {"type": "simple_hole", "center": (100.0, 50.0), "radius": 5.0},
            {"type": "simple_hole", "center": (50.0, 100.0), "radius": 5.0},
            {"type": "simple_hole", "center": (0.0, 50.0), "radius": 5.0},
            {"type": "simple_hole", "center": (50.0, 0.0), "radius": 5.0},
        ]
        patterns = FeatureDetector.detect_patterns(holes)
        self.assertGreaterEqual(len(patterns), 1)
        self.assertEqual(patterns[0]["type"], "circular_pattern")

    def test_ortho_aligner(self):
        aligner = OrthoAligner()
        boxes = [(10, 10, 100, 100), (120, 10, 80, 100), (10, 120, 100, 80)]
        views = aligner.identify_views(boxes)
        self.assertIn("front", views)

        annotations = [
            {"category": "scale", "scale_factor": 1.0, "ratio": "1:1"},
            {"category": "depth", "value": 42.0, "text": "depth 42"},
        ]
        inferred = aligner.map_2d_to_3d(views, annotations)
        self.assertEqual(inferred["extrusion_depth"], 42.0)

    def test_primitives_extractor(self):
        extractor = PrimitiveExtractor()
        image = np.zeros((100, 100, 3), dtype=np.uint8) # BGR image
        image[20:80, 20:80] = 255
        result = extractor.extract_all(image)
        self.assertIn("lines", result)
        self.assertIn("circles", result)
        self.assertIn("arcs", result)

    def test_assembly_fasteners_parsing(self):
        manager = AssemblyManager()
        ocr_tokens = [
            {"text": "Bearing 6204"},
            {"text": "M10 Bolt"},
            {"text": "M10 Nut"},
            "Steel Shaft",
            {"text": "Spur Gear"},
        ]
        manager.parse_text_for_fasteners(ocr_tokens)
        bom = manager.generate_bom()
        self.assertGreaterEqual(len(bom), 4)

    def test_assembly_component_mates(self):
        comp = AssemblyComponent("p1", "bolt", "M8", 1)
        comp.add_mate("coaxial", "p2", {"offset": 0.0})
        d = comp.to_dict()
        self.assertEqual(d["part_id"], "p1")
        self.assertEqual(len(d["mates"]), 1)

    def test_annotation_parser_scale_zero_and_notes(self):
        parser = AnnotationParser()
        scale_res = parser.parse_text("scale 1:0")
        self.assertEqual(scale_res["category"], "scale")
        self.assertEqual(scale_res["scale_factor"], 1.0)

        note_res = parser.parse_text("Material: 6061-T6 Aluminum")
        self.assertEqual(note_res["category"], "note")

        chamfer_res = parser.parse_text("2x45 deg")
        self.assertEqual(chamfer_res["category"], "chamfer")

    def test_deskew_rotate_and_perspective(self):
        deskewer = BlueprintDeskewer()
        img = np.zeros((50, 50, 3), dtype=np.uint8)
        img[10:40, 10:40] = 255
        rotated = deskewer.rotate_image(img, 5.0)
        self.assertEqual(rotated.ndim, 3)

        warped = deskewer.correct_perspective(img)
        self.assertGreaterEqual(warped.shape[0], 1)

    def test_plugin_host(self):
        manager = PluginConnectionManager()
        set_latest_active_model({"job_id": "test", "cad_code": "import cadquery"})
        active = get_latest_model()
        self.assertEqual(active["job_id"], "test")

if __name__ == "__main__":
    unittest.main()
