"""Regression controls for coverage, untrusted text and snapshot changes."""
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import context_index as ci


class Retrieval(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.paths = []

    def add(self, k, v):
        p = self.root / k
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(v, encoding='utf8')
        self.paths.append(k)
        return p

    def open(self):
        return ci.Session(self.root, self.paths, workflow='explore-codebase', grant='authorized',
                          constraints=['read-only'])

    def test_diversity_avoids_repeated_metadata_starvation(self):
        for i in range(120):
            self.add(f'lib/extension-{i}/package.json', '{"name":"extension-'+str(i)+'"}')
        self.add('bridge/new.py', 'def bind(value): return value')
        self.add('archive/reader.py', 'def read(x): return x.key')
        self.add('docs/operations.md', 'Receiver coverage is partial.')
        self.add('lib/isolated/package.json', '{"name":"bridge"}')
        packet = self.open().packet(['bridge'], budget=2500)
        self.assertIn('bridge/new.py', packet['evidence'])
        self.assertIn('archive/reader.py', packet['evidence'])
        self.assertIn('lib/isolated/package.json', packet['evidence'])
        self.assertIn('docs/operations.md', packet['evidence'])
        self.assertGreater(packet['coverage']['grouped_omissions'], 100)
        self.assertEqual(len(packet['evidence'])+packet['coverage']['omitted'], len(self.paths))

    def test_mode_change_invalidates_scope_evidence(self):
        path = self.add('guide.md', 'command restrictions')
        s = self.open()
        p = s.packet(['command'])
        s.remember('local', 'risk', ['guide.md'], critical=True)
        path.chmod(path.stat().st_mode ^ 0o100)
        other = s.packet(['command'])
        self.assertNotEqual(other['snapshot'], p['snapshot'])
        self.assertEqual(other['memory'][0]['state'], 'STALE')

    def test_external_target_never_retained(self):
        self.add('outside.md', '[external](https://sample.invalid/remote#subject)')
        s = self.open()
        s.packet(['external'])
        self.assertNotIn(b'sample.invalid', s.checkpoint()[0])
        self.assertTrue(s.dependencies('outside.md')['partial'])

    def test_nonliteral_and_unsupported_never_complete(self):
        self.add('code.py', 'import a, b\nimportlib.import_module(dynamic_name)\n')
        self.add('opaque.go', 'package main\nfunc main() {}\n')
        s = self.open()
        s.packet(['code'])
        self.assertTrue(s.dependencies('opaque.go')['partial'])
        self.assertEqual(s.dependencies('code.py')['unresolved'], ['a','b'])
        self.assertTrue(s.dependencies('code.py')['partial'])

    def test_partial_ref_limit_and_lost_source(self):
        p = self.add('main.py', ''.join('import alpha'+str(n)+'\n' for n in range(500)))
        s = self.open()
        s.packet(['alpha'])
        self.assertTrue(s.dependencies('main.py')['partial'])
        self.assertLessEqual(len(s.dependencies('main.py')['unresolved']), ci.MAX_REFS)
        s.packet(['alpha'], required=['main.py'])
        s.remember('subject', 'requirement', ['main.py'], critical=True)
        p.unlink()
        answer = s.packet(['alpha'])
        self.assertEqual(answer['required_missing'], ['main.py'])
        self.assertEqual(answer['memory'][0]['state'], 'STALE')

    def test_content_screen(self):
        self.add('placeholder.md', 'password = "synthetic_material_for_test_only"')
        s = self.open()
        answer = s.packet(['password'])
        self.assertFalse(answer['evidence'])
        self.assertNotIn(b'synthetic_material', s.checkpoint()[0])
