import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "scripts" / "static-forge.py"


class ForgeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Forge fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.commit("first")
        self.git("tag", "origin-test")

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", "-C", str(cwd or self.repo), *args],
                                       text=True, stderr=subprocess.PIPE).strip()

    def commit(self, text):
        (self.repo / "story.txt").write_text(text)
        self.git("add", "story.txt")
        self.git("commit", "-m", text)

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(CLI), *map(str, args)],
                           text=True, capture_output=True)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return json.loads(p.stdout) if ok else p.stderr

    def capture(self, name):
        d = self.root / name
        data = self.cli("capture", self.repo, d, "--identity", "fixture/world")
        return d, data

    def test_offline_union_conflict_and_missing(self):
        self.git("branch", "old-experiment")
        a, first = self.capture("a")
        self.commit("second")
        self.git("branch", "-D", "old-experiment")
        b, second = self.capture("b")
        self.repo.rename(self.root / "source-unavailable")
        dest = self.root / "recovery.git"
        report = self.cli("reconstruct", dest, a, b)
        self.assertEqual(report["status"], "HOLD")
        self.assertEqual(report["authority"], "none")
        refs = report["repositories"]["fixture/world"]["refs"]
        self.assertTrue(refs["refs/heads/main"]["conflict"])
        self.assertIn(second["sha256"], refs["refs/heads/old-experiment"]["absent_from"])
        for data in (first, second):
            ref = "refs/witnesses/" + data["sha256"] + "/heads/main"
            self.assertEqual(self.git("rev-parse", ref, cwd=dest), data["refs"]["refs/heads/main"])
        self.assertEqual(self.git("for-each-ref", "refs/heads", cwd=dest), "")
        self.assertEqual(self.git("show", first["refs"]["refs/heads/main"] + ":story.txt",
                                  cwd=dest), "first")
        self.cli("reconstruct", dest, a, ok=False)

    def test_corrupt_and_forged_manifest(self):
        a, _ = self.capture("a")
        manifest = a / "world-seed.json"
        original = manifest.read_text()
        value = json.loads(original)
        value["refs"]["refs/heads/main"] = "0" * 40
        manifest.write_text(json.dumps(value))
        self.assertIn("ref inventory mismatch", self.cli("verify", a, ok=False))
        manifest.write_text(original)
        bundle = a / "history.bundle"
        data = bytearray(bundle.read_bytes())
        data[-1] ^= 1
        bundle.write_bytes(data)
        self.assertIn("SHA-256 mismatch", self.cli("verify", a, ok=False))

    def test_shallow_source_refusal(self):
        shallow = self.root / "shallow"
        self.git("clone", "--depth=1", self.repo.as_uri(), str(shallow))
        self.assertIn("shallow source", self.cli("capture", shallow, self.root / "seed",
                                               "--identity", "fixture/world", ok=False))


if __name__ == "__main__":
    unittest.main()
