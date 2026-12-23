"""CARPSEED-RECON-003: dependency closure and inert source packaging tests."""
import copy
import hashlib
import json
import unittest

import ark_carpseed_foundry as foundry
import ark_carpseed_recon as recon


def _sha_json(x, ascii_only=False):
    return hashlib.sha256(json.dumps(
        x, sort_keys=True, separators=(",", ":"), ensure_ascii=ascii_only,
    ).encode("utf-8")).hexdigest()


def sample_receipt(selected=("fivefold.graph-replay",)):
    r = {
        "schema": "loadout.compile/v0", "compile_id": "test-003",
        "world_cut_ref": "world/toy", "context_pack_ref": "context/toy",
        "owner_evidence_digest": "sha256:fixture",
        "capability_bindings": [
            {"capability": cap, "status": "available" if cap in selected else "unavailable"}
            for cap in ("fivefold.graph-replay", "fivefold.scalar-replay",
                        "fivefold.loadout-context")
        ],
        "effective_effects": [
            {"effect": "execute", "status": "refused"},
        ],
    }
    r["compile_digest"] = "sha256:" + _sha_json(r)
    return r


def sample_packet():
    p = {
        "schema": "motif.portable-method.v0",
        "origin_claim": "UNVERIFIED_FIXTURE",
        "root": "macro-0123456789abcdef",
        "operators": [
            {"id": "verb-repair", "kind": "primitive"},
            {"id": "verb-teach", "kind": "primitive"},
            {"id": "macro-fedcba9876543210", "kind": "composite",
             "calls": [
                 {"operator": "verb-repair", "roles": ["?0"]},
                 {"operator": "verb-teach", "roles": ["?0"]},
             ]},
            {"id": "macro-0123456789abcdef", "kind": "composite",
             "calls": [
                 {"operator": "macro-fedcba9876543210", "roles": ["?0"]},
                 {"operator": "verb-repair", "roles": ["?0"]},
             ]},
        ],
    }
    p["checksum_sha256"] = _sha_json(p, ascii_only=True)
    return json.dumps(p, sort_keys=True)


def rehash_packet(packet):
    packet["checksum_sha256"] = _sha_json({
        k: v for k, v in packet.items() if k != "checksum_sha256"
    }, ascii_only=True)
    return json.dumps(packet, sort_keys=True)


