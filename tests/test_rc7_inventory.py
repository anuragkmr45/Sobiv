"""Optional directory counts never authorize a read or replace the inventory ledger."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import agentkit as kit


class DirectoryOverview(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def create(self, *names):
        for name in names:
            p = self.root / name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text('placeholder contents must stay private')

    def inventory(self, *opts):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = kit.main(['inventory', str(self.root), '--filesystem', *opts])
        self.assertNotIn('placeholder contents', output.getvalue())
        return code, json.loads(output.getvalue())

    def test_no_body_reads_and_summary_opt_in(self):
        self.create('AGENTS.md', 'ui/README.md', 'ui/package.json', 'ui/lib/x.py',
                    'worker/AGENTS.md', 'worker/Cargo.toml')
        with patch.object(kit, 'read', side_effect=AssertionError('unexpected content read')):
            _, full = self.inventory()
            _, counts = self.inventory('--summary')
            code, overview = self.inventory('--by-directory')
            self.assertEqual((code, overview), self.inventory('--summary', '--by-directory'))
        self.assertEqual(code, 0)
        self.assertEqual(len(full['files']), 6)
        self.assertFalse({'by_directory', 'file_records_omitted'} & full.keys())
        self.assertFalse({'by_directory', 'files'} & counts.keys())
        self.assertNotIn('files', overview)
        self.assertEqual(counts['snapshot'], overview['snapshot'])
        self.assertEqual(full['counts'], overview['counts'])
        group = overview['by_directory']
        self.assertEqual(group['other_inventoried'], 0)
        self.assertEqual(group['directories'], [
            {'directory': '.', 'filesystem': 1, 'guides': 1},
            {'directory': 'ui', 'filesystem': 3, 'manifests': 1},
            {'directory': 'worker', 'filesystem': 2, 'guides': 1, 'manifests': 1}])

    def test_withheld_and_ineligible_are_distinct(self):
        self.create('ok/start.py', '.internal/notes', 'x'*65+'/small', 'bad\x7f/small')
        (self.root/'pointer').symlink_to(self.root/'ok',target_is_directory=True)
        (self.root/'secrets').mkdir()
        (self.root/'nested').mkdir()
        (self.root/'nested/.git').mkdir()
        _, result = self.inventory('--by-directory')
        groups = result['by_directory']
        self.assertEqual(groups['directories'], [{'directory':'ok','filesystem':1}])
        self.assertEqual(groups['other_inventoried'], 3)
        self.assertEqual(result['counts']['SYMLINK'], 1)
        self.assertEqual(result['file_records_omitted'], sum(result['counts'].values()))
        for term in ('internal','bad','pointer','secrets','nested','x'*60):
            self.assertNotIn(term, json.dumps(groups))

    def test_source_counts_are_disjoint_and_do_not_disclose_filenames(self):
        rows = [dict(path=path,origin=origin,status=status) for path,origin,status in [
            ('api/AGENTS.md','tracked','INVENTORIED'),
            ('api/data.py','untracked','INVENTORIED'),
            ('api/b.py','untracked','INVENTORIED'),
            ('denied/unreadable.py','tracked','UNREADABLE'),
            ('absent/t.py','tracked','NOT_MATERIALIZED'),
            ('private/skip','tracked','EXCLUDED')]]
        original = json.dumps(rows)
        expected = {'directories':[dict(directory='api',tracked=1,untracked=2,guides=1)],
                    'other_inventoried':0}
        self.assertEqual(kit.directory_counts(rows), expected)
        self.assertEqual(json.dumps(rows), original)
        self.assertEqual(kit.directory_counts(list(reversed(rows))), expected)

    def test_bounded_rank_and_exact_tail(self):
        self.create(*(f'p{i:03}/f' for i in range(80)), 'zinc/f', 'zinc/g', 'zinc/h')
        _, result = self.inventory('--by-directory')
        groups = result['by_directory']
        self.assertEqual(len(groups['directories']), 24)
        self.assertEqual(groups['directories'][0], {'directory':'zinc','filesystem':3})
        self.assertEqual([r['directory'] for r in groups['directories'][1:]],
                         [f'p{i:03}' for i in range(23)])
        self.assertEqual(groups['other_inventoried'], 57)

    def test_truncation_does_not_look_like_full_coverage(self):
        self.create('a/one', 'b/two')
        code, result = self.inventory('--by-directory', '--limit', '1')
        self.assertEqual(code,2)
        self.assertFalse(result['complete'])
        self.assertEqual(result['file_records_omitted'], 1)
        self.assertEqual(len(result['by_directory']['directories']),1)
        self.assertTrue(result['issues'])

    def test_empty_scope(self):
        self.assertEqual(self.inventory('--by-directory')[1]['by_directory'],
                         {'directories': [], 'other_inventoried': 0})

    def test_grouping_scratch_is_bounded_on_wide_input(self):
        # The inventory list already exists. Measure only the optional aggregation.
        # Leave room for temporary allocations without retaining every directory.
        import tracemalloc
        entries = [dict(path=f'p{i:05}/module.py', origin='tracked', status='INVENTORIED')
                   for i in range(20000)]
        def measure():
            try:
                tracemalloc.start()
                result = kit.directory_counts(entries)
                return result, tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
        if tracemalloc.is_tracing():
            # Do not disturb an embedding profiler. Retain the functional check.
            result = kit.directory_counts(entries)
        else:
            result, peak = measure()
            self.assertLess(peak, 2_000_000)
        self.assertEqual(len(result['directories']), 24)
        self.assertEqual(result['other_inventoried'], len(entries)-24)

    def test_interleaved_root_files_and_common_prefixes(self):
        self.create('prod!other/c.py', 'prod-root.txt', 'prod/a.py', 'prod/docs/readme.md',
                    'prod0.txt', 'zz/end.py', 'AGENTS.md', 'prod.py')
        _, value = self.inventory('--by-directory')
        self.assertEqual(value['by_directory']['directories'], [
            {'directory':'.', 'filesystem':4, 'guides':1},
            {'directory':'prod','filesystem':2},
            {'directory':'prod!other','filesystem':1},
            {'directory':'zz','filesystem':1}])

    def test_repeated_out_of_order_directory_must_not_split_totals(self):
        entries = [dict(path=path, origin='tracked', status='INVENTORIED')
                   for path in ('b/first', 'z/middle', 'b/last')]
        with self.assertRaises(kit.Invalid):
            kit.directory_counts(entries)
