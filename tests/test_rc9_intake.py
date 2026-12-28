"""Read-only evidence checks. No execution of fixture code."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from intake_view import Intake, local_paths, ci


def grant():
    return 'isolated-case'


class IntakeTests(unittest.TestCase):
    def open(self, files, workflow='explore-codebase'):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for path, text in files.items():
            file = root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding='utf-8')
        return Intake(root, sorted(files), grant, workflow=workflow)

    def test_definition_then_caller_then_prior_and_recheck(self):
        rows = ['# mention debit'] + ['# old'] * 260
        rows += ['def debit(a):', '    return a if a > 0 else 0'] + ['# pad'] * 320
        rows += ['def buy():', '    return debit(4)']
        s = self.open({'pkg/ops.py':'\n'.join(rows)})
        def ask(recheck=False):
            result = s.prepare(['debit'], mode='debug', recheck=recheck)
            s.delivered(result)
            return result
        first = ask()['evidence']['pkg/ops.py']
        self.assertIn('def debit(a):',first[2])
        self.assertEqual(first[1],len(rows))
        second = ask()['evidence']['pkg/ops.py']
        self.assertIn('return debit(4)',second[2])
        self.assertNotEqual(second[0],first[0])
        self.assertIn('pkg/ops.py',ask()['prior'])
        self.assertEqual(ask(True)['evidence']['pkg/ops.py'],first)
        self.assertFalse(s.direct or s.full)

    def test_js_declaration_beats_incidental_mention(self):
        rows = ['// the dispatchQueue hook'] + ['// old']*600
        rows += ['export const dispatchQueue = (v) => v + 1;']
        s = self.open({'client/hook.ts': '\n'.join(rows)})
        v = s.prepare(['dispatchQueue'],mode='cross')['evidence']['client/hook.ts']
        self.assertIn('export const dispatchQueue',v[2])
        self.assertGreater(v[0],500)

    def test_alias_reexport_and_indirect_consumer(self):
        files = {
            'svc/parse.py':'def legalUnits(n): return n >= 1\n',
            'svc/__init__.py':'from .parse import legalUnits as allowed\n',
            'api/total.py':'from svc import allowed as valid\n\ndef total(n):return valid(n)\n',
            'tests/test_total.py':'from api.total import total\nassert not total(-1)\n',
            'docs/total.md':'Order entry requires a positive whole number.\n',
            'clients/web.ts':'export { handleOrder as post } from "./submit";\n',
            'clients/submit.ts':'export const handleOrder = () => true;\n',
            'clients/checkout.ts':'import {post} from "./web"; post();\n',
        }
        s = self.open(files)
        py = s.prepare(['legalUnits'],mode='cross')['evidence']
        self.assertEqual(set(py),{n for n in files if not n.endswith('.ts')})
        js = s.prepare(['handleOrder'],mode='cross')['evidence']
        self.assertEqual(set(js),{n for n in files if n.endswith('.ts')})

    def test_focused_request_has_no_unrelated_filler(self):
        items = {'main.py':'def compute(): return 1', 'other.py':'x=4',
                 'tests/test_jobs.py':'assert True', 'docs/unused.md':'animal'}
        s = self.open(items)
        for mode in ('debug','verify','security','local','refresh','cross'):
            with self.subTest(mode=mode):
                q = s.prepare(['compute'],mode=mode)
                self.assertEqual(set(q['evidence']),{'main.py'})
                self.assertEqual(q['coverage']['omitted'],3)
        self.assertEqual(set(s.prepare(['compute'],mode='map')['evidence']),set(items))

    def test_direct_scope_never_expands(self):
        names=['AGENTS.md','lib/core.py','lib/AGENTS.md','lib/pyproject.toml','demo/off.py']
        self.assertEqual(local_paths(names,['lib/core.py']),sorted(names[:-1]))
        self.assertRaises(ci.Invalid,local_paths,names,['other.py'])
        s=self.open({name:'x' for name in names})
        self.assertRaises(ci.Invalid,s.prepare,['x'],mode='debug',required=['other.py'])
        self.assertRaises(ci.Invalid,s.prepare,['x'],mode='debug',changed=['other.py'])

    def test_required_and_resume_are_full_content(self):
        data={'rules.py':'# release\n'*300+'def allow(v):return False\n'}
        s=self.open(data)
        self.assertRaises(ci.Invalid,s.prepare,['allow'],mode='local',required=['rules.py'],budget=512)
        v=s.prepare(['allow'],mode='debug',required=['rules.py'])
        self.assertEqual(v['evidence']['rules.py'][2], data['rules.py'])
        self.assertFalse(s.full)
        s.delivered(v)
        s.index.remember('renew','risk',['rules.py'],critical=True)
        proof=s.index.checkpoint()
        restored=Intake(s.index.root,sorted(data),grant,resume=proof)
        new=restored.prepare(['missing'],mode='local')
        self.assertEqual(new['evidence']['rules.py'][2],data['rules.py'])
        self.assertFalse(restored.direct or restored.full)

    def test_no_complete_claim_on_budget_gap(self):
        s = self.open({'main.py':'# a\n' * 190 + 'def load(): return 7',
                       'README.md':'x'*450, 'deps.py':'from main import load'})
        v = s.prepare(['load'],mode='cross',budget=512)
        self.assertLessEqual(len(ci.encode(v)),512)
        self.assertGreater(v['coverage']['omitted'],0)
        self.assertTrue(v['coverage'].get('deferred'))
        self.assertRaises(ci.Invalid,s.prepare,['load'],mode='map',required=['main.py'],budget=512)

    def test_permissions_and_modes(self):
        s = self.open({'a.py':'def run():return 0\n'})
        self.assertRaises(ci.Invalid,s.prepare,['run'],mode='unknown')
        self.assertRaises(ci.Invalid,s.prepare,[],mode='local')
        v=s.prepare(['run'],mode='local')
        s.delivered(v)
        self.assertIn('prior',s.prepare(['run'],mode='local'))
        s.authorize=lambda:'changed'
        self.assertRaises(PermissionError,s.prepare,['run'],mode='local')
        self.assertFalse(s.sources or s.pending or s.full or s.direct)

    def test_companion_does_not_explode_on_manifests(self):
        items = {'manager/package.json':'{"name":"manager"}', 'manager/steps.ts':'export const flushWork = () => 1;'}
        for i in range(36):
            items[f'packages/zone-{i}/README.md']='Boilerplate only.'
            items[f'packages/zone-{i}/package.json']='{}'
        s = self.open(items)
        view = s.prepare(['flushWork'],mode='map')
        self.assertEqual(set(view['evidence']),{'manager/steps.ts','manager/package.json'})
        self.assertEqual(view['coverage']['omitted'],72)

    def test_local_alternative_and_retired_reference(self):
        items = {'layout/check.py':'def validate_code(value): return value.lower()\n',
                 'layout/screen.py':'def validate_code_strict(value): return value.isdigit()\n',
                 'other/check.py':'def validate_code_intrastate(v): return False\n',
                 'docs/current.md':'Use blueprints. Legacy clients read ../storage/format.json.',
                 'records/v1.md':'Past configuration at storage/format.json.',
                 'layout/load.py':'from .check import validate_code\n\ndef resolve(v): return validate_code(v)'}
        s=self.open(items)
        v=s.prepare(['resolve','blueprints'],mode='refresh')
        self.assertIn('layout/screen.py',v['evidence'])
        self.assertNotIn('other/check.py',v['evidence'])
        self.assertIn('records/v1.md',v['evidence'])
        self.assertGreaterEqual(s.audit['additional'],2)

    def test_public_task_defaults_and_opt_in_breadth(self):
        files = {'AGENTS.md':'Follow CONTRIBUTING.md', 'CONTRIBUTING.md':'Check units.',
                 'README.md':'Start in orders.py', 'pyproject.toml':'[tool.ruff]',
                 'orders.py':'def price():return 2\n', 'tests/test_price.py':'from orders import price',
                 'api.py':'from orders import price as cost', 'demo.py':'pass'}
        wanted = {'bootstrap-project-context':'onboard', 'explore-codebase':'local', 'trace-flow':'debug',
                  'plan-change':'plan', 'verify-change':'verify', 'review-change':'review', 'refresh-context':'refresh'}
        self.assertEqual(set(wanted), ci.WORKFLOWS)
        for flow, mode in wanted.items():
            with self.subTest(flow=flow):
                s = self.open(files,flow)
                v = s.prepare(['price'])
                self.assertEqual(s.audit['strategy'], mode)
                self.assertIn('orders.py',v['evidence'])
                self.assertNotIn('demo.py',v['evidence'])
                if mode=='onboard':
                    self.assertIn('README.md',v['evidence'])
                    self.assertIn('pyproject.toml',v['evidence'])
                if mode in ('plan','review','verify'):
                    self.assertIn('api.py',v['evidence'])
                    self.assertIn('tests/test_price.py',v['evidence'])
                w=s.prepare(['absent'],mode='map')
                self.assertIn('demo.py',w['evidence'])
        self.assertRaises(ci.Invalid,self.open,files,'implement-change')
        s=self.open(files)
        v=s.prepare(['price'],mode='reuse',changed=['orders.py'])
        self.assertEqual(v['evidence']['orders.py'][2],files['orders.py'])
        self.assertIn('api.py',v['evidence'])

    def test_mixed_receipt_does_not_commit_a_direct_read(self):
        s=self.open({'a.py':'stable\n','b.py':'next\n'})
        s.refresh()
        entry=dict(total=1,next_line=None,lines=['1 stable'])
        self.assertRaises(ci.Invalid,s.observe,'repo_read',{'a.py':entry,'b.py':entry},s.snapshot)
        self.assertFalse(s.direct or s.full)
        self.assertRaises(ci.Invalid,s.observe,'repo_read',{'a.py':dict(entry,total=True)},s.snapshot)
        self.assertRaises(ci.Invalid,s.observe,'repo_read',{'a.py':dict(entry,error='truncated')},s.snapshot)
        self.assertRaises(ci.Invalid,s.observe,'repo_read',{'foreign':entry},s.snapshot)
        self.assertFalse(s.direct or s.full)

    def test_outstanding_receipt_expires_on_new_query(self):
        s=self.open({'main.py':'pass'})
        packet=s.prepare(['main'],mode='local')
        self.assertRaises(ci.Invalid,s.prepare,[],mode='debug')
        self.assertRaises(ci.Invalid,s.delivered,packet)

    def test_literal_line_endings_and_excerpt_gaps(self):
        raw = '# line\r\n'*350+'def derive(x):\r\n    return x\r\n\r\n'
        s=self.open({'code.py':raw})
        v=s.prepare(['derive'],mode='cross')
        lo,total,part=v['evidence']['code.py']
        self.assertEqual(part,''.join(raw.splitlines(keepends=True)[lo-1:total]))
        self.assertEqual(v['coverage']['excerpted'],1)
        s.delivered(v)
        self.assertNotIn('code.py',s.full)

    def test_oversized_local_rules_cannot_be_silently_bypassed(self):
        files={'pkg/AGENTS.md':'Rule or exception.\n'*220,'pkg/a.py':'def cat():return 1'}
        s=self.open(files)
        v=s.prepare(['cat'],mode='local',budget=1024)
        self.assertNotIn('pkg/a.py',v['evidence'])
        self.assertIn('pkg/AGENTS.md', v['direct'])
        self.assertEqual(v['coverage']['deferred'],2)
        self.assertRaises(ci.Invalid,s.prepare,['cat'],mode='local',required=['pkg/a.py'],budget=1024)
