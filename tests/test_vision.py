import unittest
import numpy as np
from app.vision.preprocessor import ImagePreprocessor
from app.vision.deskew import BlueprintDeskewer
from app.vision.annotation_parser import AnnotationParser

class TestVisionPipeline(unittest.TestCase):
    """Test Suite for Computer Vision and OCR Parsing Pipelines."""

    def setUp(self):
        self.preprocessor = ImagePreprocessor()
        self.deskewer = BlueprintDeskewer()
        self.parser = AnnotationParser()

    def test_grayscale_conversion(self):
        # Create a mock color BGR image
        mock_color = np.zeros((100, 100, 3), dtype=np.uint8)
        mock_color[10:50, 10:50] = [255, 0, 0] # Blue block
        
        gray = self.preprocessor.to_grayscale(mock_color)
        self.assertEqual(len(gray.shape), 2)
        self.assertEqual(gray.shape[0], 100)
        self.assertEqual(gray.shape[1], 100)

    def test_skew_angle_calculation_empty(self):
        # Empty binary image should have 0 skew angle
        mock_binary = np.zeros((100, 100), dtype=np.uint8)
        angle = self.deskewer.get_skew_angle(mock_binary)
        self.assertEqual(angle, 0.0)

    def test_annotation_parsing_tolerances(self):
        # Standard symmetric tolerance
        res = self.parser.parse_text("100 +/- 0.05")
        self.assertEqual(res["category"], "tolerance")
        self.assertEqual(res["value"], 100.0)
        self.assertEqual(res["upper_tolerance"], 0.05)
        self.assertEqual(res["lower_tolerance"], -0.05)

        # Asymmetric tolerance
        res = self.parser.parse_text("50 +0.1 / -0.2")
        self.assertEqual(res["category"], "tolerance")
        self.assertEqual(res["value"], 50.0)
        self.assertEqual(res["upper_tolerance"], 0.1)
        self.assertEqual(res["lower_tolerance"], -0.2)

    def test_annotation_parsing_diameter(self):
        res = self.parser.parse_text("Ø45")
        self.assertEqual(res["category"], "diameter")
        self.assertEqual(res["value"], 45.0)

        res = self.parser.parse_text("dia 12.5")
        self.assertEqual(res["category"], "diameter")
        self.assertEqual(res["value"], 12.5)

    def test_annotation_parsing_threads(self):
        res = self.parser.parse_text("M10x1.5")
        self.assertEqual(res["category"], "thread")
        self.assertEqual(res["nominal_diameter"], 10.0)
        self.assertEqual(res["pitch"], 1.5)

        res = self.parser.parse_text("M8")
        self.assertEqual(res["category"], "thread")
        self.assertEqual(res["nominal_diameter"], 8.0)
        self.assertIsNone(res["pitch"])

    def test_annotation_parsing_fillet(self):
        res = self.parser.parse_text("R3.5")
        self.assertEqual(res["category"], "radius")
        self.assertEqual(res["value"], 3.5)

if __name__ == "__main__":
    unittest.main()
