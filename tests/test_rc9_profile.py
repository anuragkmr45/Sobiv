"""Standalone profiles stay independent from host editing, helper and fixture capabilities."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools'), str(ROOT/'evaluations')]
import context_index
import release_preflight as release
import runner


class Catalog(unittest.TestCase):
    def test_catalog_and_roles(self):
        expected=set(release.NAMES)
        self.assertEqual(len(expected),7)
        self.assertEqual(context_index.WORKFLOWS,expected)
        self.assertEqual({r['skill'] for r in runner.CASES.values()},expected)
        self.assertEqual(len(runner.READY),39)
        v2=ROOT/'evaluations/fixtures/v2'
        self.assertEqual(runner.V2_SKILLS,expected-{'bootstrap-project-context'})
        self.assertEqual({p.name for p in v2.iterdir()},{n+'.txt' for n in runner.V2_SKILLS})
        with tempfile.TemporaryDirectory() as temp:
            fixture=Path(temp).resolve()/'sample'
            runner.prepare('bootstrap-project-context-03',fixture)
            controls=fixture/'.agents/skills'
            self.assertEqual({p.name for p in controls.iterdir()},runner.V2_SKILLS)
            for name in runner.V2_SKILLS:
                body=(controls/name/'SKILL.md').read_bytes()
                self.assertEqual(body,(v2/(name+'.txt')).read_bytes())
                self.assertTrue(body.startswith(f'---\nname: {name}\n'.encode()))
        self.assertEqual(runner.ALLOWED,{
            'bootstrap-project-context-06':['AGENTS.md'],
            'refresh-context-01':['AGENTS.md','docs/commands.md'],
            'refresh-context-04':[],
            'refresh-context-06':['AGENTS.md','api/AGENTS.md','docs/examples.md','worker/AGENTS.md']})

    def copy(self):
        kit=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for name in ('skills','governance'):
            shutil.copytree(ROOT/name,kit/name)
        shutil.copyfile(ROOT/'VERSION',kit/'VERSION')
        self.assertFalse(release.registry_errors(kit))
        return kit,kit/'governance/registry.json'

    def test_profile_cannot_rename_or_extend_itself(self):
        kit,reg=self.copy()
        original=reg.read_text()
        for case in ('profile','extra','duplicate','missing','unrecognized'):
            data=json.loads(original)
            if case=='profile':
                data['profile']='extended/1'
            elif case=='extra':
                data['allowed_edit']='*'
            elif case=='duplicate':
                data['skills'].append(data['skills'][0])
            elif case=='missing':
                data['skills'].pop()
            else:
                data['skills'][0]['id']='implement-change'
            reg.write_text(json.dumps(data))
            with self.subTest(case=case):
                self.assertTrue(release.registry_errors(kit))

    def test_resource_shape_even_after_repin(self):
        kit,reg=self.copy()
        data=json.loads(reg.read_text())
        row=data['skills'][0]
        folder=kit/'skills'/row['id']
        added=folder/'assets'/'extra.md'
        added.write_text('extra')
        row['file_sha256']['assets/extra.md']=hashlib.sha256(added.read_bytes()).hexdigest()
        reg.write_text(json.dumps(data))
        self.assertTrue(release.registry_errors(kit))

    def test_topology_including_empty_directory_and_hard_link(self):
        kit,_=self.copy()
        folder=kit/'skills'/'review-change'
        (folder/'unused').mkdir()
        self.assertTrue(release.registry_errors(kit))
        (folder/'unused').rmdir()
        os.link(folder/'SKILL.md',kit/'other')
        self.assertTrue(release.registry_errors(kit))

    def test_repinning_a_misnamed_skill_is_insufficient(self):
        kit,reg=self.copy()
        data=json.loads(reg.read_text())
        row=data['skills'][0]
        path=kit/'skills'/row['id']/'SKILL.md'
        path.write_text(path.read_text().replace('name: '+row['id'],'name: other',1))
        row['file_sha256']['SKILL.md']=hashlib.sha256(path.read_bytes()).hexdigest()
        reg.write_text(json.dumps(data))
        self.assertTrue(release.registry_errors(kit))

    def test_identical_replacement_at_open_is_not_the_checked_file(self):
        kit,_=self.copy()
        victim=kit/'skills'/'trace-flow'/'SKILL.md'
        twin=kit/'new'
        shutil.copyfile(victim,twin)
        real=os.open
        def changed(name,*args,**kwargs):
            if name==victim:
                twin.replace(victim)
            return real(name,*args,**kwargs)
        with patch.object(release.a.os,'open',side_effect=changed):
            self.assertTrue(release.registry_errors(kit))
        self.assertFalse(twin.exists())
