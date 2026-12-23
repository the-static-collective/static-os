#!/usr/bin/env python3
"""ARKSEED-002: prove that restored Static OS source can build a new program.

Run from a trusted Static OS Git checkout:
    python3 scripts/arkseed-germinate.py

Only a temporary staging copy is deleted. The Ark and recovered source
remain inside a disposable temporary directory during the experiment.
Requires local Python 3.10+ and Git; no network, Neon, or GitHub Actions.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "living-ark"))
from ark_local import LocalFiles
from ark_providers import Source
from ark_workshop import unpack


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, timeout=120)


def hashes(root):
    return {
        item.relative_to(root).as_posix(): hashlib.sha256(item.read_bytes()).hexdigest()
        for item in root.rglob("*") if item.is_file()
    }


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def germinate():
    revision = run("git", "-C", str(ROOT), "rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    require(len(revision) in (40, 64) and all(c in "0123456789abcdef" for c in revision),
            "unverified source commit")
    with tempfile.TemporaryDirectory(prefix="arkseed-002-") as temporary:
        base = Path(temporary)
        stage, archive, restored = (base / name for name in ("stage", "archive", "restored"))
        stage.mkdir()
        source_tar = base / "source.tar"

        # Git exports precisely the pinned revision, not a possibly dirty working tree.
        with source_tar.open("wb") as stream:
            subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", revision],
                           stdout=stream, check=True, timeout=120)
        unpack(source_tar, stage)
        expected = hashes(stage)
        require(expected, "empty source revision")

        provider = LocalFiles([stage])
        source = provider.discover()[0]
        captured = provider.capture(source, archive)
        require(captured.status == "OK", "capture failed")
        snapshot_id = captured.details["snapshot_id"]
        require(provider.verify(source, archive, snapshot_id)["status"] == "OK",
                "preservation verification failed")

        # Simulate the loss of the staged copy without touching the user's checkout.
        shutil.rmtree(stage)
        source_tar.unlink()
        recovered_source = Source("local", source.identifier)
        restored_receipt = provider.restore(recovered_source, archive, restored, snapshot_id)
        require(restored_receipt["status"] == "OK", "restore failed")
        require(hashes(restored) == expected, "restored bytes differ from pinned source")

        # Reenter from the *recovered* Workshop, not the original checkout.
        child_root = base / "child-workshop"
        child_root.mkdir()
        script = """
import json,sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import ark_workshop as workshop
root = Path(sys.argv[2])
project = workshop.new_project(root, "arkseed-child")
prepared = workshop.prepare(root, project)
artifact = workshop.build(root, prepared, "python-zipapp")
receipt = json.loads(artifact.with_suffix(".pyz.receipt.json").read_text())
print(json.dumps({"artifact": str(artifact), "receipt": receipt}))
"""
        built = json.loads(run(sys.executable, "-I", "-S", "-c", script,
                              str(restored / "living-ark"), str(child_root), cwd=base))
        output = run(sys.executable, "-I", "-S", built["artifact"], cwd=base).decode()
        require("arkseed-child is alive" in output, "reconstructed child did not execute")
        require(built["receipt"]["execution"] == "not run",
                "workshop receipt must not overclaim execution")

        return {
            "schema": "static-os.arkseed.germination/v1",
            "source_commit": revision,
            "snapshot_id": snapshot_id,
            "restored_files": len(expected),
            "child_artifact_sha256": built["receipt"]["artifact_sha256"],
            "child_output": output.strip(),
            "result": "RECONSTRUCTED_CAPABILITY_EXECUTED",
            "limits": "host Python and Git retained; no kernel boot or independent host-toolchain proof",
        }


if __name__ == "__main__":
    print(json.dumps(germinate(), indent=2))
