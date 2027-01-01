"""Integration tests use a throwaway home and no external services."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.prefix = self.home / 'my kit'
        self.env = {'HOME': str(self.home), 'PATH': os.environ['PATH'],
                    'LANG': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}

    def invoke(self, *args, ok=True, cwd=ROOT):
        proc = subprocess.run(args, cwd=cwd, env=self.env, capture_output=True,
                              text=True, timeout=40)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        else:
            self.assertNotEqual(proc.returncode, 0)
        return proc.stdout

    def install(self, *args, **kwargs):
        return self.invoke(sys.executable, '-I', '-B', 'install.py',
                           '--prefix', self.prefix, *args, **kwargs)

    def verify(self, *args, **kwargs):
        data = self.invoke(sys.executable, '-I', '-B', self.prefix / 'verify.py',
                           *args, **kwargs)
        self.assertNotIn(str(self.home), data)
        return json.loads(data)

    def test_trial_preserves_json_with_cdpath(self):
        (self.home / 'kit').symlink_to(ROOT, target_is_directory=True)
        self.env['CDPATH'] = '.'
        output = self.invoke('bash', 'kit/try.sh', cwd=self.home)
        self.assertTrue(json.loads(output)['ok'])
        self.assertNotIn(str(self.home), output)

    def test_trial_uses_callers_relative_tmpdir(self):
        scratch = self.home / 'trial space'
        scratch.mkdir()
        self.env['TMPDIR'] = scratch.name
        output = self.invoke('bash', ROOT / 'try.sh', cwd=self.home)
        self.assertTrue(json.loads(output)['ok'])
        self.assertEqual(list(scratch.iterdir()), [])
        self.assertEqual(list(self.home.iterdir()), [scratch])

    def media_path(self):
        self.install()
        tools = self.home / 'tools'
        tools.mkdir()
        for name in ('bash', 'dirname', 'python3'):
            (tools / name).symlink_to(shutil.which(name))
        self.env['PATH'] = str(tools)
        return tools

    def test_ffmpeg_reports_missing_commands(self):
        tools = self.media_path()
        self.assertNotIn('ffmpeg-on-path', self.verify()['checks'])
        checks = self.verify('--suite', 'ffmpeg', ok=False)['checks']
        self.assertFalse(checks['ffmpeg-on-path'])
        self.assertFalse(checks['ffprobe-on-path'])
        (tools / 'ffmpeg').symlink_to('/bin/false')
        checks = self.verify('--suite', 'ffmpeg', ok=False)['checks']
        self.assertTrue(checks['ffmpeg-on-path'])
        self.assertFalse(checks['ffprobe-on-path'])
        self.assertFalse(checks['generate'])

    def test_ffmpeg_requires_exact_frame_count(self):
        tools = self.media_path()
        (tools / 'ffmpeg').symlink_to('/bin/true')
        probe = tools / 'ffprobe'
        probe.write_text('#!/bin/sh\necho 125\n')
        probe.chmod(0o700)
        checks = self.verify('--suite', 'ffmpeg', ok=False)['checks']
        self.assertFalse(checks['probe'])
        probe.write_text('#!/bin/sh\necho 25\n')
        self.assertTrue(self.verify('--suite', 'ffmpeg')['ok'])

    def test_isolated_repeatable_core(self):
        self.install()
        self.assertEqual(set(self.home.iterdir()), {self.prefix})
        self.assertEqual(len(list(self.prefix.glob('skills/*/SKILL.md'))), 5)
        self.assertFalse((self.prefix / 'refs').exists())
        self.install()
        self.assertTrue(self.verify()['ok'])

    def test_preview_has_no_side_effects(self):
        plan = self.install('--dry-run', '--with', 'graph,media')
        self.assertIn('graph', plan)
        self.assertIn('media', plan)
        self.assertFalse(self.prefix.exists())

    def test_network_must_be_explicit(self):
        self.install('--with', 'graph', ok=False)
        self.assertFalse(self.prefix.exists())

    def test_unknown_profile(self):
        self.install('--with', 'bogus', '--allow-network', ok=False)
        self.assertFalse(self.prefix.exists())

    def test_unmanaged_directory(self):
        self.prefix.mkdir()
        (self.prefix / 'keep').touch()
        self.install(ok=False)
        self.assertEqual([x.name for x in self.prefix.iterdir()], ['keep'])

    def test_symlink_rejected(self):
        self.prefix.symlink_to(self.home, target_is_directory=True)
        self.install(ok=False)
        self.assertFalse((self.home / 'bin').exists())

    def test_new_path_cannot_escape_through_link(self):
        self.install()
        other = self.home / 'elsewhere'
        other.mkdir()
        shutil.rmtree(self.prefix / 'bin')
        (self.prefix / 'bin').symlink_to(other, target_is_directory=True)
        self.install(ok=False)
        self.assertFalse(list(other.iterdir()))

    def test_local_edit_preserved(self):
        self.install()
        path = self.prefix / 'verify.py'
        path.write_text('keep')
        self.install(ok=False)
        self.assertEqual(path.read_text(), 'keep')

    def test_missing_component_fails(self):
        self.install()
        (self.prefix / 'bin/wpk-graph').unlink()
        report = self.verify(ok=False)
        self.assertFalse(report['ok'])
        self.assertIn(False, report['checks'].values())

    def test_bad_skill_fails(self):
        self.install()
        (self.prefix / 'skills/wpk-plan/SKILL.md').write_text('invalid')
        self.assertFalse(self.verify(ok=False)['ok'])

    def test_uninstalled_optional_suite_fails(self):
        self.install()
        self.assertFalse(self.verify('--suite', 'graph', ok=False)['ok'])

    def test_plan_is_local_and_non_destructive(self):
        self.install()
        def plan(folder):
            output = self.invoke('bash', '-ec',
                'source "$1/env.sh"; source "$1/env.sh"; wpk-plan',
                'test', self.prefix, cwd=folder)
            return Path(output.strip())
        first = plan(self.home)
        note = first / 'progress.md'
        note.write_text('retain')
        self.assertEqual(plan(self.home), first)
        self.assertEqual(note.read_text(), 'retain')
        self.assertNotEqual(first, plan(self.prefix))
        self.assertEqual(first.stat().st_mode & 0o777, 0o700)

    def test_missing_optional_tool_explains_profile(self):
        self.install()
        for tool, profile in [('wpk-graph', 'graph'), ('wpk-pdf', 'docs'),
                              ('plugin-eval', 'audit')]:
            p = subprocess.run([self.prefix / 'bin' / tool, 'test'], env=self.env,
                               capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 2)
            self.assertIn(profile, p.stderr)

    def test_empty_environment_does_not_read_account(self):
        self.install()
        self.env['OPENAI_API_KEY'] = 'SYNTHETIC_TEST_VALUE'
        self.assertNotIn(self.env['OPENAI_API_KEY'], json.dumps(self.verify()))

    def test_sibling_prefix(self):
        child = self.home / 'source'
        child.mkdir()
        self.invoke(sys.executable, '-IB', ROOT / 'install.py', '--prefix', '../sibling', cwd=child)
        self.assertTrue((self.home / 'sibling/core.json').is_file())

    def test_core_does_not_run_external_packages(self):
        self.install()
        fake = self.prefix / 'js/tools/node_modules/.bin'
        fake.mkdir(parents=True)
        for name in ['playwright', 'node']:
            path = fake / name
            path.write_text('#!/bin/bash\ntouch "' + str(self.home / 'unexpected') + '"\n')
            path.chmod(0o700)
        self.verify()
        self.assertFalse((self.home / 'unexpected').exists())

    def test_plan_protects_linked_note(self):
        self.install()
        cmd = self.prefix / 'bin/wpk-plan'
        first = Path(self.invoke(cmd, cwd=self.home).strip())
        note = first / 'progress.md'
        note.unlink()
        note.symlink_to(self.home / 'missing')
        self.invoke(cmd, cwd=self.home, ok=False)
        self.assertFalse((self.home / 'missing').exists())
