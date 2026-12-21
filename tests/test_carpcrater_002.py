"""Offline end-to-end tests. Run from the Static OS root with Python 3.10+."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('carp_build', ROOT/'scripts/static-carpcrater.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
from line_tool import transform


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Carp's lab ")
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.output = self.path/'new ark'
        self.recipe = json.loads((build.LAB/'example.json').read_bytes())

    def test_refuse_invalid_before_creation(self):
        for steps in [['exec'], ['trim']*13, [], ['stem']]:
            bad = dict(self.recipe, steps=steps)
            with self.assertRaises(ValueError):
                build.materialize(bad, self.output)
            self.assertFalse(self.output.exists())
        with self.assertRaisesRegex(ValueError,'LOADOUT'):
            build.materialize(self.recipe, self.output, fence=['LOCAL_COMPUTE'])
        self.assertFalse(self.output.exists())

    def test_refuse_mismatch_or_duplicate(self):
        for duplicate in [False,True]:
            bad = copy.deepcopy(self.recipe)
            if duplicate:
                bad['tests'][1] = bad['tests'][0]
            else:
                bad['tests'][1][1] = 'fabricated'
            with self.assertRaises(ValueError):
                build.materialize(bad, self.output)
            self.assertFalse(self.output.exists())

    def test_no_replace(self):
        self.output.mkdir()
        with self.assertRaises(ValueError):
            build.materialize(self.recipe, self.output)
        self.assertEqual(list(self.output.iterdir()), [])

    def test_example_project(self):
        result = build.materialize(self.recipe, self.output)
        self.assertEqual(result, json.loads((self.output/'verified.json').read_bytes()))
        self.assertEqual(result['tests_passed'],2)
        self.assertEqual(result['gate']['disposition'],'BIND')
        self.assertEqual(result['commit'],build.ark.inventory(self.output)['sources'][0]['commit'])
        self.assertEqual(self.run_app(self.output/result['artifact']), b"Moon Tune")

    def test_regression_checks_refuse_a_route_that_passes_both_examples(self):
        fixtures = build.LAB/'fixtures'
        recipe = build.read_json(fixtures/'order-recipe.json')
        checks = build.read_json(fixtures/'order-checks.json')
        tempting = dict(recipe, steps=['reverse'])
        build.validate(tempting)  # Two descending pairs cannot distinguish sort from reverse.
        with self.assertRaisesRegex(ValueError, 'Three paths out of order'):
            build.materialize(tempting, self.output, checks=checks)
        self.assertFalse(self.output.exists())
        with self.assertRaisesRegex(ValueError, 'distinct'):
            build.materialize(recipe, self.output, checks=dict(checks, cases=checks['cases']*2))
        self.assertFalse(self.output.exists())
        result = build.materialize(recipe, self.output, checks=checks)
        self.assertEqual(result['tests_passed'], 2)
        self.assertEqual(result['regression_checks_passed'], ['Three paths out of order'])
        self.assertEqual(result, json.loads((self.output/'verified.json').read_bytes()))

    @staticmethod
    def run_app(app):
        return sp.check_output([sys.executable, '-I', '-S', str(app)],
                               input=b'art.jpg\r\nAlbum/Moon Tune.flac', timeout=10)

    @unittest.skipUnless(shutil.which('node'),'Node required for two-generation replay')
    def test_web_to_standalone_and_ark(self):
        sp.run(['node',str(build.LAB/'test_forge.cjs'),str(self.path)],check=True)
        vector = '  B   a  \nC:\\A\\first.ogg\n.hey\n音.ogg\n音.ogg\n\n /dir/.env\n😄\nZ.txt'
        for op, expected in json.loads((self.path/'vectors.json').read_bytes()):
            self.assertEqual(transform(vector,[op]),expected,op)
        exported = self.path/'generated.py'
        self.assertEqual(self.run_app(exported), b'moon_tune')
        sp.run([sys.executable,str(ROOT/'scripts/static-carpcrater.py'),
                str(self.path/'recipe.json'),str(self.output)],check=True)
        result = json.loads((self.output/'verified.json').read_bytes())
        self.assertEqual(result['tests_passed'],2)
        self.assertEqual(self.run_app(self.output/result['artifact']),b'moon_tune')


if __name__ == '__main__':
    unittest.main()