class FoundryTests(unittest.TestCase):
    def test_graph_only_includes_actual_nested_semantic_closure(self):
        result = foundry.propose_foundry_recipe(sample_receipt(), sample_packet())
        self.assertEqual(result["disposition"], "PROPOSED_NOT_BOUND")
        self.assertEqual(
            result["semantic_closure"],
            ["verb-repair", "verb-teach", "macro-fedcba9876543210",
             "macro-0123456789abcdef"],
        )
        self.assertEqual([s["id"] for s in result["recipe"]["sources"]], ["MOTIF"])
        self.assertEqual(result["recipe"]["artifact"], "source-zip")
        self.assertFalse(result["public_operator_admission"])
        self.assertEqual(result["reconstruction"], "NOT_RUN")
        self.assertEqual(result["execution"], "NONE")
        self.assertEqual(len(result["recipe"]["inert_materials"]), 1)
        material = result["recipe"]["inert_materials"][0]
        self.assertEqual(material["target"], "evidence/motif-method.json")
        self.assertEqual(material["sha256"],
                         hashlib.sha256(sample_packet().encode()).hexdigest())
        recon.validate_recipe(result["recipe"])

    def test_requested_scalar_and_context_add_only_their_sources(self):
        caps = ("fivefold.graph-replay", "fivefold.scalar-replay",
                "fivefold.loadout-context")
        result = foundry.propose_foundry_recipe(sample_receipt(caps), sample_packet(),
            requested_capabilities=caps)
        self.assertEqual([x["id"] for x in result["recipe"]["sources"]],
                         ["MOTIF", "Dogram", "LOADOUT"])
        self.assertEqual(result["capabilities_selected"], list(caps))
        recon.validate_recipe(result["recipe"])

    def test_missing_binding_is_not_authority(self):
        with self.assertRaisesRegex(ValueError, "LOADOUT_REQUIRED_CAPABILITY_UNAVAILABLE"):
            foundry.propose_foundry_recipe(sample_receipt(()), sample_packet())
        with self.assertRaisesRegex(ValueError, "LOADOUT_REQUIRED_CAPABILITY_UNAVAILABLE"):
            foundry.propose_foundry_recipe(sample_receipt(),
                sample_packet(), requested_capabilities=(
                    "fivefold.graph-replay", "fivefold.scalar-replay"))

    def test_never_infers_unknown_capability(self):
        with self.assertRaisesRegex(ValueError, "UNKNOWN_CAPABILITY"):
            foundry.propose_foundry_recipe(sample_receipt(), sample_packet(),
                requested_capabilities=("fivefold.graph-replay", "magical-execution"))

    def test_no_effects_may_be_allowed(self):
        receipt = sample_receipt()
        receipt["effective_effects"][0]["status"] = "allowed"
        receipt["compile_digest"] = "sha256:" + _sha_json({
            k: v for k, v in receipt.items() if k != "compile_digest"
        })
        with self.assertRaisesRegex(ValueError, "LOADOUT_EFFECT_NOT_FENCED"):
            foundry.propose_foundry_recipe(receipt, sample_packet())

    def test_detects_tampered_receipt_and_packet(self):
        receipt = sample_receipt()
        receipt["world_cut_ref"] = "world/changed"
        with self.assertRaisesRegex(ValueError, "LOADOUT_DIGEST_MISMATCH"):
            foundry.propose_foundry_recipe(receipt, sample_packet())
        packet = json.loads(sample_packet())
        packet["origin_claim"] = "TAMPERED"
        with self.assertRaisesRegex(ValueError, "MOTIF_PACKET_DIGEST_MISMATCH"):
            foundry.propose_foundry_recipe(sample_receipt(), json.dumps(packet))

    def test_unresolved_dependency_refused(self):
        packet = json.loads(sample_packet())
        packet["operators"][2]["calls"][0]["operator"] = "verb-not-in-packet"
        with self.assertRaisesRegex(ValueError, "MOTIF_UNKNOWN_DEPENDENCY"):
            foundry.propose_foundry_recipe(sample_receipt(), rehash_packet(packet))

    def test_dependency_cycle_refused(self):
        packet = json.loads(sample_packet())
        packet["operators"][2]["calls"][0]["operator"] = packet["root"]
        with self.assertRaisesRegex(ValueError, "MOTIF_DEPENDENCY_CYCLE"):
            foundry.propose_foundry_recipe(sample_receipt(), rehash_packet(packet))

    def test_unreachable_extra_operator_refused(self):
        packet = json.loads(sample_packet())
        packet["operators"].append({"id": "verb-extra", "kind": "primitive"})
        with self.assertRaisesRegex(ValueError, "MOTIF_UNRELATED_OPERATOR"):
            foundry.propose_foundry_recipe(sample_receipt(), rehash_packet(packet))

    def test_missing_role_or_wrong_kind_refused(self):
        packet = json.loads(sample_packet())
        packet["operators"][2]["calls"] = ["verb-repair"]
        with self.assertRaisesRegex(ValueError, "MOTIF_BAD_COMPOSITE_CALLS"):
            foundry.propose_foundry_recipe(sample_receipt(), rehash_packet(packet))

    def test_material_guard_detects_hash_and_executable_extension(self):
        recipe = foundry.propose_foundry_recipe(
            sample_receipt(), sample_packet())["recipe"]
        changed = copy.deepcopy(recipe)
        changed["inert_materials"][0]["content"] += " "
        with self.assertRaisesRegex(ValueError, "INERT_MATERIAL_HASH_MISMATCH"):
            recon.validate_recipe(changed)
        changed = copy.deepcopy(recipe)
        changed["inert_materials"][0]["target"] = "__main__.py"
        with self.assertRaisesRegex(ValueError, "INERT_MATERIAL_PATH_INVALID"):
            recon.validate_recipe(changed)

    def test_deterministic(self):
        a = foundry.propose_foundry_recipe(sample_receipt(), sample_packet())
        b = foundry.propose_foundry_recipe(sample_receipt(), sample_packet())
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
