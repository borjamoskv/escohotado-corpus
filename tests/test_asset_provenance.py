import subprocess
import tempfile
import unittest
from pathlib import Path

from verify_assets import REPO, tracked_assets, verify


class AssetTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "--quiet")
        (self.root / "texts").mkdir()
        self.path = self.root / "texts" / "sample.txt"
        self.path.write_bytes(b"sample")
        self.commit()
        self.doc = {
            "repository": REPO, "schema_version": 1,
            "reference_commit": self.git("rev-parse", "HEAD").decode().strip(),
            "assets": [{
                "path": "texts/sample.txt", "kind": "source_text", "bytes": 6,
                "git_blob_sha1": self.git("rev-parse", "HEAD:texts/sample.txt").decode().strip(),
            }],
        }

    def git(self, *args):
        return subprocess.check_output(
            ["git", "-c", "user.email=test@example.invalid", "-c", "user.name=Test",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
            cwd=self.root,
        )

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")

    def test_exact_snapshot(self):
        self.assertEqual(verify(self.doc, tracked_assets(self.root)), 1)

    def test_equal_length_change(self):
        self.path.write_bytes(b"edited")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Changed"):
            verify(self.doc, tracked_assets(self.root))

    def test_missing_and_new_asset(self):
        self.path.unlink()
        (self.root / "new.jsonl").write_text("{}\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Added: new.jsonl\nMissing: texts/sample.txt"):
            verify(self.doc, tracked_assets(self.root))

    def test_duplicate_inventory_entry(self):
        self.doc["assets"] *= 2
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify(self.doc, tracked_assets(self.root))

    def test_symlink_is_rejected(self):
        self.path.unlink()
        self.path.symlink_to("../README.md")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Unexpected asset type"):
            tracked_assets(self.root)
