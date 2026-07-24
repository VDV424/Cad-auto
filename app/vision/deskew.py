import cv2
import numpy as np
from typing import Tuple, List, Optional

class BlueprintDeskewer:
    """Deskew and perform perspective correction on uploaded CAD blueprints."""

    @staticmethod
    def get_skew_angle(binary_image: np.ndarray) -> float:
        """Estimate the rotation/skew angle of the drawing based on Hough Lines."""
        # Find horizontal and vertical lines to estimate skew
        lines = cv2.HoughLinesP(binary_image, 1, np.pi / 180, 100, minLineLength=100, maxLineGap=10)
        
        if lines is None:
            return 0.0

        angles = []
        for line in lines:
            x1, y1, x2, y2 = line.ravel()[:4]
            angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
            
            # Filter for lines that are close to horizontal or vertical
            # We want to measure deviation from 0, 90, -90, 180 degrees
            for target in [0, 90, -90, 180, -180]:
                if abs(angle - target) < 15:
                    deviation = angle - target
                    # Normalize deviation to range [-45, 45]
                    if deviation > 45:
                        deviation -= 90
                    elif deviation < -45:
                        deviation += 90
                    angles.append(deviation)
                    break

        if not angles:
            return 0.0
            
        return float(np.median(angles))

    @staticmethod
    def rotate_image(image: np.ndarray, angle: float) -> np.ndarray:
        """Rotate image by the given angle (in degrees) about its center."""
        if abs(angle) < 0.1:
            return image.copy()
            
        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        
        # Determine size of rotated output to avoid clipping
        cos = np.abs(rotation_matrix[0, 0])
        sin = np.abs(rotation_matrix[0, 1])
        new_w = int((h * sin) + (w * cos))
        new_h = int((h * cos) + (w * sin))
        
        rotation_matrix[0, 2] += (new_w / 2) - center[0]
        rotation_matrix[1, 2] += (new_h / 2) - center[1]
        
        return cv2.warpAffine(image, rotation_matrix, (new_w, new_h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def detect_document_corners(image: np.ndarray) -> Optional[np.ndarray]:
        """Detect the 4 corners of a sheet boundary inside the image."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edged = cv2.Canny(blurred, 30, 150)
        
        contours, _ = cv2.findContours(edged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)

        for contour in contours:
            # Approximate the contour
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.02 * peri, True)
            
            # If our approximated contour has four points, we can assume it's the paper boundary
            if len(approx) == 4:
                return approx

        return None

    def correct_perspective(self, image: np.ndarray) -> np.ndarray:
        """Find paper corners and warp the perspective to get a flat orthographic view."""
        corners = self.detect_document_corners(image)
        if corners is None:
            # Fallback to simple deskewing if no clear paper borders found
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
            angle = self.get_skew_angle(binary)
            return self.rotate_image(image, angle)

        # Reshape corners
        pts = corners.reshape(4, 2)
        
        # Order the corners: top-left, top-right, bottom-right, bottom-left
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        
        (tl, tr, br, bl) = rect
        
        # Compute width and height of new warped image
        width_a = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        width_b = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        max_width = max(int(width_a), int(width_b), 1)
        
        height_a = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        height_b = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        max_height = max(int(height_a), int(height_b), 1)
        
        dst = np.array([
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1]
        ], dtype="float32")
        
        # Apply perspective transform
        transform_matrix = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, transform_matrix, (max_width, max_height))
        
        return warped
