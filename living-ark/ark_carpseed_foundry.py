"""CARPSEED-RECON-003: resolve a bounded method's semantic and material closure.

Turns a caller-supplied MOTIF-007 packet and LOADOUT compile receipt into an
*inert* Living Ark reconstruction recipe. This is a packaging proposal only.
Method source authenticity, real-world authority, execution, and admission
remain with their respective owners; no automatic construction occurs here.
"""
from __future__ import annotations

import hashlib
import json
import re

from ark_carpseed_handoff import (
    _CATALOG, _digest, _verify_motif, CAPABILITIES,
    RECIPE_SCHEMA,
)
from ark_carpseed_recon import validate_recipe

SCHEMA = "living-ark.carpseed-foundry/v0"
MAX_OPERATORS = 24
MAX_EDGES = 96
_PREFERRED = ("fivefold.graph-replay", "fivefold.scalar-replay",
              "fivefold.loadout-context")
_OPERATOR = re.compile(r"^(?:verb-|macro-)[A-Za-z0-9_.:-]{1,96}$")


def _loadout_selection(receipt: dict, wanted: tuple[str, ...]) -> str:
    """Validate a receipt's narrow construction-only binding evidence.

    Hashes are not signatures. No effectful capability can be admitted here.
    """
    if not isinstance(receipt, dict) or receipt.get("schema") != "loadout.compile/v0":
        raise ValueError("LOADOUT_SCHEMA_UNRECOGNIZED")
    payload = {k: v for k, v in receipt.items() if k != "compile_digest"}
    expected = "sha256:" + _digest(payload)
    if receipt.get("compile_digest") != expected:
        raise ValueError("LOADOUT_DIGEST_MISMATCH")
    for key in ("compile_id", "world_cut_ref", "context_pack_ref",
                "owner_evidence_digest"):
        if not isinstance(receipt.get(key), str) or not receipt[key]:
            raise ValueError("LOADOUT_MISSING_PROVENANCE:" + key)
    bindings = receipt.get("capability_bindings")
    if not isinstance(bindings, list) or len(bindings) > 32:
        raise ValueError("LOADOUT_BINDINGS_INVALID")
    bound = {}
    for row in bindings:
        if (not isinstance(row, dict) or set(row) != {"capability", "status"}
                or not isinstance(row["capability"], str)
                or row["capability"] in bound
                or row["status"] not in ("available", "unavailable")):
            raise ValueError("LOADOUT_BINDINGS_INVALID")
        bound[row["capability"]] = row["status"]
    if any(bound.get(cap) != "available" for cap in wanted):
        raise ValueError("LOADOUT_REQUIRED_CAPABILITY_UNAVAILABLE")
    effects = receipt.get("effective_effects")
    if not isinstance(effects, list) or len(effects) > 32 or any(
        not isinstance(row, dict) or row.get("status") != "refused"
        for row in effects
    ):
        raise ValueError("LOADOUT_EFFECT_NOT_FENCED")
    return expected


def _method_closure(raw: str) -> tuple[str, list[str], dict]:
    """Traverse actual MOTIF operator dependency edges; reject fog and cycles.

    This deliberately duplicates *neither* MOTIF's semantic validator nor
    LOADOUT's effect-admission logic. MOTIF-007 must still verify the packet
    before any local synthetic simulation.
    """
    checksum, root = _verify_motif(raw)
    packet = json.loads(raw)
    nodes = packet["operators"]
    if len(nodes) > MAX_OPERATORS:
        raise ValueError("MOTIF_TOO_MANY_OPERATORS")
    ops = {}
    for op in nodes:
        if not isinstance(op, dict):
            raise ValueError("MOTIF_INVALID_OPERATOR")
        oid, kind = op.get("id"), op.get("kind")
        if (not isinstance(oid, str) or not _OPERATOR.fullmatch(oid)
                or kind not in ("primitive", "composite")
                or oid.startswith("verb-") != (kind == "primitive")
                or oid in ops):
            raise ValueError("MOTIF_INVALID_OPERATOR")
        ops[oid] = op
    if root not in ops or ops[root]["kind"] != "composite":
        raise ValueError("MOTIF_COMPOSITE_MISSING")
    active, finished, order = set(), set(), []
    count_edges = 0

    def walk(name):
        nonlocal count_edges
        if name in active:
            raise ValueError("MOTIF_DEPENDENCY_CYCLE")
        if name in finished:
            return
        op = ops.get(name)
        if op is None:
            raise ValueError("MOTIF_UNKNOWN_DEPENDENCY:" + name)
        active.add(name)
        if op["kind"] == "composite":
            calls = op.get("calls")
            if not isinstance(calls, list) or not 2 <= len(calls) <= 12:
                raise ValueError("MOTIF_BAD_COMPOSITE_CALLS")
            for call in calls:
                if (not isinstance(call, dict) or set(call) != {"operator", "roles"}
                        or not isinstance(call["operator"], str)
                        or not isinstance(call["roles"], list)
                        or len(call["roles"]) > 8
                        or any(not isinstance(x, str) or not re.fullmatch(r"\?[0-7]", x)
                               for x in call["roles"])):
                    raise ValueError("MOTIF_BAD_COMPOSITE_CALLS")
                count_edges += 1
                if count_edges > MAX_EDGES:
                    raise ValueError("MOTIF_TOO_MANY_EDGES")
                walk(call["operator"])
        active.remove(name)
        finished.add(name)
        order.append(name)

    walk(root)
    if finished != set(ops):
        raise ValueError("MOTIF_UNRELATED_OPERATOR")
    return checksum, order, ops


