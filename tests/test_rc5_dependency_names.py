"""Safety of name-based package candidates and accepted unknowns."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import agentkit


class NameEvidence(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for subdir in ('producer', 'user'):
            (self.root / subdir).mkdir()

    def inspect(self, manifest, key, value='workspace:*', field='dependencies'):
        consumer = {'name': 'user', field: {key: value}}
        for location, obj in [('producer', manifest), ('user', consumer)]:
            (self.root / location / 'package.json').write_text(json.dumps(obj), encoding='utf-8')
        return agentkit.modules(self.root, agentkit.inventory(self.root, force_fs=True))

    def test_invalid_names_cannot_invent_an_edge(self):
        for name in ('', '   ', 'two labels', 'word\n', 'a\u00a0b', 'bad\u0000value'):
            with self.subTest(name=name):
                result = self.inspect({'name': name}, name)
                self.assertFalse(result['edges'])
                self.assertEqual({i['path'] for i in result['issues']},
                                 {'producer/package.json', 'user/package.json'})

    def test_bad_name_type_differs_from_missing_name(self):
        for name in (None, ['list'], 4, False):
            with self.subTest(name=name):
                result = self.inspect({'name': name}, 'other')
                self.assertFalse(result['edges'])
                self.assertEqual(len(result['issues']), 1)
        unnamed = self.inspect({}, 'other')
        self.assertFalse(unnamed['issues'])
        self.assertFalse(unnamed['edges'])

    def test_aliased_registry_reference_does_not_point_to_a_namesake(self):
        for field in ('dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies'):
            with self.subTest(field=field):
                result = self.inspect({'name': 'cache'}, 'cache', 'npm:@external/store@^1', field)
                self.assertFalse(result['edges'])
                self.assertEqual(len(result['issues']), 1)
                self.assertIn('alias', result['issues'][0]['reason'])

    def test_do_not_reinterpret_an_external_alias_as_local(self):
        result = self.inspect({'name': 'dependency'}, 'install-as', 'npm:dependency@1')
        self.assertFalse(result['edges'])

    def test_valid_scoped_workspace_and_separate_ambiguity(self):
        result = self.inspect({'name': '@group/engine'}, '@group/engine')
        self.assertFalse(result['issues'])
        self.assertEqual(len(result['edges']), 1)
        edge = result['edges'][0]
        self.assertEqual((edge['provider'], edge['consumer'], edge['classification']),
                         ('producer', 'user', 'DECLARED_CANDIDATE'))
        self.assertEqual(edge['specifier'], 'workspace:*')
