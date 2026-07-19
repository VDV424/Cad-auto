import unittest
from app.cad.feature_tree import FeatureTree
from app.cad.assemblies import AssemblyManager
from app.cad.cadquery_generator import CadQueryGenerator

class TestCADModule(unittest.TestCase):
    """Test Suite for CAD Generation, Feature Tree, and Assembly Managers."""

    def setUp(self):
        self.tree = FeatureTree()
        self.assembly = AssemblyManager()
        self.generator = CadQueryGenerator()

    def test_feature_tree_operations(self):
        # Initial empty tree
        self.assertEqual(len(self.tree.nodes), 0)

        # Add operations
        op1 = self.tree.add_operation("sketch", {"width": 100, "height": 100})
        op2 = self.tree.add_operation("extrude", {"depth": 30})
        
        self.assertEqual(len(self.tree.nodes), 2)
        self.assertEqual(self.tree.nodes[0].id, op1)
        self.assertEqual(self.tree.nodes[1].id, op2)

        # Undo
        self.tree.undo()
        self.assertEqual(len(self.tree.nodes), 1)
        self.assertEqual(self.tree.nodes[0].id, op1)

        # Redo
        self.tree.redo()
        self.assertEqual(len(self.tree.nodes), 2)
        self.assertEqual(self.tree.nodes[1].id, op2)

    def test_assembly_bom_generation(self):
        # Empty BOM
        self.assertEqual(len(self.assembly.generate_bom()), 0)

        # Add parts
        self.assembly.add_component("bolt", "M8 Hex Bolt", qty=4)
        self.assembly.add_component("nut", "M8 Hex Nut", qty=4)
        
        bom = self.assembly.generate_bom()
        self.assertEqual(len(bom), 2)
        
        # Verify quantities aggregation
        bolt_comp = next(c for c in bom if c["part_type"] == "bolt")
        self.assertEqual(bolt_comp["quantity"], 4)

        # Add same part again to aggregate quantity
        self.assembly.add_component("bolt", "M8 Hex Bolt", qty=2)
        bom = self.assembly.generate_bom()
        bolt_comp = next(c for c in bom if c["part_type"] == "bolt")
        self.assertEqual(bolt_comp["quantity"], 6)

    def test_cadquery_script_generation(self):
        primitives = {
            "lines": [
                {"p1": (0, 0), "p2": (100, 0), "length": 100.0, "angle": 0.0},
                {"p1": (100, 0), "p2": (100, 50), "length": 50.0, "angle": 90.0}
            ]
        }
        features = {
            "holes": [
                {"type": "simple_hole", "center": (50.0, 25.0), "radius": 10.0}
            ]
        }
        inferred = {"extrusion_depth": 35.0}

        script = self.generator.generate_script(primitives, features, inferred)
        
        # Verify generated script imports and invokes CadQuery
        self.assertIn("import cadquery as cq", script)
        self.assertIn("workpiece = workpiece.box", script)
        self.assertTrue("cboreHole" in script or "hole" in script)
        self.assertIn("depth=35.00", script)

if __name__ == "__main__":
    unittest.main()
