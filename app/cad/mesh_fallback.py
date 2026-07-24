import math
import numpy as np
from pathlib import Path
from typing import Any, Dict, List, Tuple

class MeshFallbackGenerator:
    """Generate 3D STL solids using NumPy when CadQuery/OCCT binaries are not installed."""

    @staticmethod
    def _finite(value: Any, default: float = 0.0) -> float:
        try:
            val = float(value)
            return val if math.isfinite(val) else default
        except (ValueError, TypeError):
            return default

    def generate_stl(
        self,
        primitives: Dict[str, List[Dict[str, Any]]],
        features: Dict[str, Any],
        inferred_3d: Dict[str, Any],
        output_path: Path
    ) -> str:
        lines = primitives.get("lines", [])
        depth = max(self._finite(inferred_3d.get("extrusion_depth", 50.0), 50.0), 1.0)
        
        if lines:
            x_vals = [self._finite(p) for l in lines for p in (l["p1"][0], l["p2"][0])]
            y_vals = [self._finite(p) for l in lines for p in (l["p1"][1], l["p2"][1])]
            xmin, xmax = min(x_vals), max(x_vals)
            ymin, ymax = min(y_vals), max(y_vals)
            width = max(xmax - xmin, 10.0)
            height = max(ymax - ymin, 10.0)
            center_x = (xmin + xmax) / 2.0
            center_y = (ymin + ymax) / 2.0
        else:
            width, height = 100.0, 100.0
            center_x, center_y = 0.0, 0.0

        holes_data = features.get("holes", [])
        if not holes_data and primitives.get("circles"):
            holes_data = [
                {"center": c["center"], "radius": c["radius"]} for c in primitives["circles"]
            ]

        holes = []
        for h in holes_data:
            hx = self._finite(h["center"][0]) - center_x
            hy = self._finite(h["center"][1]) - center_y
            r = self._finite(h.get("inner_radius", h.get("radius", 10.0)), 10.0)
            holes.append({"x": hx, "y": hy, "r": r})

        hw, hh, hd = width / 2.0, height / 2.0, depth / 2.0
        facets = []

        def add_quad(normal, v0, v1, v2, v3):
            facets.append((normal, v0, v1, v2))
            facets.append((normal, v0, v2, v3))

        # Outer side walls
        add_quad((-1, 0, 0), (-hw, -hh, -hd), (-hw, hh, -hd), (-hw, hh, hd), (-hw, -hh, hd))
        add_quad((1, 0, 0), (hw, -hh, hd), (hw, hh, hd), (hw, hh, -hd), (hw, -hh, -hd))
        add_quad((0, -1, 0), (-hw, -hh, hd), (hw, -hh, hd), (hw, -hh, -hd), (-hw, -hh, -hd))
        add_quad((0, 1, 0), (-hw, hh, -hd), (hw, hh, -hd), (hw, hh, hd), (-hw, hh, hd))

        # Hole cylinder inner walls
        N = 24
        angles = np.linspace(0, 2 * np.pi, N, endpoint=False)
        for h in holes:
            cx, cy, r = h["x"], h["y"], h["r"]
            top_pts = [(cx + r * math.cos(a), cy + r * math.sin(a), hd) for a in angles]
            bot_pts = [(cx + r * math.cos(a), cy + r * math.sin(a), -hd) for a in angles]
            
            for i in range(N):
                next_i = (i + 1) % N
                t1, t2 = top_pts[i], top_pts[next_i]
                b1, b2 = bot_pts[i], bot_pts[next_i]
                mid_a = (angles[i] + angles[next_i]) / 2.0
                nx, ny = -math.cos(mid_a), -math.sin(mid_a)
                add_quad((nx, ny, 0), b1, b2, t2, t1)

        # Top and Bottom grid triangulation
        grid_dim = 20
        xs = np.linspace(-hw, hw, grid_dim)
        ys = np.linspace(-hh, hh, grid_dim)

        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                x0, x1 = xs[i], xs[i+1]
                y0, y1 = ys[j], ys[j+1]
                c_pt = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
                
                inside_hole = False
                for h in holes:
                    if (c_pt[0] - h["x"])**2 + (c_pt[1] - h["y"])**2 < (h["r"])**2:
                        inside_hole = True
                        break
                        
                if not inside_hole:
                    # Top (+Z)
                    add_quad((0, 0, 1), (x0, y0, hd), (x1, y0, hd), (x1, y1, hd), (x0, y1, hd))
                    # Bottom (-Z)
                    add_quad((0, 0, -1), (x0, y0, -hd), (x0, y1, -hd), (x1, y1, -hd), (x1, y0, -hd))

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("solid workpiece\n")
            for norm, v1, v2, v3 in facets:
                f.write(f"  facet normal {norm[0]:.6f} {norm[1]:.6f} {norm[2]:.6f}\n")
                f.write("    outer loop\n")
                f.write(f"      vertex {v1[0]:.6f} {v1[1]:.6f} {v1[2]:.6f}\n")
                f.write(f"      vertex {v2[0]:.6f} {v2[1]:.6f} {v2[2]:.6f}\n")
                f.write(f"      vertex {v3[0]:.6f} {v3[1]:.6f} {v3[2]:.6f}\n")
                f.write("    endloop\n")
                f.write("  endfacet\n")
            f.write("endsolid workpiece\n")

        return str(output_path)
