import math
from typing import Any, Dict, List, Tuple


class CadQueryGenerator:
    """Generate scripts and solids from the same validated feature specification."""

    @staticmethod
    def _finite(value: Any, name: str) -> float:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"{name} must be finite")
        return number

    def _base_dimensions(self, primitives: Dict[str, List[Dict[str, Any]]], inferred_3d: Dict[str, Any]) -> Tuple[float, float, float, float, float]:
        depth = max(self._finite(inferred_3d.get("extrusion_depth", 50.0), "extrusion depth"), 1.0)
        lines = primitives.get("lines", [])
        if not lines:
            return 100.0, 100.0, depth, 0.0, 0.0

        x_values = [self._finite(point, "line coordinate") for line in lines for point in (line["p1"][0], line["p2"][0])]
        y_values = [self._finite(point, "line coordinate") for line in lines for point in (line["p1"][1], line["p2"][1])]
        xmin, xmax = min(x_values), max(x_values)
        ymin, ymax = min(y_values), max(y_values)
        return max(xmax - xmin, 1.0), max(ymax - ymin, 1.0), depth, (xmin + xmax) / 2, (ymin + ymax) / 2

    def _resolved_holes(
        self, primitives: Dict[str, List[Dict[str, Any]]], features: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        holes = list(features.get("holes", []))
        if holes:
            return holes
        return [
            {"type": "simple_hole", "center": circle["center"], "radius": circle["radius"]}
            for circle in primitives.get("circles", [])
        ]

    def build_workpiece(
        self, primitives: Dict[str, List[Dict[str, Any]]], features: Dict[str, Any], inferred_3d: Dict[str, Any]
    ) -> Any:
        """Build a CadQuery solid without executing generated source code."""
        import cadquery as cq

        width, height, depth, center_x, center_y = self._base_dimensions(primitives, inferred_3d)
        workpiece = cq.Workplane("XY").box(width, height, depth, centered=True)

        for hole in self._resolved_holes(primitives, features):
            hole_x = self._finite(hole["center"][0], "hole x") - center_x
            hole_y = self._finite(hole["center"][1], "hole y") - center_y
            hole_type = hole.get("type", "simple_hole")
            plane = workpiece.faces(">Z").workplane().center(hole_x, hole_y)
            if hole_type in {"counterbore_hole", "threaded_or_counterbore_hole"}:
                inner_radius = max(self._finite(hole.get("inner_radius", hole.get("radius", 5.0)), "inner hole radius"), 0.01)
                outer_radius = max(self._finite(hole.get("outer_radius", inner_radius * 1.5), "outer hole radius"), inner_radius)
                workpiece = plane.cboreHole(
                    inner_radius * 2,
                    outer_radius * 2,
                    min(5.0, depth),
                    depth=depth,
                )
            else:
                radius = max(self._finite(hole.get("radius", 5.0), "hole radius"), 0.01)
                workpiece = plane.hole(radius * 2, depth=depth)

        fillets = features.get("fillets", [])
        if fillets:
            radius = sum(self._finite(f["radius"], "fillet radius") for f in fillets) / len(fillets)
            workpiece = workpiece.edges("|Z").fillet(radius)

        chamfers = features.get("chamfers", [])
        if chamfers:
            length = sum(self._finite(c["length"], "chamfer length") for c in chamfers) / len(chamfers)
            workpiece = workpiece.edges(">Z").chamfer(length)

        return workpiece

    def generate_script(
        self,
        primitives: Dict[str, List[Dict[str, Any]]],
        features: Dict[str, Any],
        inferred_3d: Dict[str, Any],
    ) -> str:
        """Generate an editable CadQuery script equivalent to ``build_workpiece``."""
        width, height, depth, center_x, center_y = self._base_dimensions(primitives, inferred_3d)
        lines = ["import cadquery as cq", "", "workpiece = cq.Workplane('XY')"]
        lines.append(f"workpiece = workpiece.box({width:.2f}, {height:.2f}, {depth:.2f}, centered=True)")

        for hole in self._resolved_holes(primitives, features):
            hole_x = self._finite(hole["center"][0], "hole x") - center_x
            hole_y = self._finite(hole["center"][1], "hole y") - center_y
            hole_type = hole.get("type", "simple_hole")
            if hole_type in {"counterbore_hole", "threaded_or_counterbore_hole"}:
                inner_radius = max(self._finite(hole.get("inner_radius", hole.get("radius", 5.0)), "inner hole radius"), 0.01)
                outer_radius = max(self._finite(hole.get("outer_radius", inner_radius * 1.5), "outer hole radius"), inner_radius)
                lines.append(
                    "workpiece = workpiece.faces('>Z').workplane()"
                    f".center({hole_x:.2f}, {hole_y:.2f}).cboreHole({inner_radius * 2:.2f}, "
                    f"{outer_radius * 2:.2f}, {min(5.0, depth):.2f}, depth={depth:.2f})"
                )
            else:
                radius = max(self._finite(hole.get("radius", 5.0), "hole radius"), 0.01)
                lines.append(
                    "workpiece = workpiece.faces('>Z').workplane()"
                    f".center({hole_x:.2f}, {hole_y:.2f}).hole({radius * 2:.2f}, depth={depth:.2f})"
                )

        fillets = features.get("fillets", [])
        if fillets:
            radius = sum(self._finite(f["radius"], "fillet radius") for f in fillets) / len(fillets)
            lines.append(f"workpiece = workpiece.edges('|Z').fillet({radius:.2f})")

        chamfers = features.get("chamfers", [])
        if chamfers:
            length = sum(self._finite(c["length"], "chamfer length") for c in chamfers) / len(chamfers)
            lines.append(f"workpiece = workpiece.edges('>Z').chamfer({length:.2f})")

        lines.extend([
            "",
            "try:",
            "    show_object(workpiece)",
            "except NameError:",
            "    pass"
        ])
        return "\n".join(lines)
