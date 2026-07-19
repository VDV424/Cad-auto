import json
from typing import List, Dict, Any

class FeatureNode:
    """Represents a single parametric modeling operation in the CAD history."""

    def __init__(self, op_id: str, op_type: str, parameters: Dict[str, Any]):
        self.id = op_id
        self.type = op_type  # e.g., 'sketch', 'extrude', 'hole', 'fillet', 'chamfer'
        self.parameters = parameters

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "parameters": self.parameters
        }


class FeatureTree:
    """Manage the sequence of CAD modeling actions for parametric geometry construction."""

    def __init__(self):
        self.nodes: List[FeatureNode] = []
        self.undo_stack: List[List[FeatureNode]] = []
        self.redo_stack: List[List[FeatureNode]] = []

    def add_operation(self, op_type: str, parameters: Dict[str, Any]) -> str:
        """Append an operation to the feature tree."""
        # Clear redo stack on new operation addition
        self.redo_stack.clear()
        
        # Save current state to undo stack
        self.undo_stack.append([FeatureNode(node.id, node.type, node.parameters.copy()) for node in self.nodes])
        
        op_id = f"op_{len(self.nodes) + 1}_{op_type}"
        node = FeatureNode(op_id, op_type, parameters)
        self.nodes.append(node)
        return op_id

    def undo(self) -> bool:
        """Revert the last modeling operation."""
        if not self.undo_stack:
            return False
            
        # Push current state to redo
        self.redo_stack.append([FeatureNode(node.id, node.type, node.parameters.copy()) for node in self.nodes])
        
        # Pop from undo
        self.nodes = self.undo_stack.pop()
        return True

    def redo(self) -> bool:
        """Re-apply a reverted modeling operation."""
        if not self.redo_stack:
            return False
            
        # Push current state to undo
        self.undo_stack.append([FeatureNode(node.id, node.type, node.parameters.copy()) for node in self.nodes])
        
        # Pop from redo
        self.nodes = self.redo_stack.pop()
        return True

    def clear(self) -> None:
        """Reset the modeling sequence."""
        self.nodes.clear()
        self.undo_stack.clear()
        self.redo_stack.clear()

    def serialize(self) -> str:
        """Convert the full CAD feature tree history to a JSON string."""
        return json.dumps([node.to_dict() for node in self.nodes], indent=2)

    def load_from_list(self, nodes_data: List[Dict[str, Any]]) -> None:
        """Reconstruct the feature tree from a list of JSON dictionary objects."""
        self.clear()
        for nd in nodes_data:
            self.nodes.append(FeatureNode(nd["id"], nd["type"], nd["parameters"]))
