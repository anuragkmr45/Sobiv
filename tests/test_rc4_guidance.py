"""Keep key evidence requirements in the skill body. This checks text only."""
from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def workflow(name):
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    return text.split("## Workflow\n", 1)[1].split("## Handoff", 1)[0].lower()


class EvidenceGuidance(unittest.TestCase):
    def test_identifiers_alone_do_not_prove_transport(self):
        text = workflow("verify-change")
        self.assertIn("field name or status number", text)
        self.assertIn("transport protocol", text)
        self.assertIn("adapter, binding contract or observed exchange", text)
        self.assertIn("unobserved", text)

    def test_reuse_has_a_snapshot_boundary(self):
        for name in ("bootstrap-project-context", "refresh-context"):
            with self.subTest(skill=name):
                text = workflow(name)
                self.assertIn("reuse", text)
                self.assertIn("unchanged snapshot", text)
                self.assertIn("reread", text)
                self.assertIn("gaps, changes, conflicts or requested checks", text)

    def test_reuse_keeps_scope_and_final_verification(self):
        setup = workflow("bootstrap-project-context")
        self.assertIn("descriptions first", setup)
        self.assertIn("authorized root", setup)
        for name in ("bootstrap-project-context", "refresh-context"):
            self.assertIn("final diff", workflow(name))

    def test_review_separates_assertion_from_protocol_effect(self):
        text = workflow("review-change")
        for term in ("return value", "test assertion", "field name or status number",
                     "transport protocol", "adapter, binding contract or observed exchange",
                     "unobserved", "downstream"):
            with self.subTest(term=term):
                self.assertIn(term, text)
