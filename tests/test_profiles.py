"""Inspect optional installation requests without installing third-party packages."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import install


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for key, value in [('dst', Path(tmp.name)), ('run', None)]:
            p = patch.object(install, key, create=True) if value is None else patch.object(install, key, value, create=True)
            p.start()
            self.addCleanup(p.stop)

    def test_docs_has_two_distinct_environments(self):
        install.provision('docs')
        paths = {str(c.args[0]) for c in install.run.call_args_list}
        for name in ['doc', 'mark']:
            self.assertIn(str(install.dst / 'py' / name / 'bin/python'), paths)

    def test_npm_reuses_lock(self):
        install.provision('paper')
        self.assertEqual(install.run.call_args.args[1], 'install')
        (install.dst / 'js/paper/package-lock.json').touch()
        install.provision('paper')
        self.assertEqual(install.run.call_args.args[1], 'ci')

    def test_every_profile_has_a_verification_route(self):
        from verify import SUITES
        self.assertEqual(set(install.PROFILES), set(SUITES) - {'core', 'ffmpeg'})

    def test_wrong_agnix_digest_stops_before_extraction(self):
        def fake_download(*args):
            Path(args[-1]).write_bytes(b'invalid')
        install.run.side_effect = fake_download
        with patch.object(install.platform, 'machine', return_value='x86_64'):
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                install.agnix()
        self.assertFalse((install.dst / 'bin/agnix').exists())

    def test_reject_linked_addon_directory(self):
        with tempfile.TemporaryDirectory() as external:
            (install.dst / 'js').symlink_to(external, target_is_directory=True)
            with self.assertRaises(ValueError):
                install.provision('paper')
            self.assertEqual(list(Path(external).iterdir()), [])

    def test_reject_linked_python_target(self):
        with tempfile.TemporaryDirectory() as external:
            (install.dst / 'py').symlink_to(external, target_is_directory=True)
            with self.assertRaises(ValueError):
                install.provision('graph')
            install.run.assert_not_called()
