"""Reject ambiguous live module identities without folding distinct source names."""
import sys
import tempfile
import unittest
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import agentkit


class PhysicalModuleRoots(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / 'dependent').mkdir()
        (self.root / 'dependent/uses.txt').write_text('Uses component\n', encoding='utf-8')

    def graph(self, name, alternate=None):
        items = [{'id': 'all', 'root': '.'}, {'id': 'component', 'root': name},
                 {'id': 'dependent', 'root': 'dependent'}]
        if alternate:
            items.append({'id': 'other', 'root': alternate})
        return {'schema_version': '1', 'modules': items,
                'edges': [{'provider': 'component', 'consumer': 'dependent',
                           'evidence': 'dependent/uses.txt'}]}

    def pair(self, a, b):
        folder, spelling = self.root / a, self.root / b
        folder.mkdir()
        (folder / "item.kt").write_text("class Entry\n", encoding="utf-8")
        same = spelling.is_dir() and spelling.samefile(folder)
        if not same:
            # A separate directory is a distinct declaration even if names fold alike.
            spelling.mkdir()
        return same

    def check_identity(self, a, b, both):
        same = self.pair(a, b)
        graph = self.graph(a, b if both else None)
        data = [{'status': 'M', 'path': b + '/item.kt'}]
        if same:
            with self.assertRaisesRegex(agentkit.Invalid, 'alias|ambiguous'):
                agentkit.impact(self.root, graph, data)
        else:
            expected = ['other'] if both else ['all']
            self.assertEqual(agentkit.impact(self.root, graph, data)['direct'], expected)
        canonical = agentkit.impact(self.root, self.graph(a), [{'status': 'M', 'path': a + '/item.kt'}])
        self.assertEqual(canonical['affected'], ['component', 'dependent'])

    def test_two_case_spellings(self):
        self.check_identity('Parts', 'parts', True)

    def test_one_case_spelling_with_different_change(self):
        self.check_identity('Parts', 'parts', False)

    def test_two_unicode_spellings(self):
        self.check_identity('Café', unicodedata.normalize('NFD', 'Café'), True)

    def test_one_unicode_spelling_with_different_change(self):
        self.check_identity('Café', unicodedata.normalize('NFD', 'Café'), False)

    def test_renamed_path_checks_earlier_spelling(self):
        same = self.pair('Section', 'SECTION')
        graph = self.graph('Section')
        data = [{'status': 'R', 'old_path': 'SECTION/item.kt', 'path': 'dependent/moved.kt'}]
        if same:
            with self.assertRaisesRegex(agentkit.Invalid, 'alias|ambiguous'):
                agentkit.impact(self.root, graph, data)
        else:
            self.assertEqual(agentkit.impact(self.root, graph, data)['direct'], ['all', 'dependent'])

    def test_absent_historical_module_stays_separate(self):
        graph = self.graph('Old', 'old')
        result = agentkit.impact(self.root, graph, [{'status': 'D', 'path': 'Old/removed'}])
        self.assertEqual(result['unavailable_module_roots'], ['Old', 'old'])
        self.assertEqual(result['affected'], ['component', 'dependent'])
        self.assertTrue(result['unknown_impact'])

    def test_folded_names_with_distinct_directory_identities(self):
        # Full case folding alone cannot decide physical identity.
        name, other = 'Straße', 'Strasse'
        self.assertEqual(name.casefold(), other.casefold())
        self.check_identity(name, other, True)
