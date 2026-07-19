import numpy as np
from typing import Dict, Any, List, Tuple

class OrthoAligner:
    """Aligns and maps orthographic drawings (Front, Top, Side) to infer 3D shapes."""

    @staticmethod
    def identify_views(bounding_boxes: List[Tuple[int, int, int, int]]) -> Dict[str, Tuple[int, int, int, int]]:
        """
        Group segmented drawing view regions into Front, Top, and Side views based on layout.
        Standard layout (Third Angle Projection):
          - Top view is above Front view.
          - Right Side view is to the right of Front view.
        Standard layout (First Angle Projection):
          - Top view is below Front view.
          - Left Side view is to the right of Front view.
        """
        if len(bounding_boxes) < 2:
            # Fallback: Treat single bounding box as Front view
            return {"front": bounding_boxes[0] if bounding_boxes else (0, 0, 1000, 1000)}

        # Sort by centroid coordinates
        boxes = sorted(bounding_boxes, key=lambda b: (b[0], b[1])) # Sort by X first, then Y
        
        # Calculate centroids
        centroids = []
        for (x, y, w, h) in bounding_boxes:
            centroids.append((x + w/2, y + h/2, (x, y, w, h)))

        views = {}
        
        # Find Front View (typically the central view)
        # Let's find by coordinates relative to each other
        if len(centroids) >= 3:
            # Sort by X coordinate
            sorted_x = sorted(centroids, key=lambda c: c[0])
            # Sort by Y coordinate
            sorted_y = sorted(centroids, key=lambda c: c[1])
            
            # The one in the middle of X and Y is likely the Front view
            # Standard Third Angle: Top (above Front), Side (right of Front)
            # Thus, Front is lower-left (compared to Top and Side)
            # Top has lowest Y. Side has highest X. Front has intermediate/low X and high Y.
            top_box = sorted_y[0][2]
            side_box = sorted_x[-1][2]
            
            # Front is the remaining box
            remaining = [b[2] for b in centroids if b[2] != top_box and b[2] != side_box]
            front_box = remaining[0] if remaining else sorted_y[1][2]
            
            views["front"] = front_box
            views["top"] = top_box
            views["side"] = side_box
        else:
            # Simple heuristic for 2 views: Top and Front
            sorted_y = sorted(centroids, key=lambda c: c[1])
            views["top"] = sorted_y[0][2]
            views["front"] = sorted_y[1][2]
            
        return views

    def map_2d_to_3d(self, views: Dict[str, Tuple[int, int, int, int]], annotations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Infer 3D dimensions (Extrusion depth) by cross-referencing dimensions.
        For example:
          - If a bounding profile in Front view has width W, and Top view has a matching width W and depth D, 
            the 3D shape is Extrusion(Front_Profile, depth=D).
        """
        inferred_3d = {
            "extrusion_depth": 50.0, # Default fallback
            "hole_depths": {},
            "scale": 1.0
        }
        
        # Look for scale annotation
        for ann in annotations:
            if ann.get("category") == "scale":
                inferred_3d["scale"] = ann["scale_factor"]
                break

        # Look for explicit depth notes (e.g. 'Thru' or 'DP 20' or 'Depth 15')
        for ann in annotations:
            text = ann.get("text", "").lower()
            val = ann.get("value", None)
            
            if ann.get("category") == "depth" or "dp" in text or "depth" in text:
                if val is not None:
                    inferred_3d["extrusion_depth"] = val
                    return inferred_3d
                    
        # Check coordinates correlation between Top view height and Front view width
        if "front" in views and "top" in views:
            fx, fy, fw, fh = views["front"]
            tx, ty, tw, th = views["top"]
            
            # The vertical height of the Top view (th) represents the Z-depth in 3D
            # Adjust by scale factor
            inferred_3d["extrusion_depth"] = float(th) * inferred_3d["scale"]
            
        elif "front" in views and "side" in views:
            fx, fy, fw, fh = views["front"]
            sx, sy, sw, sh = views["side"]
            
            # The horizontal width of the Side view (sw) represents the Z-depth in 3D
            inferred_3d["extrusion_depth"] = float(sw) * inferred_3d["scale"]

        return inferred_3d
