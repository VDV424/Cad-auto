import cv2
import numpy as np
from typing import List, Dict, Any, Tuple

class LineSegment:
    def __init__(self, x1: float, y1: float, x2: float, y2: float):
        self.p1 = (x1, y1)
        self.p2 = (x2, y2)

    def length(self) -> float:
        return float(np.sqrt((self.p2[0] - self.p1[0])**2 + (self.p2[1] - self.p1[1])**2))

    def angle(self) -> float:
        """Angle in degrees (0 to 180)."""
        ang = np.arctan2(self.p2[1] - self.p1[1], self.p2[0] - self.p1[0]) * 180 / np.pi
        return float(ang % 180)

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "line", "p1": self.p1, "p2": self.p2, "length": self.length(), "angle": self.angle()}


class Circle:
    def __init__(self, cx: float, cy: float, radius: float):
        self.center = (cx, cy)
        self.radius = radius

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "circle", "center": self.center, "radius": self.radius, "diameter": self.radius * 2}


class Arc:
    def __init__(self, cx: float, cy: float, radius: float, start_angle: float, end_angle: float):
        self.center = (cx, cy)
        self.radius = radius
        self.start_angle = start_angle
        self.end_angle = end_angle

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "arc",
            "center": self.center,
            "radius": self.radius,
            "start_angle": self.start_angle,
            "end_angle": self.end_angle
        }


class PrimitiveExtractor:
    """Extract geometric vector primitives from edge maps and contours."""

    def extract_lines(self, binary_image: np.ndarray, min_length: int = 20, max_gap: int = 10) -> List[LineSegment]:
        """Detect line segments using HoughLinesP."""
        if len(binary_image.shape) == 3:
            binary_image = cv2.cvtColor(binary_image, cv2.COLOR_BGR2GRAY)
        lines = cv2.HoughLinesP(binary_image, 1, np.pi / 180, threshold=50, minLineLength=min_length, maxLineGap=max_gap)
        extracted = []
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line.ravel()[:4]
                extracted.append(LineSegment(float(x1), float(y1), float(x2), float(y2)))
        return extracted

    def extract_circles_and_arcs(self, binary_image: np.ndarray) -> Tuple[List[Circle], List[Arc]]:
        """Detect circles using HoughCircles, and fit circles/arcs on remaining contours."""
        if len(binary_image.shape) == 3:
            binary_image = cv2.cvtColor(binary_image, cv2.COLOR_BGR2GRAY)
        circles_extracted = []
        arcs_extracted = []
        
        # 1. Hough Circles detection for full circles
        hough_circles = cv2.HoughCircles(
            binary_image, cv2.HOUGH_GRADIENT, dp=1.2, minDist=30,
            param1=100, param2=30, minRadius=5, maxRadius=300
        )
        
        if hough_circles is not None:
            hough_circles = np.round(hough_circles[0, :]).astype("int")
            for (cx, cy, r) in hough_circles:
                circles_extracted.append(Circle(float(cx), float(cy), float(r)))
                
        # 2. Contour-based fitting for arcs
        contours, _ = cv2.findContours(binary_image, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            if len(contour) < 5:
                continue
                
            # Fit circle to contour points
            # Least squares fitting of circle
            pts = contour.reshape(-1, 2).astype(np.float32)
            try:
                (cx, cy), radius = cv2.minEnclosingCircle(pts)
                
                # Check if it's a circle or partial arc
                # Compute variance of distances from center
                dists = np.linalg.norm(pts - np.array([cx, cy]), axis=1)
                mean_dist = np.mean(dists)
                std_dist = np.std(dists)
                
                # If variance of distance from center is low, it's circular
                if mean_dist > 0 and (std_dist / mean_dist) < 0.1:
                    # Determine angle coverage to distinguish Circle from Arc
                    angles = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx) * 180 / np.pi
                    angles = angles % 360
                    span = np.max(angles) - np.min(angles)
                    
                    if span > 340:
                        # Full circle, check if not already found
                        if not any(np.sqrt((c.center[0] - cx)**2 + (c.center[1] - cy)**2) < 15 for c in circles_extracted):
                            circles_extracted.append(Circle(float(cx), float(cy), float(radius)))
                    else:
                        arcs_extracted.append(Arc(float(cx), float(cy), float(radius), float(np.min(angles)), float(np.max(angles))))
            except Exception:
                continue
                
        return circles_extracted, arcs_extracted

    def extract_all(self, binary_image: np.ndarray) -> Dict[str, List[Dict[str, Any]]]:
        """Convert binary drawing image into vector primitive dictionary."""
        lines = self.extract_lines(binary_image)
        circles, arcs = self.extract_circles_and_arcs(binary_image)
        
        return {
            "lines": [l.to_dict() for l in lines],
            "circles": [c.to_dict() for c in circles],
            "arcs": [a.to_dict() for a in arcs]
        }
