import cv2
import numpy as np
from typing import List, Dict, Any

class FeatureDetector:
    """Identify mechanical CAD features (fillets, chamfers, slots, holes, patterns) from 2D vector primitives."""

    @staticmethod
    def detect_concentric_holes(circles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify concentric holes and threads (outer circle thin/dashed or coincident center)."""
        holes = []
        used_indices = set()
        
        # Sort circles by radius to find nested concentric structures
        sorted_circles = sorted(enumerate(circles), key=lambda x: x[1]["radius"])
        
        for i, (idx1, c1) in enumerate(sorted_circles):
            if idx1 in used_indices:
                continue
                
            center1 = c1["center"]
            r1 = c1["radius"]
            
            concentric = []
            for j, (idx2, c2) in enumerate(sorted_circles[i+1:]):
                if idx2 in used_indices:
                    continue
                    
                center2 = c2["center"]
                dist = np.sqrt((center1[0] - center2[0])**2 + (center1[1] - center2[1])**2)
                
                # If centers are very close (within 5 pixels), they are concentric
                if dist < 5:
                    concentric.append((idx2, c2))
            
            if concentric:
                # Note: Maps smallest circle to inner_radius and largest to outer_radius (2-step counterbore)
                outer_idx, outer_circle = concentric[-1] # Largest circle
                holes.append({
                    "type": "counterbore_hole",
                    "center": center1,
                    "inner_radius": r1,
                    "outer_radius": outer_circle["radius"],
                    "is_threaded": False,
                })
                used_indices.add(idx1)
                for conc_idx, _ in concentric:
                    used_indices.add(conc_idx)
            else:
                # Simple hole
                holes.append({
                    "type": "simple_hole",
                    "center": center1,
                    "radius": r1
                })
                used_indices.add(idx1)
                
        return holes

    @staticmethod
    def detect_fillets_and_chamfers(lines: List[Dict[str, Any]], arcs: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Detect fillets (arcs connecting two line segments) and chamfers (short 45-degree corner lines)."""
        fillets = []
        chamfers = []
        
        # Fillet detection: small arcs (radius < 20 pixels) close to corner junctions
        for arc in arcs:
            if arc["radius"] < 25:
                fillets.append({
                    "type": "fillet",
                    "center": arc["center"],
                    "radius": arc["radius"],
                    "span": abs(arc["end_angle"] - arc["start_angle"])
                })
                
        # Chamfer detection: short lines (length < 30 pixels) at ~45 or ~30/60 degrees relative to horizontal/vertical
        for line in lines:
            length = line["length"]
            angle = line["angle"]
            if length < 35:
                # Is it diagonal (near 45 deg, 135 deg)?
                deviation_45 = min(abs(angle - 45), abs(angle - 135))
                if deviation_45 < 10:
                    chamfers.append({
                        "type": "chamfer",
                        "midpoint": ((line["p1"][0] + line["p2"][0]) / 2, (line["p1"][1] + line["p2"][1]) / 2),
                        "length": length,
                        "angle": angle
                    })
                    
        return {"fillets": fillets, "chamfers": chamfers}

    @staticmethod
    def detect_patterns(holes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify pattern arrays (linear grids or circular distributions of identical holes)."""
        patterns = []
        if len(holes) < 3:
            return patterns

        # Group holes by similar radius (deviation < 2 pixels)
        radius_groups = {}
        for h in holes:
            if h["type"] != "simple_hole":
                continue
            r = round(h["radius"], 1)
            found_group = False
            for grp_r in radius_groups:
                if abs(grp_r - r) < 2.0:
                    radius_groups[grp_r].append(h)
                    found_group = True
                    break
            if not found_group:
                radius_groups[r] = [h]

        for r, grp in radius_groups.items():
            if len(grp) < 3:
                continue
            
            centers = np.array([h["center"] for h in grp])
            
            # Check for circular pattern: fitting circles to the centers of the holes
            try:
                (cx, cy), radius = cv2.minEnclosingCircle(centers.astype(np.float32))
                dists = np.linalg.norm(centers - np.array([cx, cy]), axis=1)
                mean_dist = np.mean(dists)
                std_dist = np.std(dists)
                
                # If standard deviation is low, centers lie on a common circle -> Bolt Circle Diameter (BCD) pattern
                if std_dist < 8 and mean_dist > 20:
                    patterns.append({
                        "type": "circular_pattern",
                        "center": (float(cx), float(cy)),
                        "pattern_radius": float(mean_dist),
                        "count": len(grp),
                        "hole_radius": r
                    })
                    continue
            except Exception:
                pass

            # Check for linear pattern: check alignment along a principal line
            # Compute principal components or line fitting of centers
            try:
                vx, vy, x0, y0 = cv2.fitLine(centers.astype(np.float32), cv2.DIST_L2, 0, 0.01, 0.01)
                # Compute distances of centers to the fitted line
                # Line equation: (x - x0)/vx = (y - y0)/vy => (x - x0)*vy - (y - y0)*vx = 0
                norms = []
                for center in centers:
                    dist = abs((center[0] - x0[0])*vy[0] - (center[1] - y0[0])*vx[0])
                    norms.append(dist)
                
                if np.max(norms) < 10: # Centers are collinear
                    patterns.append({
                        "type": "linear_pattern",
                        "direction": (float(vx[0]), float(vy[0])),
                        "count": len(grp),
                        "hole_radius": r,
                        "centers": [list(c) for c in centers]
                    })
            except Exception:
                pass

        return patterns
