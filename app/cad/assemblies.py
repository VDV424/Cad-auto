import re
from typing import List, Dict, Any


class AssemblyComponent:
    """Represents an individual physical part or fastener within a mechanical assembly."""

    def __init__(self, part_id: str, part_type: str, spec: str, quantity: int = 1):
        self.part_id = part_id
        self.part_type = part_type # e.g., 'bearing', 'bolt', 'nut', 'shaft', 'gear'
        self.spec = spec           # e.g., '6204', 'M8x1.25', 'Grade 8.8'
        self.quantity = quantity
        self.mates: List[Dict[str, Any]] = []

    def add_mate(self, mate_type: str, target_part_id: str, params: Dict[str, Any]) -> None:
        """Define alignment joint (coaxial, coincident, distance offset)."""
        self.mates.append({
            "type": mate_type,
            "target": target_part_id,
            "parameters": params
        })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "part_id": self.part_id,
            "part_type": self.part_type,
            "specification": self.spec,
            "quantity": self.quantity,
            "mates": self.mates
        }


class AssemblyManager:
    """Orchestrates assembly hierarchy, computes standard Bill of Materials (BOM), and joint linkages."""

    def __init__(self):
        self.components: Dict[str, AssemblyComponent] = {}

    def add_component(self, part_type: str, spec: str, qty: int = 1) -> str:
        """Register a part in the assembly database."""
        # Find if component spec already exists to increment quantity
        for comp in self.components.values():
            if comp.part_type == part_type and comp.spec == spec:
                comp.quantity += qty
                return comp.part_id

        part_id = f"part_{len(self.components) + 1}_{part_type}"
        self.components[part_id] = AssemblyComponent(part_id, part_type, spec, qty)
        return part_id

    def add_assembly_mate(self, source_id: str, target_id: str, mate_type: str, offset: float = 0.0) -> None:
        """Bind two parts together with joint constraints (e.g., coaxial alignment or surface flush)."""
        if source_id in self.components and target_id in self.components:
            self.components[source_id].add_mate(mate_type, target_id, {"offset": offset})
            # Dual linking of constraints
            self.components[target_id].add_mate(mate_type, source_id, {"offset": offset})

    def generate_bom(self) -> List[Dict[str, Any]]:
        """Return the complete structural Bill of Materials."""
        return [comp.to_dict() for comp in self.components.values()]

    def parse_text_for_fasteners(self, ocr_results: List[Dict[str, Any]]) -> None:
        """Heuristically scan drawing text labels to detect standard hardware items."""
        for token in ocr_results:
            text = token.get("text", "") if isinstance(token, dict) else str(token)
            
            # Simple text parsing mapping
            text_lower = text.lower()
            if "bearing" in text_lower:
                # Find bearing spec number, e.g., Bearing 6204
                spec = "Standard Ball Bearing"
                for word in text.split():
                    if word.isdigit() and len(word) == 4:
                        spec = f"Ball Bearing {word}"
                self.add_component("bearing", spec)
                
            elif "bolt" in text_lower or "screw" in text_lower:
                # Find metric thread size, e.g. M8 or M12
                m_match = re.search(r"[Mm](\d+)", text)
                spec = f"M{m_match.group(1)} Hex Bolt" if m_match else "M8 Bolt"
                self.add_component("bolt", spec)
                
            elif "nut" in text_lower:
                m_match = re.search(r"[Mm](\d+)", text)
                spec = f"M{m_match.group(1)} Hex Nut" if m_match else "M8 Nut"
                self.add_component("nut", spec)
                
            elif "shaft" in text_lower:
                self.add_component("shaft", "Steel Shaft")
                
            elif "gear" in text_lower:
                self.add_component("gear", "Spur Gear")
