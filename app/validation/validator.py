import logging
from typing import List, Dict, Any

logger = logging.getLogger("cad-automation.validation")

class CADValidator:
    """Validate reconstructed CAD model parameters against original blueprint annotations."""

    def validate(self, original_annotations: List[Dict[str, Any]], 
                 generated_features: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compare actual model dimensions to expected blueprint OCR dimensions.
        Computes deviations for lengths, radii, hole positions, and tolerance boundaries.
        """
        logger.info("Computing dimension deviations...")
        
        deviations = []
        scores = []
        
        # Build reference lookup for generated parameters
        cad_params = {}
        for feature in generated_features:
            f_type = feature.get("type", "").lower()
            params = feature.get("parameters", {})
            
            if "sketch" in f_type:
                cad_params["width"] = params.get("width")
                cad_params["height"] = params.get("height")
            elif "extrude" in f_type:
                cad_params["depth"] = params.get("depth")
            elif "hole" in f_type:
                cad_params["hole_diameter"] = params.get("diameter", params.get("inner_radius", 0) * 2)
            elif "fillet" in f_type:
                cad_params["fillet_radius"] = params.get("radius")
                
        # Compare against OCR annotations
        for ann in original_annotations:
            cat = ann.get("category", "")
            val = ann.get("value", None)
            text = ann.get("text", "")
            
            if val is None:
                continue

            deviation_item = {
                "annotation_text": text,
                "category": cat,
                "expected": val,
                "actual": None,
                "deviation": 0.0,
                "status": "passed"
            }
            
            # Match parameters
            if cat == "diameter" or cat == "radius":
                expected_diameter = val if cat == "diameter" else val * 2
                actual_diameter = cad_params.get("hole_diameter", None)
                
                if actual_diameter is not None:
                    deviation_item["actual"] = actual_diameter
                    deviation_item["deviation"] = float(actual_diameter - expected_diameter)
                    # Check threshold (e.g. 0.5 mm or pixel equivalent)
                    if abs(deviation_item["deviation"]) > 1.0:
                        deviation_item["status"] = "deviation_detected"
                        scores.append(0.0)
                    else:
                        scores.append(1.0)
                        
            elif cat == "dimension":
                # Check major dimensions (width / height / depth)
                # Map based on text keywords if available, or compare against closest matching CAD dimension
                candidates = [cad_params.get("width"), cad_params.get("height"), cad_params.get("depth")]
                candidates = [c for c in candidates if c is not None]
                
                if candidates:
                    # Find closest CAD parameter
                    closest = min(candidates, key=lambda c: abs(c - val))
                    deviation_item["actual"] = closest
                    deviation_item["deviation"] = float(closest - val)
                    
                    if abs(deviation_item["deviation"]) > 1.5:
                        deviation_item["status"] = "deviation_detected"
                        scores.append(0.0)
                    else:
                        scores.append(1.0)
            
            if deviation_item["actual"] is not None:
                deviations.append(deviation_item)

        # Calculate general accuracy percentage
        accuracy = (sum(scores) / len(scores)) * 100.0 if scores else 100.0
        
        return {
            "overall_accuracy_score": accuracy,
            "deviations": deviations,
            "status": "valid" if accuracy > 90 else "repair_required"
        }
