#!/usr/bin/env python3
"""CARPSTEM 001: finite native reprogramming, explicit local trial only."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "carpcrater/vendor"))
from loadout.bind import evaluate_binding, validate_execution_attempt

DONOR = "ec15f6079f336268bb24d28df5569aaab88bcf23"
BLOB = "d5d05a1a4892f8d943a2271d6cad209d3b244e49"
PARTS = ("header.cpart", "vocabulary.cpart", "emitter.cpart")
EFFECTS = ["LOCAL_READ", "LOCAL_COMPUTE", "CREATE_LOCAL_ARTIFACT", "COMPILE_SEED"]
CASES = {
    "add": ("int", "int", [(4, 7, "11"), (-2, 3, "1")]),
    "sub": ("int", "int", [(4, 7, "-3"), (7, 4, "3")]),
    "mul": ("int", "int", [(-2, 3, "-6"), (0, 7, "0")]),
    "eq": ("int", "bool", [(4, 7, "false"), (4, 4, "true")]),
    "lt": ("int", "bool", [(4, 7, "true"), (7, 4, "false")]),
    "and": ("bool", "bool", [(1, 1, "true"), (1, 0, "false")]),
    "or": ("bool", "bool", [(0, 1, "true"), (0, 0, "false")]),
    "min": ("int", "int", [(4, 7, "4"), (7, 4, "4")]),
    "max": ("int", "int", [(4, 7, "7"), (7, 4, "7")]),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def gate(params, allowed):
    receipt = evaluate_binding({"capability": "static-os.carpstem-001",
                                "parameters": params, "reachable_effects": EFFECTS}, allowed)
    require(validate_execution_attempt(receipt, params)["disposition"] == "BIND",
            "LOADOUT refused")
    return receipt


def run(args):
    return subprocess.check_output([str(a) for a in args], timeout=30)


def compile_c(cc, source, destination):
    run([cc, "-std=c99", "-O0", source, "-o", destination])


def emit(cc, constructor, purpose, target):
    inp, out, fixtures = CASES[purpose]
    source = run([constructor, purpose, inp, out])
    target.mkdir()
    (target / "tool.c").write_bytes(source)
    compile_c(cc, target / "tool.c", target / "tool")
    observed = []
    for a, b, expected in fixtures:
        result = run([target / "tool", a, b]).decode().strip()
        require(result == expected, "independent observation mismatch")
        observed.append([a, b, result])
    (target / "purpose.json").write_text(json.dumps({"purpose": purpose}))
    return {"purpose": purpose, "source_sha256": digest(source),
            "tool_bytes": (target / "tool").stat().st_size, "observations": observed}


def split(source, target):
    start = source.index(b"static const struct operation ops[]=")
    end = source.index(b"int main(")
    require(0 < start < end, "unexpected donor structure")
    target.mkdir()
    for name, data in zip(PARTS, (source[:start], source[start:end], source[end:])):
        (target / name).write_bytes(data)


def recover(cc, somatic, work):
    # The recovery function receives only the specialized carrier, not the donor.
    parts = somatic / "germline"
    require(parts.is_dir() and set(p.name for p in parts.iterdir()) == set(PARTS),
            "incomplete germline")
    source = b"".join((parts / name).read_bytes() for name in PARTS)
    require(blob(source) == BLOB, "germline does not reconstruct pinned donor")
    work.mkdir()
    (work / "construct.c").write_bytes(source)
    compile_c(cc, work / "construct.c", work / "construct")
    return work / "construct"


def trial(donor, receipt, cc="cc", allowed=EFFECTS):
    donor, receipt = Path(donor).resolve(strict=True), Path(receipt).absolute()
    require(not receipt.exists(), "receipt must be new")
    source = donor.read_bytes()
    require(blob(source) == BLOB, "wrong donor bytes")
    cc = shutil.which(cc)
    require(cc is not None, "host C compiler required")
    binding = gate({"donor_blob": BLOB, "receipt": str(receipt),
                    "purposes": ["add", "lt", "and"]}, allowed)
    with tempfile.TemporaryDirectory(prefix="carpstem-") as tmp:
        root = Path(tmp)
        initial = root / "initial.c"
        initial.write_bytes(source)
        ctor = root / "initial"
        compile_c(cc, initial, ctor)
        first = root / "specialized"
        g1 = emit(cc, ctor, "add", first)
        split(source, first / "germline")
        germline_bytes = sum((first / "germline" / n).stat().st_size for n in PARTS)
        part_hashes = {n: digest((first / "germline" / n).read_bytes()) for n in PARTS}
        # Dormant-constructor control; remove both control and original before recovery.
        dormant_bytes = ctor.stat().st_size
        control = emit(cc, ctor, "lt", root / "control")
        shutil.rmtree(root / "control")
        initial.unlink()
        ctor.unlink()
        del source
        parent_before = digest((first / "tool").read_bytes())
        amputated = root / "amputated"
        shutil.copytree(first, amputated)
        (amputated / "germline" / PARTS[1]).unlink()
        try:
            recover(cc, amputated, root / "refused")
        except ValueError as exc:
            require(str(exc) == "incomplete germline", "wrong refusal")
        else:
            raise AssertionError("missing component accepted")
        require(not (root / "refused").exists(), "refusal emitted output")
        corrupt = root / "corrupt"
        shutil.copytree(first, corrupt)
        with (corrupt / "germline" / PARTS[1]).open("ab") as stream:
            stream.write(b" ")
        try:
            recover(cc, corrupt, root / "rejected")
        except ValueError as exc:
            require(str(exc) == "germline does not reconstruct pinned donor", "wrong refusal")
        else:
            raise AssertionError("changed component accepted")
        require(not (root / "rejected").exists(), "corrupt germline emitted output")
        shutil.rmtree(amputated)
        shutil.rmtree(corrupt)
        recovered = recover(cc, first, root / "recovery1")
        # Probe all nine independently specified operation fixtures.
        tested = [emit(cc, recovered, op, root / ("probe-" + op)) for op in CASES]
        for op in CASES:
            shutil.rmtree(root / ("probe-" + op))
        second = root / "child"
        g2 = emit(cc, recovered, "lt", second)
        require(g2["source_sha256"] == control["source_sha256"], "control mismatch")
        shutil.copytree(first / "germline", second / "germline")
        require(digest((first / "tool").read_bytes()) == parent_before, "parent changed")
        shutil.rmtree(root / "recovery1")
        shutil.rmtree(first)
        # New specialized carrier is the sole input to the second recovery.
        recovered = recover(cc, second, root / "recovery2")
        third = root / "grandchild"
        g3 = emit(cc, recovered, "and", third)
        shutil.copytree(second / "germline", third / "germline")
        result = {"schema": "static-os.carpstem/1", "result": "supports",
                  "donor_commit": DONOR, "donor_blob": BLOB,
                  "germline_parts": part_hashes, "germline_source_bytes": germline_bytes,
                  "dormant_constructor_bytes": dormant_bytes, "gate": binding,
                  "generations": [g1, g2, g3], "recovered_capability_checks": tested,
                  "controls": {"dormant": "matched", "amputation": "refused",
                               "corruption": "refused", "parent": "unchanged"},
                  "authority": "none",
                  "limits": "Host-side native fixture; complete constructor source retained in fragments. Host compiler and original external donor remain available to host; no OS isolation, boot, arbitrary synthesis, autonomous propagation or general OS pluripotency."}
        with receipt.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("donor", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    print(json.dumps(trial(args.donor, args.receipt, args.cc), indent=2))