def propose_foundry_recipe(
    loadout_receipt: dict,
    motif_packet_raw: str,
    *,
    requested_capabilities: tuple[str, ...] = ("fivefold.graph-replay",),
    project_name: str = "carpseed-fivefold-003",
) -> dict:
    """Select source *material* only from an exact-SHA allowlist.

    Semantic closure comes from the MOTIF packet, material closure from
    inspected dependency files, and constitutional context from LOADOUT.
    An omitted capability stays asleep even if its code is available.
    """
    if (not isinstance(requested_capabilities, tuple)
            or not requested_capabilities
            or len(requested_capabilities) > len(CAPABILITIES)
            or len(set(requested_capabilities)) != len(requested_capabilities)
            or any(cap not in _PREFERRED for cap in requested_capabilities)
            or "fivefold.graph-replay" not in requested_capabilities):
        raise ValueError("UNKNOWN_CAPABILITY_OR_MISSING_GRAPH_ROOT")
    # Output order is canonical and cannot follow an untrusted caller's input.
    wanted = tuple(cap for cap in _PREFERRED if cap in requested_capabilities)
    # Parse and inspect caller-declared composition. Only finite, complete
    # dependency closures are eligible to become a *proposal*.
    method_digest, semantic_order, operators = _method_closure(motif_packet_raw)
    world_digest = _loadout_selection(loadout_receipt, wanted)

    # A closed synthetic method containing both primitives and composites
    # needs the MOTIF graph interpreter, compiler and portable receiver. Only
    # explicitly selected *other* capabilities add Dogram or LOADOUT material.
    sources = []
    for cap in wanted:
        owner, commit, files = _CATALOG[cap]
        sources.append({
            "id": owner,
            "commit": commit,
            "files": [{"source": src, "target": target} for src, target in files],
        })

    packet_bytes = motif_packet_raw.encode("utf-8")
    evidence = {
        "target": "evidence/motif-method.json",
        "sha256": hashlib.sha256(packet_bytes).hexdigest(),
        "content": motif_packet_raw,
    }
    recipe = {
        "schema": RECIPE_SCHEMA,
        "name": project_name,
        "artifact": "source-zip",
        "sources": sources,
        "inert_materials": [evidence],
    }
    validate_recipe(recipe)
    return {
        "schema": SCHEMA,
        "disposition": "PROPOSED_NOT_BOUND",
        "recipe": recipe,
        "recipe_digest": "sha256:" + _digest(recipe),
        "semantic_closure": semantic_order,
        "semantic_operator_count": len(semantic_order),
        "semantic_primitive_count": sum(
            operators[oid]["kind"] == "primitive" for oid in semantic_order
        ),
        "material_closure": [
            f"{src['id']}@{src['commit']}:{item['source']}"
            for src in sources for item in src["files"]
        ],
        "capabilities_selected": list(wanted),
        "loadout_compile_digest": world_digest,
        "motif_packet_checksum": method_digest,
        "motif_operator_root": json.loads(motif_packet_raw)["root"],
        "reconstruction": "NOT_RUN",
        "execution": "NONE",
        "local_admission": "NONE",
        "effect_authority": "NONE",
        "method_semantics_verified": False,
        "origin_authenticated": False,
        "public_operator_admission": False,
        "unresolved": [
            "MOTIF_007_SEMANTIC_VERIFICATION_NOT_EXECUTED",
            "REPLAY_VS_OTHER_INTERPRETER_NOT_EXECUTED",
            "SOURCE_MIRROR_AVAILABILITY_NOT_CHECKED",
        ],
    }


__all__ = ["propose_foundry_recipe"]
