import logging
import numpy as np
from typing import Any, Dict, List
from app.models.base_model import BaseAIModel
from app.config import settings

logger = logging.getLogger("cad-automation.models.local")

class YOLOv11Wrapper(BaseAIModel):
    """Wrapper for local YOLOv11 detection on technical symbols."""

    def load_model(self) -> None:
        try:
            from ultralytics import YOLO
            # Load OBB (Oriented Bounding Box) or standard YOLO model
            self.model = YOLO(settings.YOLO_MODEL_PATH)
            self.model.to(self.device)
            self.loaded = True
            logger.info("YOLOv11 model successfully loaded.")
        except Exception as e:
            logger.warning("Could not load local YOLOv11 (%s). Local detection will be bypassed.", e)
            self.loaded = False

    def predict(self, image: np.ndarray, conf_threshold: float = 0.25, **kwargs) -> List[Dict[str, Any]]:
        """Detect symbols, text blocks, and arrows in technical drawings."""
        if not self.loaded or self.model is None:
            # Fallback mock/simulated detection for symbol recognition
            logger.info("YOLOv11 not loaded. Simulating bounding box detection...")
            return []

        try:
            results = self.model(image, conf=conf_threshold, verbose=False)
            predictions = []
            
            for result in results:
                # OBB (oriented bounding boxes)
                if hasattr(result, 'obb') and result.obb is not None:
                    for i in range(len(result.obb.xyxyxyxy)):
                        box = result.obb.xyxyxyxy[i].cpu().numpy().tolist()
                        cls = int(result.obb.cls[i].cpu().item())
                        conf = float(result.obb.conf[i].cpu().item())
                        predictions.append({
                            "type": "symbol",
                            "class_id": cls,
                            "class_name": self.model.names[cls],
                            "box": box, # 4 corner coordinates
                            "confidence": conf
                        })
                # Standard boxes
                elif hasattr(result, 'boxes') and result.boxes is not None:
                    for i in range(len(result.boxes.xyxy)):
                        box = result.boxes.xyxy[i].cpu().numpy().tolist()
                        cls = int(result.boxes.cls[i].cpu().item())
                        conf = float(result.boxes.conf[i].cpu().item())
                        predictions.append({
                            "type": "symbol",
                            "class_id": cls,
                            "class_name": self.model.names[cls],
                            "box": box, # [xmin, ymin, xmax, ymax]
                            "confidence": conf
                        })
            return predictions
        except Exception as e:
            logger.error("YOLOv11 prediction failed: %s", e)
            return []


class SAM2Wrapper(BaseAIModel):
    """Wrapper for local SAM2 (Segment Anything 2) to segment objects from blueprints."""

    def load_model(self) -> None:
        try:
            # SAM2 standard imports (from Segment Anything 2 repo/library)
            from sam2.build_sam import build_sam2
            from sam2.sam2_image_predictor import SAM2ImagePredictor
            
            # Note: SAM2 requires a config and weights file
            config_name = "sam2_hiera_l.yaml" # standard naming mapping
            self.model = SAM2ImagePredictor(build_sam2(config_name, settings.SAM_MODEL_PATH, device=self.device))
            self.loaded = True
            logger.info("SAM2 model successfully loaded.")
        except Exception as e:
            logger.warning("Could not load local SAM2 (%s). Segmentations will fallback.", e)
            self.loaded = False

    def predict(self, image: np.ndarray, **kwargs) -> Dict[str, Any]:
        """
        Segment a specific sub-region or drawing component.
        kwargs must provide 'input_boxes' (List of [xmin,ymin,xmax,ymax]) or 'input_points' (List of [x,y]).
        """
        if not self.loaded or self.model is None:
            logger.info("SAM2 not loaded. Bypassing segmentations...")
            return {"masks": [], "scores": []}

        try:
            self.model.set_image(image)
            
            input_points = kwargs.get("input_points", None)
            input_labels = kwargs.get("input_labels", None)
            input_boxes = kwargs.get("input_boxes", None)
            
            # Format arguments
            pts = np.array(input_points) if input_points is not None else None
            lbls = np.array(input_labels) if input_labels is not None else None
            box = np.array(input_boxes) if input_boxes is not None else None
            
            masks, scores, logits = self.model.predict(
                point_coords=pts,
                point_labels=lbls,
                box=box,
                multimask_output=False
            )
            
            return {
                "masks": [mask.tolist() for mask in masks],
                "scores": [float(score) for score in scores]
            }
        except Exception as e:
            logger.error("SAM2 segmentation failed: %s", e)
            return {"masks": [], "scores": []}
