import cv2
import numpy as np
from typing import Any, Dict

class ImagePreprocessor:
    """Preprocess blueprints, sketches, and drawings using OpenCV for downstream CAD parsing."""

    @staticmethod
    def read_image(image_path: str) -> np.ndarray:
        """Read image from path. Supports standard OpenCV path reading."""
        img = cv2.imread(str(image_path))
        if img is None:
            raise FileNotFoundError(f"Could not load image at path: {image_path}")
        return img

    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        """Convert BGR image to grayscale."""
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    @staticmethod
    def reduce_noise(gray_image: np.ndarray, diameter: int = 9, sigma_color: int = 75, sigma_space: int = 75) -> np.ndarray:
        """Apply Bilateral Filter to remove noise while keeping edges sharp (ideal for drawings)."""
        return cv2.bilateralFilter(gray_image, diameter, sigma_color, sigma_space)

    @staticmethod
    def binarize(gray_image: np.ndarray, block_size: int = 11, constant: int = 2) -> np.ndarray:
        """Apply Adaptive Thresholding to handle uneven lighting and scan shadows."""
        return cv2.adaptiveThreshold(
            gray_image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY_INV, block_size, constant
        )

    @staticmethod
    def detect_edges(gray_image: np.ndarray, low_threshold: int = 50, high_threshold: int = 150) -> np.ndarray:
        """Apply Canny Edge Detection."""
        return cv2.Canny(gray_image, low_threshold, high_threshold)

    @staticmethod
    def morphological_clean(binary_image: np.ndarray, kernel_size: int = 3) -> np.ndarray:
        """Use morphological open/close to clean fine gaps and small speckles."""
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_size, kernel_size))
        # Close to connect small gaps in lines
        cleaned = cv2.morphologyEx(binary_image, cv2.MORPH_CLOSE, kernel)
        # Open to remove tiny speckles
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)
        return cleaned

    def preprocess_image(self, color: np.ndarray) -> Dict[str, np.ndarray]:
        """Run the complete enhancement pipeline for an already-loaded image."""
        gray = self.to_grayscale(color)
        denoised = self.reduce_noise(gray)
        binary = self.binarize(denoised)
        edges = self.detect_edges(denoised)
        cleaned = self.morphological_clean(binary)

        return {
            "color": color,
            "gray": gray,
            "denoised": denoised,
            "binary": binary,
            "edges": edges,
            "cleaned": cleaned
        }

    def preprocess_pipeline(self, image_path: str) -> Dict[str, np.ndarray]:
        """Load an image then run the complete visual enhancement pipeline."""
        return self.preprocess_image(self.read_image(image_path))
