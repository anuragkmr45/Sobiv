"""Regression coverage for ownership and consumer traversal at the project root."""
from pathlib import Path
import itertools
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import agentkit


class ModuleOwnership(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for folder in ("q/sub", "π", "consumer"):
            (self.root / folder).mkdir(parents=True)
        (self.root / "edges.md").write_text("Declared consumer of q\n", encoding="utf-8")
        self.modules = [
            {"id": "workspace", "root": "."},
            {"id": "quantity", "root": "q"},
            {"id": "child", "root": "q/sub"},
            {"id": "conversion", "root": "π"},
            {"id": "consumer", "root": "consumer"},
        ]
        self.edges = [{"provider": "quantity", "consumer": "consumer", "evidence": "edges.md"}]

    def run_impact(self, *changes):
        graph = {"schema_version": "1", "modules": self.modules, "edges": self.edges}
        return agentkit.impact(self.root, graph, list(changes))

    def test_project_root_cannot_shadow_consumer(self):
        outcome = self.run_impact({"status": "M", "path": "q/limit.json"})
        self.assertEqual(outcome["direct"], ["quantity"])
        self.assertEqual(outcome["affected"], ["consumer", "quantity"])
        self.assertEqual(outcome["edges"], self.edges)
        self.assertTrue(outcome["unknown_impact"])

    def test_rename_resolves_each_end_independently(self):
        outcome = self.run_impact({"status": "R", "old_path": "π/old", "path": "q/new"})
        self.assertEqual(outcome["direct"], ["conversion", "quantity"])
        self.assertEqual(outcome["affected"], ["consumer", "conversion", "quantity"])

    def test_most_specific_parent_regardless_of_graph_order(self):
        cases = {"q": "quantity", "q/sub/current": "child", "q/other": "quantity",
                 "queue/new": "workspace", "readme": "workspace", "π/item": "conversion"}
        for order in itertools.permutations(self.modules[:3]):
            self.modules[:3] = order
            for path, expected in cases.items():
                with self.subTest(path=path, first=order[0]["id"]):
                    result = self.run_impact({"status": "M", "path": path})
                    self.assertEqual(result["direct"], [expected])

    def test_deleted_short_root_and_cycle(self):
        self.modules.append({"id": "d", "root": "d"})
        for source, target in (("d", "quantity"), ("consumer", "d")):
            self.edges.append({"provider": source, "consumer": target, "evidence": "edges.md"})
        outcome = self.run_impact({"status": "D", "path": "d/old"})
        self.assertEqual(outcome["direct"], ["d"])
        self.assertEqual(outcome["affected"], ["consumer", "d", "quantity"])
        self.assertEqual(outcome["unavailable_module_roots"], ["d"])

    def test_absent_root_owner_leaves_unrelated_path_unmapped(self):
        self.modules = self.modules[1:]
        result = self.run_impact({"status": "M", "path": "other/x"})
        self.assertEqual(result["unmapped"], ["other/x"])
        self.assertEqual(result["direct"], [])

    def test_deep_historical_path_uses_nearest_known_owner(self):
        path = "q/sub/" + "x/" * 1500 + "prior.py"
        result = self.run_impact({"status": "D", "path": path})
        self.assertEqual(result["direct"], ["child"])
        self.assertEqual(result["affected"], ["child"])
