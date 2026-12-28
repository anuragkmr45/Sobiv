"""Exercise only synthetic project roots. No client startup, installation at HOME or network."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import install


def snapshot(path):
    return {p.relative_to(path): (p.stat().st_mode, p.read_bytes() if p.is_file() else None)
            for p in path.rglob('*')}


class LocalInstall(unittest.TestCase):
    def setUp(self):
        self.parent = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.repo = self.parent / 'project with spaces'
        self.repo.mkdir()
        self.target = self.repo / '.agents/skills'
        self.names = install.NAMES
        self.one = ('bootstrap-project-context',)

    def test_single_and_resource(self):
        install.stage(self.repo, self.one)
        self.assertEqual([p.name for p in self.target.iterdir()], list(self.one))
        self.assertEqual((self.target / self.one[0] / 'assets/guide.md').read_bytes(),
                         (ROOT / 'skills' / self.one[0] / 'assets/guide.md').read_bytes())
        install.stage(self.repo, self.one, check=True)

    def test_all_preserves_unrelated_and_rejects_a_second_copy(self):
        unrelated = self.target / 'user-skill'
        unrelated.mkdir(parents=True)
        (unrelated / 'SKILL.md').write_text('local content')
        (self.repo / 'AGENTS.md').write_text('owner instructions')
        before = snapshot(self.repo)
        install.stage(self.repo, self.names)
        installed = snapshot(self.repo)
        self.assertEqual({k: installed[k] for k in before}, before)
        self.assertEqual(len(list(self.target.rglob('SKILL.md'))), 8)
        install.stage(self.repo, self.names, check=True)
        with self.assertRaises(ValueError):
            install.stage(self.repo, self.names)
        self.assertEqual(snapshot(self.repo), installed)

    def test_conflict_on_last_or_case_alias_leaves_no_partial_batch(self):
        conflict = self.target / self.names[-1].upper()
        conflict.mkdir(parents=True)
        (conflict / 'local').write_text('work in progress')
        before = snapshot(self.repo)
        with self.assertRaises(ValueError):
            install.stage(self.repo, self.names)
        self.assertEqual(snapshot(self.repo), before)

    def test_no_changes_on_missing_check_or_invalid_selection(self):
        for names, check in [(self.names, True), (('implement-change',), False),
                             (self.one * 2, False), (('../x',), False)]:
            with self.assertRaises(ValueError):
                install.stage(self.repo, names, check=check)
        self.assertEqual(snapshot(self.repo), {})

    def test_edited_extra_or_replaced_file_fails_verification(self):
        install.stage(self.repo, self.one)
        guide = self.target / self.one[0] / 'assets/guide.md'
        original = guide.read_bytes()
        for change in ('edit', 'extra', 'hardlink', 'mode', 'missing'):
            with self.subTest(change=change):
                if change == 'edit':
                    guide.write_text('new local work')
                elif change == 'extra':
                    (guide.parent / 'extra').write_text('personal')
                elif change == 'hardlink':
                    os.link(guide, self.parent / 'alias')
                elif change == 'mode':
                    guide.chmod(0o700)
                else:
                    guide.unlink()
                before = snapshot(self.repo)
                with self.assertRaises(ValueError):
                    install.stage(self.repo, self.one, check=True)
                self.assertEqual(snapshot(self.repo), before)
                if change == 'hardlink':
                    (self.parent / 'alias').unlink()
                if change == 'extra':
                    (guide.parent / 'extra').unlink()
                guide.write_bytes(original)
                guide.chmod(0o600)

    def test_linked_ancestors_and_settings_are_rejected(self):
        other = self.parent / 'unrelated'
        other.mkdir()
        alias = self.parent / 'alias'
        alias.symlink_to(self.repo, target_is_directory=True)
        (self.repo / '.agents').symlink_to(other, target_is_directory=True)
        for project in (alias, self.repo, Path.home(), ROOT, ROOT / 'skills'):
            with self.assertRaises(ValueError):
                install.stage(project, self.one)
        self.assertEqual(snapshot(other), {})

    def test_tampered_source_rejected_before_creating_target(self):
        source = self.parent / 'kit'
        for name in ('skills', 'governance'):
            shutil.copytree(ROOT / name, source / name)
        shutil.copyfile(ROOT / 'VERSION', source / 'VERSION')
        with patch.object(install, 'ROOT', source):
            for file in ('governance/registry.json', 'skills/bootstrap-project-context/assets/guide.md'):
                path = source / file
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                with self.assertRaises(ValueError):
                    install.stage(self.repo, self.names)
                self.assertEqual(snapshot(self.repo), {})
                path.write_bytes(original)

    def test_park_upgrade_and_rollback_with_user_skill(self):
        install.stage(self.repo, self.names)
        (self.target / 'unrelated').mkdir()
        previous = snapshot(self.repo)
        backup = self.parent / 'backup'
        backup.mkdir()
        install.stage(self.repo, self.names, check=True)
        for name in self.names:
            (self.target / name).rename(backup / name)
        install.stage(self.repo, self.names)
        install.stage(self.repo, self.names, check=True)
        for name in self.names:
            (self.target / name).rename(self.parent / name)
            (backup / name).rename(self.target / name)
        self.assertEqual(snapshot(self.repo), previous)
        install.stage(self.repo, self.names, check=True)
