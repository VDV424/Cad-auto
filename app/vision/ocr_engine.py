import logging
import numpy as np
from typing import List, Dict, Any, Tuple
from app.config import settings

logger = logging.getLogger("cad-automation.ocr")

class OCREngine:
    """Unified OCR interface managing PaddleOCR and PyTesseract fallbacks."""

    def __init__(self):
        self.engine_type = settings.OCR_ENGINE
        self.paddle_ocr = None
        
        # Configure Tesseract path
        try:
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
            self.tesseract_available = True
        except Exception as e:
            logger.warning("PyTesseract setup warning: %s", e)
            self.tesseract_available = False

        # Attempt to initialize PaddleOCR if requested
        if self.engine_type == "paddleocr":
            self._init_paddle_ocr()

    def _init_paddle_ocr(self):
        try:
            from paddleocr import PaddleOCR as POCR
            # Initialize with English, disable logging output to keep console clean
            self.paddle_ocr = POCR(use_angle_cls=True, lang="en", show_log=False)
            logger.info("PaddleOCR successfully initialized.")
        except Exception as e:
            logger.warning("Failed to load PaddleOCR (%s). Falling back to PyTesseract.", e)
            self.engine_type = "tesseract"

    def extract_text(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Extract text tokens with bounding boxes and confidence scores.
        Output format: [{"text": str, "box": [[x,y], [x,y], [x,y], [x,y]], "confidence": float}]
        """
        if self.engine_type == "paddleocr" and self.paddle_ocr is not None:
            try:
                # PaddleOCR expects image in BGR/RGB
                result = self.paddle_ocr.ocr(image, cls=True)
                
                # Handle cases where result is empty or nested list
                if not result or result[0] is None:
                    return []
                
                extracted = []
                for line in result[0]:
                    box, (text, conf) = line
                    extracted.append({
                        "text": text.strip(),
                        "box": [[int(pt[0]), int(pt[1])] for pt in box],
                        "confidence": float(conf)
                    })
                return extracted
            except Exception as e:
                logger.error("PaddleOCR inference error: %s. Falling back to PyTesseract...", e)
                # Temporarily fall back to tesseract for this run
                return self._extract_via_tesseract(image)
        else:
            return self._extract_via_tesseract(image)

    def _extract_via_tesseract(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """Fallback text extraction using PyTesseract and image stats."""
        if not self.tesseract_available:
            logger.error("Neither PaddleOCR nor PyTesseract is available.")
            return []
            
        try:
            import pytesseract
            # Get detailed bounding box data from pytesseract
            # Output dict contains keys: 'level', 'page_num', 'block_num', 'par_num', 'line_num', 'word_num', 'left', 'top', 'width', 'height', 'conf', 'text'
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            extracted = []
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                # Filter out empty strings or very low confidence text
                text = data['text'][i].strip()
                conf = float(data['conf'][i])
                
                if text and conf > 10:  # PyTesseract confidence ranges from 0-100 (or -1 for structural elements)
                    x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                    
                    # Convert x, y, w, h to 4-corner polygon bounding box
                    box = [
                        [x, y],
                        [x + w, y],
                        [x + w, y + h],
                        [x, y + h]
                    ]
                    
                    extracted.append({
                        "text": text,
                        "box": box,
                        "confidence": conf / 100.0  # Normalize to [0.0, 1.0]
                    })
            return extracted
        except Exception as e:
            logger.error("PyTesseract inference failed: %s", e)
            return []
