"""Dependency closure for wheel-only, no-deps installations."""
from pathlib import Path
import re
import sys
import unittest


class DependencyClosure(unittest.TestCase):
    def test_referencing_runtime_marker(self):
        text = (Path(__file__).resolve().parents[1]/'requirements.txt').read_text()
        self.assertRegex(text, re.compile(
            r'''^typing-extensions==\d+\.\d+\.\d+\s*;\s*python_version\s*<\s*["']3\.13["']\s*$''',
            re.MULTILINE))
        if sys.version_info < (3, 13):
            import typing_extensions
            self.assertTrue(hasattr(typing_extensions, 'TypeAliasType'))

    def test_scoring_dependencies_load(self):
        from jsonschema import Draft202012Validator
        self.assertTrue(Draft202012Validator({}).is_valid({}))
