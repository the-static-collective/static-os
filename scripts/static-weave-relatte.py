#!/usr/bin/env python3
"""Local integration trial through an unchanged, already prepared reLATTE checkout."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from weave import crossing

PIN = "d2f18b0a26d177c76ebfe45edcf93aa60c10fd49"
T0, T1, T2, T3, T4 = [f"2026-12-22T00:00:0{n}.000Z" for n in range(5)]


def node_call(checkout, script, request):
    node = shutil.which("node")
    if not node:
        raise ValueError("PREPARE_LOCAL_NODE_24_AND_RELATTE_DEPENDENCIES")
    result = subprocess.run([node, "--experimental-strip-types", script], cwd=checkout,
                            input=json.dumps(request), encoding="utf-8",
                            capture_output=True, timeout=20)
    if result.returncode:
        raise ValueError(f"RELATTE_STEP_FAILED: {result.stderr.strip()[:600]}")
    return json.loads(result.stdout)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def trial(checkout):
    require(os.name == "posix", "CUSTODY_TRIAL_REQUIRES_POSIX_FILENAMES")
    # Deliberately run from an operator-selected, prepared, unchanged repository;
    # nothing is fetched or installed by this command.
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    require(head == PIN, "PINNED_RELATTE_CHECKOUT_REQUIRED")
    diff = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all",
                                    "--", "src", "scripts", "package.json"], cwd=checkout, text=True)
    require(not diff, "RELATTE_SOURCE_MUST_BE_UNCHANGED")
    source = (ROOT / "fixtures/weave-001/three-knocks.weave").read_text(encoding="utf-8")
    intended = crossing.project(source)
    raw = crossing.encode(intended)
    digest = sha256(raw).hexdigest()
    with TemporaryDirectory() as folder:
        base = Path(folder).resolve()
        receiver_root = base / "receiver"
        request = {
            "schema": "relatte.opaque-roundtrip-request/v0",
            "spec": {
                "schema": "relatte.opaque-organ-spec/v0",
                "family_ref": "organ:weave/plain-text-companion-v0",
                "donor_contract_ref": "donor:static-os/weave-001",
                "artifact_kind": "weave-read-only-translation-companion",
                "source_world": "world:static-os-weave-trial",
                "source_particular": "particular:three-knocks-authored-fixture",
                "source_history_head": "sha256:" + digest,
                "payload_refs": [{"address": "sha256:" + digest, "role": "translation-companion",
                                  "media_type": "application/json"}],
                "donor_claims": {"authored_roles_only": True, "execution_permitted": False},
                "requested_effect": {"kind": "candidate-ingress", "authority": "receiver-local"},
                "return_address": "return:static-os-weave-001",
                "created_at": T0,
            },
            "receiver_root": str(receiver_root),
            "receiver": {"world_id": "world:weave-local-recipient",
                         "receiver_particular": "particular:weave-local-recipient",
                         "contract_ref": "contract:weave-local/v0"},
            "bundle_path": str(base / "crossing.json"),
            "result_path": str(base / "crossing-receipt.json"),
            "disposition": "HOLD",
            "transport_created_at": T1, "received_at": T2, "disposed_at": T3,
            "route_note": "Explicitly local Weave test; no external delivery",
        }
        sent = node_call(checkout, "scripts/opaque-roundtrip.ts", request)
        envelope = sent["crossing"]
        ident = envelope["crossing_id"]
        carrier = base / "carrier.json"
        carrier.write_text(json.dumps({"schema": "webz.material-carrier/v0", "crossing": envelope,
                                       "payload_base64": b64encode(raw).decode("ascii")}), encoding="utf-8")
        received = node_call(checkout, "scripts/material-delivery.ts", {
            "schema": "relatte.material-delivery/v0",
            "carrier_path": str(carrier), "receiver_root": str(receiver_root),
            "expected_crossing_id": ident, "created_at": T4,
        })
        require(received["payload_sha256"] == digest and received["received_byte_length"] == len(raw)
                and received["receiver_disposition"] == "R3_HOLD"
                and received["custody_receipt"]["kind"] == "PAYLOAD_BYTES_VERIFIED"
                and received["custody_receipt"]["semantic_effect"] == "none" and received["retained"],
                "UNEXPECTED_RELATTE_CUSTODY_RECEIPT")
        # Static OS performs a new reconstruction from receiver-retained bytes alone.
        kept = receiver_root / "payloads" / (ident + ".bin")
        replay = subprocess.run([sys.executable, str(ROOT / "scripts/static-weave.py"), "restore", str(kept)],
                                capture_output=True, check=True, timeout=5)
        restored = crossing.project(replay.stdout.decode("utf-8"))
        require(restored == intended and kept.read_bytes() == raw, "WEAVE_COLD_REPLAY_MISMATCH")
        return {"schema": "static-os.weave-relatte-trial/v0", "relatte_commit": head,
                "projection_preserved": True, "authored_roles_restored": restored["companion"]["roles"],
                "payload_sha256": digest, "received_byte_length": len(raw),
                "disposition": "R3_HOLD", "custody": "PAYLOAD_BYTES_VERIFIED",
                "semantic_effect": "none", "scope": "LOCAL_FILE_CARRIER_SEPARATE_PROCESSES_ONLY"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(trial(args.checkout.resolve()), indent=2))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")


if __name__ == "__main__":
    main()
