import numpy as np
from typing import List, Dict, Any, Tuple

class ConstraintManager:
    """Identify, log, and solve geometric relations (constraints) between 2D sketch elements."""

    @staticmethod
    def infer_horizontal_vertical(lines: List[Dict[str, Any]], tolerance_deg: float = 5.0) -> List[Dict[str, Any]]:
        """Identify lines that are nearly horizontal or vertical, and snap them to exact constraints."""
        constraints = []
        for i, line in enumerate(lines):
            angle = line["angle"]
            
            # Close to horizontal (0 or 180 deg)
            if angle < tolerance_deg or abs(angle - 180) < tolerance_deg:
                constraints.append({
                    "element_index": i,
                    "relation": "horizontal",
                    "target_angle": 0.0
                })
            # Close to vertical (90 deg)
            elif abs(angle - 90) < tolerance_deg:
                constraints.append({
                    "element_index": i,
                    "relation": "vertical",
                    "target_angle": 90.0
                })
        return constraints

    @staticmethod
    def infer_parallel_perpendicular(lines: List[Dict[str, Any]], tolerance_deg: float = 5.0) -> List[Dict[str, Any]]:
        """Identify lines that are nearly parallel or perpendicular to each other."""
        constraints = []
        n_lines = len(lines)
        
        for i in range(n_lines):
            ang1 = lines[i]["angle"]
            for j in range(i + 1, n_lines):
                ang2 = lines[j]["angle"]
                diff = abs(ang1 - ang2) % 180
                
                # Check parallel
                if diff < tolerance_deg or abs(diff - 180) < tolerance_deg:
                    constraints.append({
                        "relation": "parallel",
                        "indices": (i, j),
                        "angle_difference": diff
                    })
                # Check perpendicular
                elif abs(diff - 90) < tolerance_deg:
                    constraints.append({
                        "relation": "perpendicular",
                        "indices": (i, j),
                        "angle_difference": diff
                    })
        return constraints

    @staticmethod
    def infer_tangents(lines: List[Dict[str, Any]], arcs: List[Dict[str, Any]], circles: List[Dict[str, Any]], dist_tol: float = 8.0) -> List[Dict[str, Any]]:
        """Identify line-arc or line-circle tangency relationships based on distance to center."""
        tangents = []
        
        # Helper to check distance from point to line segment
        def pt_to_line_dist(pt: Tuple[float, float], line: Dict[str, Any]) -> float:
            p3 = np.array(pt)
            p1 = np.array(line["p1"])
            p2 = np.array(line["p2"])
            
            # Line vector
            l_vec = p2 - p1
            l_len_sq = np.sum(l_vec**2)
            if l_len_sq == 0:
                return float(np.linalg.norm(p3 - p1))
                
            # Project point on line segment
            t = max(0, min(1, np.dot(p3 - p1, l_vec) / l_len_sq))
            projection = p1 + t * l_vec
            return float(np.linalg.norm(p3 - projection))

        # Check line-circle tangency
        for i, line in enumerate(lines):
            for j, circ in enumerate(circles):
                dist = pt_to_line_dist(circ["center"], line)
                r = circ["radius"]
                
                # If distance to line equals radius (within tolerance), it's tangent
                if abs(dist - r) < dist_tol:
                    tangents.append({
                        "relation": "tangent",
                        "line_index": i,
                        "circle_index": j,
                        "type": "line-circle"
                    })

            # Check line-arc tangency
            for k, arc in enumerate(arcs):
                dist = pt_to_line_dist(arc["center"], line)
                r = arc["radius"]
                
                if abs(dist - r) < dist_tol:
                    tangents.append({
                        "relation": "tangent",
                        "line_index": i,
                        "arc_index": k,
                        "type": "line-arc"
                    })
                    
        return tangents

    def infer_all_constraints(self, primitives: Dict[str, List[Dict[str, Any]]]) -> Dict[str, List[Dict[str, Any]]]:
        """Aggregate all geometric constraints found in the primitive list."""
        lines = primitives.get("lines", [])
        arcs = primitives.get("arcs", [])
        circles = primitives.get("circles", [])
        
        return {
            "orthogonal": self.infer_horizontal_vertical(lines),
            "alignments": self.infer_parallel_perpendicular(lines),
            "tangents": self.infer_tangents(lines, arcs, circles)
        }
