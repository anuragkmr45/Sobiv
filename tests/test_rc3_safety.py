"""Synthetic local boundary and evidence controls. Never run on user data."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'evaluations')]
import agentkit as a
import runner as r


class Safety(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.repo = self.root/'repo'
        self.repo.mkdir()

    def link(self, target, path):
        try:
            os.link(target, path)
        except (OSError, NotImplementedError) as error:
            self.skipTest('host does not support hard links here: '+str(error))

    def test_alias_excluded_from_inventory_and_reads(self):
        marker = self.root/'outside.txt'
        marker.write_text('only a marker')
        self.link(marker, self.repo/'guide.md')
        with self.assertRaises(a.Invalid):
            a.read(self.repo, 'guide.md')
        self.assertEqual(a.inventory(self.repo, force_fs=True)['files'][0]['status'], 'BOUNDARY')

    def test_fixture_must_not_hash_aliased_files(self):
        marker = self.root/'outside.txt'
        marker.write_text('only a marker')
        self.link(marker, self.repo/'alias.txt')
        with self.assertRaises(ValueError):
            r.snapshot(self.repo)

    def test_sensitive_ancestor(self):
        (self.repo/'.env.local').mkdir()
        (self.repo/'.env.local/notes.md').write_text('synthetic exclusion check')
        with self.assertRaises(a.Invalid):
            a.read(self.repo, '.env.local/notes.md')

    def test_private_client_state(self):
        for p in ('.codex/auth.json', '.config/gh/hosts.yml', '.docker/config.json', '.git-credentials'):
            with self.subTest(path=p):
                self.assertTrue(a.sensitive(p))

    def test_git_pointer_requires_isolated_materialization(self):
        (self.repo/'.git').write_text('gitdir: ../metadata\n')
        with patch.object(a, 'git', side_effect=AssertionError('unexpected Git dispatch')):
            with self.assertRaises(a.Invalid):
                a.inventory(self.repo)

    def test_git_config_alias_is_not_a_trusted_checkout(self):
        (self.repo/'.git').mkdir()
        marker = self.root/'marker'
        marker.write_text('[core]\n')
        self.link(marker, self.repo/'.git/config')
        with patch.object(a, 'git', side_effect=AssertionError('unexpected Git dispatch')):
            with self.assertRaises(a.Invalid):
                a.inventory(self.repo)

    def test_duplicate_across_configs_is_not_fresh_evidence(self):
        # Schema unit data only, never used as an observation.
        row = dict(case_id='trace-flow-01', configuration='none', run_id='one-session',
                   host='unit', model='unit', fixture_digest='unit', skill_version='none',
                   permission_profile='unit', reviewer='unit', trace_reference='unit',
                   invocation='automatic', activated=None, checks=['UNVERIFIED']*3,
                   critical_failures=[], unauthorized_paths=[])
        self.assertEqual(len(r.score([row])['run_results']), 1)
        other = dict(row, configuration='v3', skill_version='unit-candidate')
        with self.assertRaises(ValueError):
            r.score([row, other])

    def test_reject_whitespace_trial(self):
        row = dict(case_id='trace-flow-01', configuration='none', run_id='one-session',
                   host='unit', model='unit', fixture_digest='unit', skill_version='none',
                   permission_profile='unit', reviewer='unit', trace_reference='unit',
                   invocation='automatic', activated=None, checks=['UNVERIFIED']*3,
                   trial_id='  ', critical_failures=[], unauthorized_paths=[])
        with self.assertRaises(ValueError):
            r.score([row])

    def test_nonstring_dependency_is_not_an_edge(self):
        (self.repo/'package.json').write_text('{"name":"a","dependencies":{"other": false}}')
        (self.repo/'lib').mkdir()
        (self.repo/'lib/package.json').write_text('{"name":"other"}')
        modules = a.modules(self.repo, a.inventory(self.repo, force_fs=True))
        self.assertFalse(modules['edges'])
        self.assertTrue(modules['issues'])
