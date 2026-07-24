import re
from typing import Any, Dict


class AnnotationParser:
    """Parse OCR tokens from technical drawings into engineering annotations."""

    TOLERANCE_PATTERN = re.compile(
        r"(\d+(?:\.\d+)?)\s*(?:\+\s*([0-9.]+)\s*/\s*-\s*([0-9.]+)|(?:\u00b1|\+/-)\s*([0-9.]+))"
    )
    DIAMETER_PATTERN = re.compile(r"(?:[\u00d8\u00f8\u2300]|dia)\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)
    THREAD_PATTERN = re.compile(r"\bM(\d+(?:\.\d+)?)(?:\s*[Xx]\s*([0-9.]+))?\b", re.IGNORECASE)
    RADIUS_PATTERN = re.compile(r"\bR\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)
    ANGLE_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*(?:\u00b0|deg)", re.IGNORECASE)
    CHAMFER_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*[Xx]\s*(\d+(?:\.\d+)?)\s*(?:\u00b0|deg)?", re.IGNORECASE)
    SCALE_PATTERN = re.compile(r"scale\s*(\d+)\s*:\s*(\d+)", re.IGNORECASE)
    DEPTH_PATTERN = re.compile(r"(?:depth|dp)\.?\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalize common mojibake emitted by OCR tools before regex matching."""
        return (
            text.strip()
            .replace("\u00c2\u00b1", "\u00b1")
            .replace("\u00c3\u02dc", "\u00d8")
            .replace("\u00c2\u00b0", "\u00b0")
        )

    def parse_text(self, text: str) -> Dict[str, Any]:
        """Return one best-match structured annotation for an OCR token."""
        normalized = self._normalize(text)
        compact = normalized.replace(" ", "")

        scale_match = self.SCALE_PATTERN.search(normalized)
        if scale_match:
            numerator = float(scale_match.group(1))
            denominator = float(scale_match.group(2))
            if denominator == 0:
                denominator = 1.0
            return {
                "category": "scale",
                "text": text,
                "scale_factor": numerator / denominator,
                "ratio": f"{int(numerator)}:{int(denominator)}",
            }

        # TOLERANCE_PATTERN groups:
        # Group 1: Nominal value
        # Group 2: Upper tolerance (asymmetric, e.g. +0.5)
        # Group 3: Lower tolerance (asymmetric, e.g. -0.3)
        # Group 4: Symmetric tolerance (e.g. ±0.1)
        tolerance_match = self.TOLERANCE_PATTERN.search(compact)
        if tolerance_match:
            upper = float(tolerance_match.group(2) or tolerance_match.group(4))
            lower = -float(tolerance_match.group(3) or upper)
            return {
                "category": "tolerance",
                "text": text,
                "value": float(tolerance_match.group(1)),
                "upper_tolerance": upper,
                "lower_tolerance": lower,
            }

        diameter_match = self.DIAMETER_PATTERN.search(compact)
        if diameter_match:
            return {"category": "diameter", "text": text, "value": float(diameter_match.group(1))}

        # Match threads before chamfers because both annotations can contain "x".
        thread_match = self.THREAD_PATTERN.search(compact)
        if thread_match:
            return {
                "category": "thread",
                "text": text,
                "nominal_diameter": float(thread_match.group(1)),
                "pitch": float(thread_match.group(2)) if thread_match.group(2) else None,
            }

        depth_match = self.DEPTH_PATTERN.search(normalized)
        if depth_match:
            return {"category": "depth", "text": text, "value": float(depth_match.group(1))}

        chamfer_match = self.CHAMFER_PATTERN.search(compact)
        if chamfer_match:
            return {
                "category": "chamfer",
                "text": text,
                "value": float(chamfer_match.group(1)),
                "angle": float(chamfer_match.group(2)),
            }

        radius_match = self.RADIUS_PATTERN.search(compact)
        if radius_match:
            return {"category": "radius", "text": text, "value": float(radius_match.group(1))}

        angle_match = self.ANGLE_PATTERN.search(compact)
        if angle_match:
            return {"category": "angle", "text": text, "value": float(angle_match.group(1))}

        try:
            return {"category": "dimension", "text": text, "value": float(compact)}
        except ValueError:
            return {"category": "note", "text": text}
