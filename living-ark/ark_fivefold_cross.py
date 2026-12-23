"""Living Ark FIVEFOLD-002: assemble an offline, source-pinned replay cartridge.

Use existing Living Ark inventory -> prepare -> local project -> build.
No network, implicit code execution, human scoring, authority admission, or
changes to either donor repository. The built .pyz runs only by explicit choice.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import ark_workshop as workshop

DOGRAM_SHA = "c27869478876116f3ff4c2be37507245f9763775"
MOTIF_SHA = "3b36d51e9a38df5864130880fd6599ec4c758d9f"
SCHEMA = "living-ark.fivefold-cross/v0"
SOURCES = {
    "Dogram": (
        ("dogram/__init__.py", "dogram/__init__.py"),
        ("dogram/canonical.py", "dogram/canonical.py"),
        ("dogram/phaselift.py", "dogram/phaselift.py"),
        ("dogram/transverse.py", "dogram/transverse.py"),
        ("dogram/fivefold.py", "dogram/fivefold.py"),
        ("tests/fixtures/fivefold-001.json", "fivefold-specimen.json"),
    ),
    "MOTIF": (
        ("experiments/002/motif002.py", "motif002.py"),
        ("experiments/006/composition.py", "composition.py"),
        ("experiments/007/inheritance.py", "inheritance.py"),
        ("experiments/fivefold_002/fivefold_receiver.py", "fivefold_receiver.py"),
    ),
}

_RUNNER = r'''"""Offline FIVEFOLD synthetic replay; no network or outward actions."""
import hashlib
import json
import sys
from zipfile import ZipFile

def inspect_cartridge():
    with ZipFile(sys.argv[0]) as archive:
        names = set(archive.namelist())
        pins = json.loads(archive.read("fivefold-pins.json"))
        expected = set(pins["files"]) | {"fivefold-pins.json"}
        if names != expected:
            raise ValueError("CARTRIDGE_MEMBERS_CHANGED")
        for name, recorded in pins["files"].items():
            digest = hashlib.sha256(archive.read(name)).hexdigest()
            if digest != recorded:
                raise ValueError("CARTRIDGE_FILE_CHANGED:" + name)
        return pins, json.loads(archive.read("fivefold-specimen.json"))

def probe(specimen):
    # Distinct implementations: scalar transitions versus typed graph rewrites.
    # They share an authored semantic specification and a wire digest convention.
    from dogram.fivefold import evaluate_fivefold
    from fivefold_receiver import simulate
    dogram = evaluate_fivefold(specimen)
    if dogram.get("disposition") != "SUPPORTS_FINITE_SPECIMEN":
        return {"disposition": "HOLD_DOGRAM", "reason": dogram.get("reason")}
    comparisons = []
    for role in ("repeat", "transfer"):
        seed = specimen[role]["seed"]
        motif = simulate(seed, admit_plan_only=True)
        scalar = dogram[role]
        match = (motif.get("disposition") == "SIMULATED_PLAN_ONLY"
                 and scalar.get("completed") is True
                 and motif.get("trace") == scalar.get("trace")
                 and motif.get("artifact_digest") == scalar.get("artifact_digest"))
        comparisons.append({"role": role, "matched": match,
                            "scalar_digest": scalar.get("artifact_digest"),
                            "graph_digest": motif.get("artifact_digest")})
    seed = specimen["repeat"]["seed"]
    no_review = simulate(seed)
    no_permission = simulate(seed, admit_plan_only=True, permission=False)
    guard_ok = (no_review.get("disposition") == "HOLD_LOCAL_REVIEW"
                and no_permission.get("disposition") == "HOLD_PRECONDITION")
    changed = dict(specimen, steps=specimen["steps"][:-1])
    omission_ok = evaluate_fivefold(changed).get("disposition") == "REFUSE"
    supported = all(row["matched"] for row in comparisons) and guard_ok and omission_ok
    return {
        "disposition": "MATCHED_SYNTHETIC_REPLAY" if supported else "HOLD_MISMATCH",
        "comparisons": comparisons,
        "guard_controls_passed": guard_ok,
        "omission_refused": omission_ok,
        "real_world_transfer_verified": False,
        "independent_semantic_discovery": False,
        "public_operator_admission": False,
        "human_worth_assessment": None,
    }

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("--manifest", "--probe"):
        print("usage: python FIVEFOLD.pyz --manifest|--probe", file=sys.stderr)
        return 2
    try:
        pins, specimen = inspect_cartridge()
        if sys.argv[1] == "--manifest":
            result = {"disposition": "LOCAL_MANIFEST", "pins": pins,
                      "authority": "NONE"}
            code = 0
        else:
            result = probe(specimen)
            code = 0 if result["disposition"] == "MATCHED_SYNTHETIC_REPLAY" else 1
    except (ValueError, KeyError, OSError, ImportError, RuntimeError,
            AssertionError, TypeError) as exc:
        result = {"disposition": "HOLD", "reason": type(exc).__name__,
                  "details": str(exc)[:200]}
        code = 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
'''

_README = """# FIVEFOLD-002 — Offline Living Ark cross

Self-contained Python 3.12+ source zipapp, built from exact pinned copies of
Dogram and MOTIF already available in Living Ark Git mirrors.

Run explicitly:
    python3 FIVEFOLD-ARTIFACT.pyz --manifest
    python3 FIVEFOLD-ARTIFACT.pyz --probe

The source zipapp includes both interpreters, their typed-graph and scalar
dependencies, a frozen synthetic input and content-hash inventory. It requires
no GitHub connection, pip install, external model, or API key at runtime.

