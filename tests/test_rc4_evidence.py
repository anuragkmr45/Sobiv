"""Empty labels and blank provenance do not describe a verified observation."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import agentkit


class NonblankProvenance(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / "handler.py").write_text("def run(): return 1\n", encoding="utf-8")

    def test_inspection_requires_nonblank_evidence(self):
        inventory = {"files": [{"path": "handler.py", "status": "INVENTORIED"}], "complete": True}
        record = {"path": "handler.py", "status": "INSPECTED", "reason": "Read handler", "evidence": " \t\n"}
        with self.assertRaises(agentkit.Invalid):
            agentkit.validate_contract("coverage", [record])
        self.assertTrue(agentkit.coverage(inventory, [record])["errors"])
        record["evidence"] = "handler.py:1"
        self.assertFalse(agentkit.coverage(inventory, [record])["errors"])

    def test_evidence_identifier_must_be_observable(self):
        observation = {"id": " \t", "classification": "SOURCE_VERIFIED", "claim": "Function run exists",
                       "snapshot": "synthetic", "locators": [{"path": "handler.py", "line": 1}]}
        with self.assertRaises(agentkit.Invalid):
            agentkit.validate_contract("evidence", [observation])
        with self.assertRaises(agentkit.Invalid):
            agentkit.evidence(self.root, [observation])
        observation["id"] = "run source"
        self.assertFalse(agentkit.evidence(self.root, [observation])["errors"])

    def test_optional_symbol_when_present_cannot_be_blank(self):
        locator = {"path": "handler.py", "symbol": "\u2003"}
        observation = {"id": "S1", "classification": "SOURCE_VERIFIED", "claim": "Function run exists",
                       "snapshot": "synthetic", "locators": [locator]}
        with self.assertRaises(agentkit.Invalid):
            agentkit.validate_contract("evidence", [observation])
        with self.assertRaises(agentkit.Invalid):
            agentkit.evidence(self.root, [observation])
        locator.pop("symbol")
        self.assertFalse(agentkit.evidence(self.root, [observation])["errors"])

    def test_module_id_cannot_be_blank(self):
        graph = {"schema_version": "1", "modules": [{"id": "  ", "root": "."}], "edges": []}
        with self.assertRaises(agentkit.Invalid):
            agentkit.validate_contract("graph", graph)
        with self.assertRaises(agentkit.Invalid):
            agentkit.impact(self.root, graph, [{"status": "M", "path": "handler.py"}])
