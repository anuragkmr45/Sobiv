"""An inventory overview must include what module discovery can identify."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import agentkit as kit


class ManifestAgreement(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.paths = ['console/Client.csproj', 'console/src/Library.csproj', 'console/Product.sln',
                      'console/README.md', 'console/Client.csproj.txt', 'console/.sln',
                      'console/Makefile', 'service/server.py', 'service/pyproject.toml', 'Root.sln']
        for path in self.paths:
            full = self.root / path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text('placeholder')
        self.inv = kit.inventory(self.root, force_fs=True)
        self.graph = dict(schema_version='1', modules=[dict(id='root', root='.')], edges=[])

    def test_directory_counts_include_solution_and_project_candidates(self):
        rows = kit.directory_counts(self.inv['files'])['directories']
        counts = {r['directory']:r.get('manifests', 0) for r in rows}
        candidates = {p for m in kit.modules(self.root, self.inv)['candidates'] for p in m['manifests']}
        self.assertEqual(candidates, {'console/Client.csproj', 'console/src/Library.csproj',
                                     'console/Product.sln', 'console/Makefile',
                                     'service/pyproject.toml', 'Root.sln'})
        self.assertEqual(counts, {'.':1, 'console':4, 'service':1})
        self.assertEqual(sum(counts.values()), len(candidates))

    def test_cross_cutting_endpoints_include_nested_projects(self):
        changes = [dict(status='R', old_path='former/Legacy.csproj', path='console/Client.csproj'),
                   dict(status='M', path='console/Product.sln'), dict(status='M', path='service/pyproject.toml'),
                   dict(status='D', path='console/Client.csproj.txt'), dict(status='A', path='console/.sln')]
        report = kit.impact(self.root, self.graph, changes)
        self.assertEqual(report['cross_cutting'], ['console/Client.csproj', 'console/Product.sln',
                                                 'former/Legacy.csproj', 'service/pyproject.toml'])
        self.assertEqual(report['direct'], ['root'])
        self.assertTrue(report['unknown_impact'])

    def test_project_names_never_override_a_boundary(self):
        rows = [dict(path='dir/linked.csproj',origin='tracked',status='SYMLINK'),
                dict(path='dir/missing.sln',origin='tracked',status='NOT_MATERIALIZED'),
                dict(path='dir/regular.py',origin='tracked',status='INVENTORIED')]
        self.assertEqual(kit.directory_counts(rows)['directories'],[dict(directory='dir',tracked=1)])
        inv = dict(self.inv, files=rows)
        self.assertEqual(kit.modules(self.root, inv)['candidates'], [])


class DependencyLocator(unittest.TestCase):
    """Static name matching must not reinterpret a locator as a version range."""
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for key in ('shared','real','app'):
            path = self.root/key
            path.mkdir()
            (path/'package.json').write_text('{"name":"'+key+'"}')

    def inspect(self, spec, field='dependencies'):
        import json
        (self.root/'app/package.json').write_text(json.dumps({'name':'app',field:{'shared':spec}}))
        return kit.modules(self.root, kit.inventory(self.root, force_fs=True))

    def test_workspace_locator_cannot_create_wrong_namesake(self):
        for field in ('dependencies','devDependencies','optionalDependencies','peerDependencies'):
            for spec in ('workspace:real@*','workspace:@team/real@~','workspace:../real',
                         'workspace:./real',' workspace:../real ', 'workspace:real@1.0.0'):
                with self.subTest(field=field, spec=spec):
                    data=self.inspect(spec,field)
                    self.assertFalse(data['edges'])
                    self.assertEqual(len(data['issues']),1)
                    self.assertEqual(data['issues'][0]['path'],'app/package.json')
                    self.assertIn(field,data['issues'][0]['reason'])

    def test_unresolved_workspace_alias_is_visible_without_a_namesake(self):
        (self.root/'shared/package.json').unlink()
        data = self.inspect('workspace:real@*')
        self.assertFalse(data['edges'])
        self.assertEqual(len(data['issues']),1)
        self.assertIn('dependencies',data['issues'][0]['reason'])

    def test_unrelated_external_sources_do_not_invalidate_every_manifest(self):
        (self.root/'shared/package.json').unlink()
        for value in ('file:../external','npm:other@^1','owner/repo'):
            with self.subTest(spec=value):
                data = self.inspect(value)
                self.assertFalse(data['edges'] or data['issues'])

    def test_external_locator_not_converted_to_local_edge(self):
        for spec in ('git+https://example.invalid/project.git', 'https://example.invalid/x.tgz',
                     'other/project','file:../real','link:../real','./real','..','../repo',
                     'portal:../real','local.tgz','example.tar.gz','git@example.invalid:other/project'):
            with self.subTest(spec=spec):
                data=self.inspect(spec)
                self.assertFalse(data['edges'])
                self.assertEqual(len(data['issues']),1)

    def test_supported_versions_remain_name_candidates(self):
        for spec in ('workspace:*','workspace:','workspace:~','workspace:^','workspace:^1.2.3',
                     'workspace:~2','workspace:1.0.0','workspace:>=1 <3','^1.0.0','latest','*'):
            with self.subTest(spec=spec):
                data=self.inspect(spec)
                self.assertFalse(data['issues'])
                self.assertEqual(len(data['edges']),1)
                edge=data['edges'][0]
                self.assertEqual((edge['consumer'], edge['provider'], edge['classification']),
                                 ('app','shared','DECLARED_CANDIDATE'))
                if spec in ('workspace:*','workspace:~','workspace:^','workspace:^1.2.3'):
                    self.assertEqual(edge['specifier'],spec)

    def test_untrusted_workspace_payload_is_not_an_output_field(self):
        import json
        for tail in ['DO_NOT_EMIT_THIS_MARKER@*','../DO_NOT_EMIT_THIS_MARKER',
                     'x\nDO_NOT_EMIT_THIS_MARKER','file:DO_NOT_EMIT_THIS_MARKER']:
            with self.subTest(case=tail[0]):
                data=self.inspect('workspace:'+tail)
                self.assertNotIn('DO_NOT_EMIT_THIS_MARKER',json.dumps(data))
                self.assertFalse(data['edges'])
                self.assertTrue(data['issues'])


class InventoryInstructions(unittest.TestCase):
    def test_by_directory_ledger_recovery_names_both_options(self):
        import contextlib, io, json
        with tempfile.TemporaryDirectory() as folder:
            for flags in (['--summary'],['--by-directory'],['--summary','--by-directory']):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = kit.main(['inventory', str(Path(folder).resolve()), '--filesystem', *flags])
                self.assertEqual(code,0)
                hint=json.loads(output.getvalue())['limitations'][-1]
                self.assertIn('--summary',hint)
                self.assertIn('--by-directory',hint)
