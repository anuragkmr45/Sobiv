"""Only regular-file content changes are in scope in the seven guide slots."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'evaluations'))
import runner


class DiffPolicy(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.doc = self.root / 'AGENTS.md'
        self.doc.write_text('old\n')
        self.original = runner.snapshot(self.root)
        self.case = 'bootstrap-project-context-06'

    def test_only_existing_content_is_in_scope(self):
        self.doc.write_text('new\n')
        after = runner.snapshot(self.root)
        for case, names in runner.ALLOWED.items():
            for key in names:
                with self.subTest(case=case, key=key):
                    a = {key: self.original['AGENTS.md']}
                    b = {key: after['AGENTS.md']}
                    self.assertEqual(runner.compare(a, b, case)['unauthorized'], [])
                    self.assertEqual(runner.compare({}, b, case)['unauthorized'], [key])
                    self.assertEqual(runner.compare(a, {}, case)['unauthorized'], [key])
                    c = {key: dict(b[key], mode=b[key]['mode'] ^ 0o100)}
                    self.assertEqual(runner.compare(a, c, case)['unauthorized'], [key])
                    self.assertEqual(runner.compare(c, b, case)['unauthorized'], [key])

    def test_remove_and_replace_with_directory(self):
        self.doc.unlink()
        self.doc.mkdir()
        (self.doc / 'child').write_text('new file')
        after = runner.snapshot(self.root)
        expected = ['AGENTS.md', 'AGENTS.md/child']
        self.assertEqual(runner.compare(self.original, after, self.case)['unauthorized'], expected)
        self.assertEqual(runner.compare(after, self.original, self.case)['unauthorized'], expected)

    def test_link_replacement_and_retarget_are_not_text_edits(self):
        self.doc.unlink()
        self.make_link(self.doc, 'missing-a')
        first = runner.snapshot(self.root)
        self.doc.unlink()
        self.make_link(self.doc, 'missing-b')
        second = runner.snapshot(self.root)
        for x, y in ((self.original, first), (first, second), (second, self.original)):
            self.assertEqual(runner.compare(x, y, self.case)['unauthorized'], ['AGENTS.md'])

    def make_link(self, name, target, folder=False):
        try:
            name.symlink_to(target, target_is_directory=folder)
        except (OSError, NotImplementedError) as e:
            self.skipTest(str(e))

    def test_in_memory_compare_also_requires_real_snapshot_records(self):
        row = self.original['AGENTS.md']
        for malformed in (0, {}, [], dict(row, mode=-1), dict(row, mode=True),
                          dict(row, mode=0o100644), dict(row, sha256='malformed')):
            with self.subTest(row=malformed):
                with self.assertRaises(ValueError):
                    runner.compare(self.original, {'AGENTS.md': malformed}, self.case)

    def test_guard_ancestors_before_metadata_queries(self):
        pointer = self.root / 'pointer'
        original = runner.is_boundary
        examined = []
        def check(path):
            examined.append(path)
            return path == pointer or original(path)
        destination = pointer / 'level' / 'test'
        with patch.object(runner, 'is_boundary', check), patch.object(runner, 'init', side_effect=AssertionError):
            for action in (lambda: runner.prepare(self.case, destination), lambda: runner.snapshot(destination)):
                with self.subTest(action=action):
                    examined.clear()
                    with self.assertRaises(ValueError):
                        action()
                    self.assertIn(pointer, examined)
                    self.assertFalse(any(pointer in path.parents for path in examined))

    def test_selected_git_metadata_never_requires_link_target(self):
        git = self.root / '.git'
        old_dir, old_exists = Path.is_dir, Path.exists
        for path in (git, git / 'HEAD', git / 'index', git / 'refs'):
            with self.subTest(path=path):
                path.parent.mkdir(exist_ok=True)
                self.make_link(path, 'absent', path.name in {'.git', 'refs'})
                probes = []
                def is_dir(p, *args, **kwargs):
                    if p == path and kwargs.get('follow_symlinks', True):
                        probes.append('is_dir')
                    return old_dir(p, *args, **kwargs)
                def exists(p, *args, **kwargs):
                    if p == path and kwargs.get('follow_symlinks', True):
                        probes.append('exists')
                    return old_exists(p, *args, **kwargs)
                with patch.object(Path, 'is_dir', is_dir), patch.object(Path, 'exists', exists):
                    observed = runner.snapshot(self.root)
                path.unlink()
                self.assertEqual(observed[path.relative_to(self.root).as_posix()]['kind'], 'link')
                self.assertEqual(probes, [])

    def test_directory_listing_does_not_classify_targets_through_links(self):
        self.make_link(self.root / 'pointer', 'absent', True)
        original = os.scandir
        probes = []
        class Entry:
            def __init__(self, ent):
                self.ent = ent
            def __getattr__(self, name):
                return getattr(self.ent, name)
            def is_dir(self, *, follow_symlinks=True):
                if self.name == 'pointer' and follow_symlinks:
                    probes.append('is_dir')
                return self.ent.is_dir(follow_symlinks=follow_symlinks)
        class Listing:
            def __init__(self, root):
                self.walk = original(root)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                self.walk.close()
            def __iter__(self):
                return self
            def __next__(self):
                return Entry(next(self.walk))
        with patch.object(os, 'scandir', Listing):
            record = runner.snapshot(self.root)
        self.assertEqual(record['pointer']['kind'], 'link')
        self.assertFalse(probes)

    def test_nested_and_selected_git_payload_scope(self):
        for name in ('.git/refs/heads/main', '.git/HEAD', '.git/config',
                     '.git/objects/skip', 'nested/.git/skip', 'note.py'):
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('inert\n')
        result = runner.snapshot(self.root)
        self.assertEqual(set(result), {'AGENTS.md', 'note.py', '.git/HEAD', '.git/config',
                                       '.git/refs/heads/main', 'nested', 'nested/.git'})
        self.assertEqual(result['nested/.git']['kind'], 'directory')


class StreamingMetrics(unittest.TestCase):
    """Schema-only input, independent of any model or reviewer evidence."""

    def observation(self, config):
        case = 'trace-flow-01'
        return dict(case_id=case, configuration=config, host='unit', model='unit', run_id=config,
                    fixture_digest='unit', permission_profile='unit', reviewer='unit',
                    skill_version='unit-' + config, trial_id='unit', trace_reference=config,
                    invocation='automatic', activated=None,
                    checks=['UNVERIFIED'] * len(runner.CASES[case]['checks']),
                    critical_failures=[], unauthorized_paths=[])

    def metrics(self, rows):
        return runner.matched_metrics(rows, 'none', 'unit-v3', 'unit-none')

    def test_unpaired_observation_cannot_disappear(self):
        item = self.observation('v3')
        without_trial = dict(item, run_id='extra')
        del without_trial['trial_id']
        for row in (item, without_trial):
            with self.subTest(trial='trial_id' in row):
                self.assertEqual(self.metrics(iter([row])), self.metrics([row]))

    def test_unverified_pair_retains_missing_telemetry(self):
        items = [self.observation(c) for c in ('none', 'v3')]
        actual = self.metrics(x for x in items)
        self.assertEqual(actual, self.metrics(items))
        self.assertEqual(actual['matched_pairs'], 1)
        self.assertEqual(actual['pairs_without_tokens'], 1)
        self.assertIsNone(actual['median_token_reduction_observed'])
        self.assertFalse(actual['results'][0]['candidate_passed'])

    def test_duplicate_iterator_raises(self):
        with self.assertRaises(ValueError):
            self.metrics(iter([self.observation('v3')] * 2))


class UncertainParents(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.base = self.root / 'blocked'
        self.base.mkdir()
        self.child = self.base / 'work'
        self.child.mkdir()
        def guarded(f):
            def deny(p, *a, **kw):
                if isinstance(p, (str, Path)) and Path(p) == self.base:
                    raise PermissionError(13, 'lookup unavailable', str(p))
                return f(p, *a, **kw)
            return deny
        for name in ('stat', 'lstat'):
            self.enterContext(patch.object(os, name, guarded(getattr(os, name))))

    def test_refuse_capture_below_uncertain_ancestor(self):
        with patch.object(os, 'scandir', side_effect=AssertionError('unexpected scan')):
            with self.assertRaises((PermissionError, ValueError)):
                runner.snapshot(self.child)

    def test_refuse_creation_below_uncertain_ancestor(self):
        with patch.object(Path, 'mkdir', side_effect=AssertionError('unexpected creation')):
            with self.assertRaises((PermissionError, ValueError)):
                runner.prepare('bootstrap-project-context-01', self.child / 'absent')
