import abc
import numpy as np
from typing import Any, Dict

class BaseAIModel(abc.ABC):
    """Abstract Base Class for AI Models used in visual CAD feature extraction."""

    def __init__(self, model_name: str, device: str = "cpu"):
        self.model_name = model_name
        self.device = device
        self.model = None
        self.loaded = False

    @abc.abstractmethod
    def load_model(self) -> None:
        """Initialize the model and load its weights into memory."""
        pass

    @abc.abstractmethod
    def predict(self, image: np.ndarray, **kwargs) -> Any:
        """Run model inference on the input image and return predictions."""
        pass

    def get_status(self) -> Dict[str, Any]:
        """Get status of the model."""
        return {
            "model_name": self.model_name,
            "device": self.device,
            "loaded": self.loaded
        }
