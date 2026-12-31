import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile

from dawsync import __version__
from scripts.release import ROOT, assemble, check_tag, project_version


class ReleaseTests(unittest.TestCase):
    def test_project_version_is_the_release_source_of_truth(self):
        self.assertEqual(project_version(), __version__)
        self.assertEqual(check_tag("v" + __version__), "v" + __version__)

    def test_mismatched_or_non_semantic_versions_stop_release(self):
        with self.assertRaisesRegex(RuntimeError, "does not match"):
            check_tag("v9.9.9")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "dawsync").mkdir()
            (root / "dawsync/__init__.py").write_text('__version__ = "preview"\n')
            with self.assertRaisesRegex(RuntimeError, "three-part"):
                project_version(root)

    def test_assemble_requires_complete_set_and_checksums_helper(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            prefix = "DAWSync-" + __version__ + "-"
            for suffix in ("macOS-Apple-Silicon.zip", "macOS-Intel.zip", "Windows-x64-Setup.exe",
                           "Linux-x86_64.tar.gz"):
                (path / (prefix + suffix)).write_bytes(b"test")
            with self.assertRaisesRegex(RuntimeError, "missing"):
                assemble(path)
            (path / (prefix + "Linux-x86_64.deb")).write_bytes(b"deb")
            assemble(path)
            with zipfile.ZipFile(path / (prefix + "REAPER-helper.zip")) as helper:
                self.assertIn("DAWSync-REAPER-helper/DAWSync.lua", helper.namelist())
            sums = (path / "SHA256SUMS.txt").read_text().splitlines()
            self.assertEqual(len(sums), 6)
            downloads = (ROOT / "site/app.js").read_text(encoding="utf-8")
            for line in sums:
                digest, name = line.split("  ")
                self.assertIn(name.removeprefix(prefix), downloads)
                self.assertEqual(hashlib.sha256((path / name).read_bytes()).hexdigest(), digest)
