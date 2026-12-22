import json
from pathlib import Path
import subprocess
import sys
import unittest

from weave import broadside, crossing

ROOT = Path(__file__).resolve().parents[1]


class WeaveCrossingTests(unittest.TestCase):
    def setUp(self):
        self.source = (ROOT / "fixtures/weave-001/three-knocks.weave").read_text(encoding="utf-8")

    def test_exact_roles_and_views_survive_structured_roundtrip(self):
        packet = crossing.project(self.source)
        result = crossing.restore(packet)
        self.assertEqual(broadside.expand(broadside.read(result)), broadside.expand(broadside.read(self.source)))
        self.assertEqual(crossing.project(result), packet)
        self.assertEqual(packet["companion"]["roles"], ["voice", "place", "invitation"])

    def test_plain_target_alone_cannot_distinguish_two_roles(self):
        a = crossing.project(self.source)
        b = crossing.project(self.source.replace("invitation", "instruction"))
        self.assertEqual(a["projection"], b["projection"])
        self.assertNotEqual(a["companion"], b["companion"])

    def test_companion_missing_or_changed_projection_holds(self):
        a = crossing.project(self.source)
        with self.assertRaises(ValueError):
            crossing.restore({"projection": a["projection"]})
        a["projection"] += "A line from another poem.\n"
        with self.assertRaisesRegex(ValueError, "PROJECTION_MISMATCH"):
            crossing.restore(a)

    def test_uncertainty_is_explicit_and_action_is_not_authorized(self):
        with self.assertRaisesRegex(ValueError, "NO_AUTHORITY"):
            a = crossing.project(self.source)
            a["companion"]["execution_permitted"] = True
            crossing.restore(a)

    def test_cli_uses_canonical_packet_and_never_needs_network(self):
        cli = [sys.executable, str(ROOT / "scripts/static-weave.py")]
        pack = subprocess.run([*cli, "pack", str(ROOT / "fixtures/weave-001/three-knocks.weave")],
                              capture_output=True, check=True, timeout=5)
        returned = subprocess.run([*cli, "restore", "-"], input=pack.stdout,
                                  capture_output=True, check=True, timeout=5)
        restored = returned.stdout.decode()
        self.assertEqual(crossing.project(restored), json.loads(pack.stdout))

    def test_partial_round_and_unknown_fields_are_rejected(self):
        incomplete = self.source.replace("invitation: Stay until the kettle sings.\n", "")
        with self.assertRaises(ValueError):
            crossing.project(incomplete)
        packet = crossing.project(self.source)
        packet["extra"] = "not allowed"
        with self.assertRaises(ValueError):
            crossing.restore(packet)
