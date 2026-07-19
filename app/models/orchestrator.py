import logging
import numpy as np
from typing import Dict, Any, List
from app.models.local_models import YOLOv11Wrapper, SAM2Wrapper
from app.models.remote_models import RemoteVLMConnector
from app.config import settings

logger = logging.getLogger("cad-automation.orchestrator")

class ModelOrchestrator:
    """Manages local and remote model registry, scheduling, and results aggregation."""

    def __init__(self):
        self.device = settings.DEFAULT_DEVICE
        
        # Instantiate model wrappers
        self.yolo = YOLOv11Wrapper("YOLOv11-SymbolOBB", device=self.device)
        self.sam = SAM2Wrapper("SAM2-Segmentor", device=self.device)
        self.remote_vlm = RemoteVLMConnector("Cloud-VLM", device=self.device)
        
        # Load models if configured to run local inference
        if settings.USE_LOCAL_INFERENCE:
            self.load_local_models()
        else:
            logger.info("Local inference disabled. Relying on remote VLM APIs.")
            
        self.remote_vlm.load_model()

    def load_local_models(self) -> None:
        """Trigger loading of local weights."""
        logger.info("Loading local AI model weights...")
        self.yolo.load_model()
        self.sam.load_model()

    def detect_symbols(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """Run symbol detection (YOLO)."""
        return self.yolo.predict(image)

    def segment_region(self, image: np.ndarray, **kwargs) -> Dict[str, Any]:
        """Run region segmentation (SAM2)."""
        return self.sam.predict(image, **kwargs)

    def analyze_blueprint(self, image: np.ndarray, prompt: str) -> str:
        """Run semantic analysis (VLM API)."""
        return self.remote_vlm.predict(image, prompt=prompt)

    def extract_structured_data(self, image: np.ndarray, schema_prompt: str) -> Dict[str, Any]:
        """Extract structured JSON metadata from the blueprint."""
        return self.remote_vlm.extract_structured_json(image, schema_prompt)

    def execute_complete_inference(self, image: np.ndarray) -> Dict[str, Any]:
        """Run all active model inferences sequentially and aggregate results."""
        logger.info("Starting complete AI model inference pipeline...")
        
        results = {
            "symbols": [],
            "segmentations": {},
            "vlm_summary": "",
            "structured_metadata": {}
        }
        
        # 1. Detect symbols & key points
        results["symbols"] = self.detect_symbols(image)
        
        # A single concise structured request avoids sending the same image twice.
        schema = (
            "Analyze the mechanical drawing and return one compact JSON object with: "
            "'material', 'assembly_parts', 'manufacturing_notes', 'dimensions', "
            "'tolerances', 'suggested_thickness_or_depth', and 'summary'. "
            "Use arrays with at most 12 concise entries and do not infer values that are not visible."
        )
        results["structured_metadata"] = self.extract_structured_data(image, schema)
        results["vlm_summary"] = results["structured_metadata"].get("summary", "")
        
        return results
