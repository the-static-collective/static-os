"""CARPSEED-RECON-002: inert LOADOUT + MOTIF -> Living Ark recipe handoff.

The source bytes are selected from a fixed, exact-SHA catalog. This does not
execute either owner, authenticate receipts, or admit a reconstructed method.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

SCHEMA = "living-ark.carpseed-handoff/v0"
RECIPE_SCHEMA = "living-ark.carpseed-reconstruction.recipe/v0"
LOADOUT_SHA = "c0af9aed6d2f55ca7a2790ec1d180ecc69ee5fc7"
MOTIF_SHA = "3b36d51e9a38df5864130880fd6599ec4c758d9f"
DOGRAM_SHA = "c27869478876116f3ff4c2be37507245f9763775"
CAPABILITIES = (
    "fivefold.scalar-replay", "fivefold.graph-replay", "fivefold.loadout-context",
)

_CATALOG = {
    "fivefold.scalar-replay": (
        "Dogram", DOGRAM_SHA,
        (
            ("dogram/__init__.py", "dogram/__init__.py"),
            ("dogram/canonical.py", "dogram/canonical.py"),
            ("dogram/phaselift.py", "dogram/phaselift.py"),
            ("dogram/transverse.py", "dogram/transverse.py"),
            ("dogram/fivefold.py", "dogram/fivefold.py"),
            ("tests/fixtures/fivefold-001.json", "specimens/fivefold-001.json"),
        ),
    ),
    "fivefold.graph-replay": (
        "MOTIF", MOTIF_SHA,
        (
            ("experiments/002/motif002.py", "motif/motif002.py"),
            ("experiments/006/composition.py", "motif/composition.py"),
            ("experiments/007/inheritance.py", "motif/inheritance.py"),
            ("experiments/fivefold_002/fivefold_receiver.py", "motif/fivefold_receiver.py"),
        ),
    ),
    "fivefold.loadout-context": (
        "LOADOUT", LOADOUT_SHA,
        (
            ("skills/loadout/SKILL.md", "context/loadout/SKILL.md"),
            (".live/current-organ.json", "context/loadout/current-organ.json"),
        ),
    ),
}


def _digest(data: Any, *, ascii_only: bool = False) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=ascii_only, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _verify_loadout(receipt: dict) -> str:
    """Check format and digest, *not* authenticated source or owner permission."""
    if not isinstance(receipt, dict) or receipt.get("schema") != "loadout.compile/v0":
        raise ValueError("LOADOUT_SCHEMA_UNRECOGNIZED")
    checksum = receipt.get("compile_digest")
    payload = {k: v for k, v in receipt.items() if k != "compile_digest"}
    if checksum != "sha256:" + _digest(payload):
        raise ValueError("LOADOUT_DIGEST_MISMATCH")
    for ref in ("compile_id", "world_cut_ref", "context_pack_ref", "owner_evidence_digest"):
        if not isinstance(receipt.get(ref), str) or not receipt[ref]:
            raise ValueError("LOADOUT_MISSING_PROVENANCE:" + ref)
    binding_rows = receipt.get("capability_bindings")
    if not isinstance(binding_rows, list) or len(binding_rows) > 32:
        raise ValueError("LOADOUT_BINDINGS_INVALID")
    bindings: dict[str, str] = {}
    for row in binding_rows:
        if (not isinstance(row, dict) or set(row) != {"capability", "status"}
                or not isinstance(row["capability"], str)
                or row["capability"] in bindings
                or row["status"] not in ("available", "unavailable")):
            raise ValueError("LOADOUT_BINDINGS_INVALID")
        bindings[row["capability"]] = row["status"]
    if any(bindings.get(cap) != "available" for cap in CAPABILITIES):
        raise ValueError("LOADOUT_REQUIRED_CAPABILITY_UNAVAILABLE")
    effects = receipt.get("effective_effects")
    if not isinstance(effects, list) or any(
        not isinstance(row, dict) or row.get("status") != "refused" for row in effects
    ):
        raise ValueError("LOADOUT_EFFECT_NOT_FENCED")
    return checksum


def _verify_motif(raw: str) -> tuple[str, str]:
    """MOTIF v0 envelope checksum only; semantic checks stay with MOTIF-007."""
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > 160000:
        raise ValueError("MOTIF_PACKET_INVALID")
    try:
        packet = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError("MOTIF_PACKET_INVALID") from exc
    if not isinstance(packet, dict) or set(packet) != {
        "schema", "origin_claim", "root", "operators", "checksum_sha256"
    } or packet.get("schema") != "motif.portable-method.v0":
        raise ValueError("MOTIF_PACKET_SCHEMA_INVALID")
    checksum = packet["checksum_sha256"]
    root = packet["root"]
    if (not isinstance(checksum, str) or not re.fullmatch("[a-f0-9]{64}", checksum)
            or not isinstance(root, str) or not re.fullmatch("macro-[a-f0-9]{16}", root)):
        raise ValueError("MOTIF_COMPOSITE_ID_INVALID")
    if checksum != _digest({k: v for k, v in packet.items() if k != "checksum_sha256"},
                           ascii_only=True):
        raise ValueError("MOTIF_PACKET_DIGEST_MISMATCH")
    operators = packet["operators"]
    if not isinstance(operators, list) or not 1 <= len(operators) <= 24 or not any(
        isinstance(op, dict) and op.get("kind") == "composite"
        and op.get("id") == root for op in operators
    ):
        raise ValueError("MOTIF_COMPOSITE_MISSING")
    return checksum, root


def propose_recipe(loadout_receipt: dict, motif_packet_raw: str,
                   project_name: str = "carpseed-fivefold-002") -> dict:
    """Return an *inert* recipe and provenance; never build or execute.

    A forged, but rehashed, LOADOUT or MOTIF receipt may still pass this
    syntactic check. It is not a proof of an authorized owner decision.
    """
    if not isinstance(project_name, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]{0,60}", project_name
    ) or project_name.upper() in ("CON", "PRN", "AUX", "NUL"):
        raise ValueError("INVALID_PROJECT_NAME")
    loadout_digest = _verify_loadout(loadout_receipt)
    motif_digest, root = _verify_motif(motif_packet_raw)
    sources = []
    for capability in CAPABILITIES:
        owner, sha, mappings = _CATALOG[capability]
        sources.append({
            "id": owner, "commit": sha,
            "files": [{"source": src, "target": target} for src, target in mappings],
        })
    recipe = {
        "schema": RECIPE_SCHEMA, "name": project_name,
        "artifact": "source-zip", "sources": sources,
    }
    return {
        "schema": SCHEMA,
        "disposition": "PROPOSED_NOT_BOUND",
        "recipe": recipe,
        "recipe_digest": "sha256:" + _digest(recipe),
        "loadout_compile_digest": loadout_digest,
        "motif_packet_checksum": motif_digest,
        "motif_operator_root": root,
        "source_pins": {"Dogram": DOGRAM_SHA, "MOTIF": MOTIF_SHA,
                        "LOADOUT": LOADOUT_SHA},
        "reconstruction": "NOT_RUN",
        "method_semantics_verified": False,
        "origin_authenticated": False,
        "local_admission": "NONE",
        "execution": "NONE",
        "effect_authority": "NONE",
        "public_operator_admission": False,
    }