The manifest's hashes detect some accidental changes, NOT malicious
repackaging or an authenticated source identity. The build receipt records
the local synthesis Git commit and final artifact digest.

No automatic testing or execution occurs during construction.
The synthetic match verifies only the declared test cases, not universal
equivalence, social utility, or a new irreducible mathematical operation.
No real-world actions, permission grants, or human-value scoring are present.
"""


def _read_pinned(prepared: Path, source: str, recorded: dict[str, str]) -> bytes:
    if source not in recorded:
        raise ValueError("PINNED_SOURCE_MISSING:" + source)
    target = prepared.joinpath(*source.split("/"))
    if not target.is_file() or target.is_symlink():
        raise ValueError("PINNED_SOURCE_NOT_REGULAR:" + source)
    data = target.read_bytes()
    if hashlib.sha256(data).hexdigest() != recorded[source]:
        raise ValueError("PINNED_SOURCE_HASH_DRIFT:" + source)
    return data


def _prepare_expected(root: Path, mirror: Path, exact_sha: str) -> tuple[Path, dict]:
    prepared = workshop.prepare(root, mirror, exact_sha)
    row = json.loads((prepared / ".ark-source.json").read_text(encoding="utf-8"))
    if row.get("commit") != exact_sha or not isinstance(row.get("files"), dict):
        raise ValueError("PREPARED_COMMIT_MISMATCH")
    if workshop.files(prepared) != row["files"]:
        raise ValueError("PREPARED_SOURCE_DRIFT")
    return prepared, row


def build_fivefold_cross(
    root: Path, dogram_mirror: Path, motif_mirror: Path,
    project_name: str = "fivefold-002-cross",
) -> dict:
    """Construct via actual Workshop, never fetch sources or execute the .pyz.

    Caller supplies accessible, already-gathered Living Ark Git mirrors
    containing the *exact* frozen commits. Project names are one-use.
    """
    root = Path(root).resolve()
    dogram_mirror = Path(dogram_mirror).resolve()
    motif_mirror = Path(motif_mirror).resolve()
    if dogram_mirror == motif_mirror:
        raise ValueError("INDEPENDENT_SOURCE_MIRRORS_REQUIRED")
    workshop.safe_name(project_name)

    # All remote/Git source resolution is performed by Workshop over local
    # registered mirrors. No source code is executed while preparing.
    dogram_prepared, dogram_row = _prepare_expected(root, dogram_mirror, DOGRAM_SHA)
    motif_prepared, motif_row = _prepare_expected(root, motif_mirror, MOTIF_SHA)

    staged: dict[str, bytes] = {}
    for prepared, row, source_name in (
        (dogram_prepared, dogram_row, "Dogram"),
        (motif_prepared, motif_row, "MOTIF"),
    ):
        for src, destination in SOURCES[source_name]:
            if destination in staged:
                raise ValueError("DUPLICATE_DESTINATION:" + destination)
            staged[destination] = _read_pinned(prepared, src, row["files"])
    parsed = json.loads(staged["fivefold-specimen.json"].decode("utf-8"))
    if parsed.get("schema") != "dogram.fivefold.specimen/v0":
        raise ValueError("UNEXPECTED_FIVEFOLD_SPECIMEN")

    staged["__main__.py"] = _RUNNER.encode("utf-8")
    staged["README.md"] = _README.encode("utf-8")
    manifest = {
        "schema": SCHEMA,
        "sources": {
            "Dogram": {"repository": "the-static-collective/Dogram", "sha": DOGRAM_SHA},
            "MOTIF": {"repository": "the-static-collective/MOTIF", "sha": MOTIF_SHA},
        },
        "files": {name: hashlib.sha256(data).hexdigest()
                  for name, data in sorted(staged.items())},
        "syntax_check": "living-ark-python-zipapp-build",
        "execution": "not run by builder",
        "authority": "NONE",
    }
    staged["fivefold-pins.json"] = (
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    ).encode("utf-8")

    # new_project constructs an independent local Git history; source mirrors
    # are not modified. Its initial starter commit is followed by this exact
    # finite file selection.
    project = workshop.new_project(root, project_name)
    for name, data in sorted(staged.items()):
        destination = project.joinpath(*name.split("/"))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    workshop.git(project, "add", "--all")
    workshop.git(
        project, "-c", "core.hooksPath=.no-hooks",
        "-c", "user.name=Living Ark FIVEFOLD",
        "-c", "user.email=fivefold@localhost",
        "-c", "commit.gpgsign=false", "commit",
        "-m", "Reconstruct pinned FIVEFOLD-002 replay source",
    )
    constructed = workshop.git(project, "rev-parse", "--verify", "HEAD")
    prepared = workshop.prepare(root, project, constructed)
    artifact = workshop.build(root, prepared, "python-zipapp")
    receipt_path = artifact.with_suffix(artifact.suffix + ".receipt.json")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if (receipt["source_commit"] != constructed
            or receipt["edited_since_prepare"]
            or receipt["execution"] != "not run"):
        raise AssertionError("WORKSHOP_BUILD_RECEIPT_MISMATCH")
    return {
        "schema": SCHEMA,
        "disposition": "BUILT_NOT_EXECUTED",
        "artifact": str(artifact),
        "receipt": str(receipt_path),
        "source_project": str(project),
        "local_synthesis_commit": constructed,
        "artifact_sha256": receipt["artifact_sha256"],
        "sources": manifest["sources"],
        "execution": "NOT_RUN",
        "operator_admission": "NONE",
    }


__all__ = [
    "DOGRAM_SHA", "MOTIF_SHA", "SCHEMA", "SOURCES",
    "build_fivefold_cross",
]
