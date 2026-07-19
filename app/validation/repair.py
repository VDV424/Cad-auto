import logging
from typing import List, Dict, Any
from app.validation.validator import CADValidator

logger = logging.getLogger("cad-automation.repair")

class CADAutoRepair:
    """Auto-repair loop that corrects CAD parameters to align with blueprint constraints."""

    def __init__(self):
        self.validator = CADValidator()

    def repair_pipeline(self, original_annotations: List[Dict[str, Any]], 
                        feature_tree_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Run feedback repair loop. Adjusts parameters in feature tree to minimize dimension deviations.
        """
        logger.info("Executing CAD parameters validation loop...")
        
        # 1. Run validator
        report = self.validator.validate(original_annotations, feature_tree_data)
        
        if report["status"] == "valid":
            logger.info("Model is within acceptable tolerance. No repair needed.")
            return feature_tree_data

        logger.info("Deviations detected. Starting auto-repair loop. Accuracy: %.1f%%", report['overall_accuracy_score'])
        
        # Make a deep copy of feature data to tweak
        repaired_features = [
            {
                "id": f.get("id"),
                "type": f.get("type"),
                "parameters": f.get("parameters", {}).copy()
            }
            for f in feature_tree_data
        ]

        # 2. Apply snapping logic to eliminate offsets
        # For each deviation item, find the matching parameter and snap it directly to the blueprint value
        for deviation in report.get("deviations", []):
            if deviation["status"] == "deviation_detected":
                expected_val = deviation["expected"]
                cat = deviation["category"]
                
                logger.info(
                    "Repairing parameter: '%s'. Snapping actual %s to expected %s",
                    deviation['annotation_text'], deviation['actual'], expected_val,
                )
                
                # Iterate and adjust matching parameter values
                for f in repaired_features:
                    params = f["parameters"]
                    f_type = f["type"].lower()
                    
                    if cat == "diameter" and "hole" in f_type:
                        # Snap hole diameter
                        if "diameter" in params:
                            params["diameter"] = expected_val
                        elif "inner_radius" in params:
                            params["inner_radius"] = expected_val / 2.0
                            
                    elif cat == "radius" and "fillet" in f_type:
                        params["radius"] = expected_val
                        
                    elif cat == "dimension":
                        # Match closest parameter and update
                        for key in ["width", "height", "depth"]:
                            if key in params and abs(params[key] - deviation["actual"]) < 0.1:
                                params[key] = expected_val
                                break
                                
        # 3. Verify repaired parameters
        final_report = self.validator.validate(original_annotations, repaired_features)
        logger.info("Auto-repair complete. Final accuracy: %.1f%%", final_report['overall_accuracy_score'])
        
        return repaired_features
