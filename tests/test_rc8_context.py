"""Exercise the optional, local, content-verified context layer in disposable non-secret roots."""
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
import context_index as ci

WORKFLOWS = sorted(p.name for p in (TOOLS.parent / 'skills').iterdir())


class Context(unittest.TestCase):
    def setUp(self):
        top = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = top / 'approved'
        self.root.mkdir()
        self.files = {
            'AGENTS.md': 'Follow the [api](api.py). Never run a build here.',
            'api.py': 'from lib.guard import check\n\ndef call(x): return check(x)\n',
            'lib/guard.py': 'def check(x): return x != 0\n',
            'ui.ts': "import { check } from './client';\n",
            'client.ts': 'export function check(x: number) {return x !== 0}\n',
            'routes.json': '{"job.created":"lib/guard.py:check"}\n',
            'unused/info.txt': 'Unrelated human notes.\n'
        }
        for name, text in self.files.items():
            self.put(name, text)

    def put(self, name, text):
        p = self.root / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(text, encoding='utf-8')
        return p

    def session(self, *, workflow='trace-flow', grant='read-42', paths=None, root=None, resume=None):
        return ci.Session(root or self.root, sorted(self.files) if paths is None else paths,
                          workflow=workflow, grant=grant, constraints=['no-execution', 'preserve-edits'],
                          resume=resume)

    def test_content_addressed_reuse_and_relink(self):
        s = self.session()
        out = s.packet(['check'])
        self.assertEqual(out['coverage']['parsed'], len(self.files))
        self.assertEqual(out['coverage']['reused'], 0)
        self.assertEqual(s.dependencies('api.py')['resolved'], ['lib/guard.py'])
        self.assertEqual(s.dependencies('ui.ts')['resolved'], ['client.ts'])
        self.assertEqual(s.dependencies('routes.json')['resolved'], ['lib/guard.py'])
        self.assertEqual(s.dependencies('AGENTS.md')['resolved'], ['api.py'])
        other = s.packet(['check'])
        self.assertEqual(other['coverage']['reused'], len(self.files))
        self.assertEqual(other['snapshot'], out['snapshot'])
        self.assertFalse(other['evidence'])
        self.assertGreater(other['coverage']['already_delivered'], 0)
        (self.root / 'client.ts').unlink()
        third = s.packet(['check'])
        self.assertNotEqual(out['snapshot'], third['snapshot'])
        self.assertEqual(s.dependencies('ui.ts')['resolved'], [])
        self.assertTrue(s.dependencies('ui.ts')['unresolved'])
        self.assertEqual(third['coverage']['unavailable'], ['client.ts'])

    def test_freshness_retention_and_restart_all_workflows(self):
        for name in WORKFLOWS:
            with self.subTest(name=name):
                path = self.put('lib/guard.py', self.files['lib/guard.py'])
                s = self.session(workflow=name)
                packet = s.packet(['guard'], required=['lib/guard.py'])
                s.remember('guard-change', 'risk', ['lib/guard.py'], critical=True)
                saved = s.checkpoint()
                self.assertNotIn(b'return x', saved[0])
                resumed = self.session(workflow=name, resume=saved)
                cold = resumed.packet(['guard'])
                self.assertEqual(cold['snapshot'], packet['snapshot'])
                self.assertEqual(cold['memory'][0]['state'], 'CURRENT')
                self.assertEqual(cold['constraints'], ['no-execution', 'preserve-edits'])
                self.assertIn('lib/guard.py', cold['evidence'])
                previous = path.stat()
                path.write_text(self.files['lib/guard.py'].replace('!=', '=='), encoding='utf-8')
                os.utime(path, ns=(previous.st_atime_ns, previous.st_mtime_ns))
                self.assertEqual(path.stat().st_size, previous.st_size)
                stale = self.session(workflow=name, resume=saved).packet(['guard'])
                self.assertNotEqual(packet['snapshot'], stale['snapshot'])
                self.assertEqual(stale['memory'][0]['state'], 'STALE')
                self.assertEqual(stale['coverage']['parsed'], 1)
                self.assertIn('==', str(stale['evidence']['lib/guard.py']))
                self.assertNotIn('!=', str(stale['evidence']['lib/guard.py']))
                with self.assertRaises(ci.Invalid):
                    self.session(workflow=name, resume=saved, grant='withdrawn')
                with self.assertRaises(ci.Invalid):
                    self.session(workflow=name, resume=saved, paths=['api.py'])

    def test_binding_rejects_forged_state_and_foreign_root(self):
        s = self.session()
        s.packet(['api'])
        raw, pin = s.checkpoint()
        second = self.root.parent / 'same-content'
        shutil.copytree(self.root, second)
        for altered in [(raw + b'\n', pin), (raw, '0'*64), (b'{}', hashlib.sha256(b'{}').hexdigest())]:
            with self.assertRaises(ci.Invalid):
                self.session(resume=altered)
        with self.assertRaises(ci.Invalid):
            self.session(root=second, resume=(raw, pin))
        with self.assertRaises(ci.Invalid):
            self.session(workflow='review-change', resume=(raw, pin))
        with self.assertRaises(ci.Invalid):
            ci.Session(self.root, sorted(self.files), workflow='trace-flow', grant='read-42',
                       constraints=['permit-execution'], resume=(raw, pin))

    def test_critical_survives_compaction_and_cannot_be_silently_dropped(self):
        s = self.session()
        s.packet(['guard'], required=['lib/guard.py'])
        s.remember('required-check', 'requirement', ['lib/guard.py'], critical=True)
        state = s.checkpoint(max_bytes=1100)
        self.assertLessEqual(len(state[0]), 1100)
        recovered = self.session(resume=state)
        packet = recovered.packet(['unrelated'], budget=2000)
        self.assertLessEqual(len(ci.encode(packet)), 2000)
        self.assertIn('lib/guard.py', packet['evidence'])
        self.assertEqual(packet['memory'][0]['key'], 'required-check')
        with self.assertRaises(ci.Invalid):
            s.checkpoint(max_bytes=120)
        with self.assertRaises(ci.Invalid):
            s.packet(['guard'], budget=128, required=['lib/guard.py'])
        with self.assertRaises(ci.Invalid):
            s.remember('required-check', 'decision', ['api.py'], critical=False)

    def test_omissions_and_explicit_reread(self):
        for i in range(35):
            k = f'source/{i}.txt'
            self.files[k] = 'scoped ' + 'q' * 450
            self.put(k, self.files[k])
        s = self.session()
        packet = s.packet(['scoped'], budget=2800, required=['api.py'])
        self.assertGreater(packet['coverage']['omitted'], 1)
        self.assertLessEqual(len(ci.encode(packet)), 2800)
        self.assertIn('api.py', packet['evidence'])
        self.assertIn('api.py', s.packet(['scoped'], required=['api.py'])['evidence'])
        with self.assertRaises(ci.Invalid):
            s.packet(['scoped'], required=['not-approved.py'])

    def test_unsafe_paths_and_ambiguous_scope(self):
        for key in ('../api.py', '/api.py', '.git/index', 'lib/../api.py', 'AUX.txt', 't\\u.py',
                    'settings/.ENV', 'id_rsa', 'credentials.json', '.codex/auth.json',
                    'key.pem', 'secret.key', '.ssh/config', 'vendor/.git/config',
                    'access_tokens.json', '.agents/skills/x/SKILL.md'):
            with self.subTest(key=key), self.assertRaises(ci.Invalid):
                self.session(paths=[key]).packet(['api'])
        for keys in ([], ['api.py', 'API.PY'], ['a.py', 'a.py'], ['a\u0301.py', 'á.py']):
            with self.assertRaises(ci.Invalid):
                self.session(paths=keys)

    def test_filesystem_boundaries(self):
        (self.root / 'link.py').symlink_to(self.root / 'api.py')
        (self.root / 'dir').symlink_to(self.root / 'lib', target_is_directory=True)
        os.link(self.root / 'api.py', self.root / 'alias.py')
        self.put('external/.git', 'gitdir: outside')
        self.put('external/code.py', 'content must not escape')
        if hasattr(os, 'mkfifo'):
            os.mkfifo(self.root / 'pipe.txt')
        for key in ('link.py', 'api.py', 'alias.py', 'dir/guard.py', 'external/code.py', 'pipe.txt'):
            with self.subTest(key=key):
                result = self.session(paths=[key]).packet(['code'])
                self.assertFalse(result['evidence'])
                self.assertEqual(result['coverage']['unavailable'], [key])
        with self.assertRaises(ci.Invalid):
            self.session(root=self.root / 'dir', paths=['guard.py'])

    def test_invalid_utf8_binary_and_oversize(self):
        for raw in (b'\xff\xff', b'\x00hidden', b'a'*(ci.MAX_FILE+1)):
            (self.root / 'api.py').write_bytes(raw)
            value = self.session(paths=['api.py']).packet(['api'])
            self.assertEqual(value['coverage']['unavailable'], ['api.py'])
            self.assertFalse(value['evidence'])

    def test_ambiguity_does_not_prove_dependency(self):
        self.put('client.js', 'export function check(){}')
        s = self.session(paths=['client.ts', 'client.js', 'ui.ts'])
        s.packet(['check'])
        info = s.dependencies('ui.ts')
        self.assertFalse(info['resolved'])
        self.assertTrue(info['unresolved'])
        with self.assertRaises(ci.Invalid):
            s.dependencies('../unapproved')

    def test_bound_on_work_and_untrusted_terms(self):
        for values in ([], [''], ['x'] * 20, ['y'*5000], [True], ['a\0b']):
            with self.assertRaises(ci.Invalid):
                self.session().packet(values)
        with self.assertRaises(ci.Invalid):
            self.session(paths=['a.py']*(ci.MAX_FILES+1))
        with self.assertRaises(ci.Invalid):
            self.session().packet(['api'], budget=True)
