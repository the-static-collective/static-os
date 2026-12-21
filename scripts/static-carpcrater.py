#!/usr/bin/env python3
"""Materialize one tested CarpCrater recipe through Static OS Living Ark."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'carpcrater'
sys.path[:0] = [str(ROOT/'living-ark'), str(LAB), str(LAB/'vendor')]
import ark_workshop as ark
from line_tool import validate
from loadout.bind import evaluate_binding, validate_execution_attempt

EFFECTS = ['LOCAL_COMPUTE', 'LOCAL_READ', 'CREATE_LOCAL_PROJECT',
           'LOCAL_GIT', 'CREATE_LOCAL_ARTIFACT', 'TEST_GENERATED_APP']


def generate(recipe):
    encoded = base64.b64encode(json.dumps(validate(recipe)).encode()).decode()
    return (LAB/'line_tool.py').read_text(encoding='utf-8').replace('__TOOL__', encoded)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def materialize(recipe, target, fence=None):
    """Only a fresh destination. Keep failed builds outside the tool shelf."""
    target = Path(target).absolute()
    if target.exists() or target.is_symlink():
        raise ValueError('Choose a new output directory')
    program = generate(recipe).encode('utf-8')
    parameters = {'source_sha256': digest(program), 'output': str(target)}
    gate = evaluate_binding({'capability': 'carpcrater.build', 'parameters': parameters,
                             'reachable_effects': EFFECTS}, EFFECTS if fence is None else fence)
    if validate_execution_attempt(gate, parameters)['disposition'] != 'BIND':
        raise ValueError('LOADOUT refused the requested build')
    # A dedicated Ark avoids scanning an existing archive and preserves receipt paths.
    target.mkdir()
    project = ark.new_project(target, 'carp-tool')
    (project/'__main__.py').write_bytes(program)
    (project/'README.md').write_text(
        '# CarpCrater tool\n\nRun python __main__.py --test or pipe UTF-8 text on stdin.\n',
        encoding='utf-8')
    ark.git(project, 'add', '__main__.py', 'README.md')
    ark.git(project, '-c', 'core.hooksPath='+str(project/'.no-hooks'),
            '-c', 'user.name=CarpCrater', '-c', 'user.email=carp@localhost',
            '-c', 'commit.gpgsign=false', 'commit', '-m', 'Install tested line recipe')
    commit = ark.git(project, 'rev-parse', 'HEAD')
    prepared = ark.prepare(target, project, commit)
    app = ark.build(target, prepared, 'python-zipapp')
    receipt = json.loads(app.with_suffix('.pyz.receipt.json').read_bytes())
    if (receipt['source_commit'] != commit or receipt['edited_since_prepare']
            or receipt['files']['__main__.py'] != digest(program)
            or receipt['artifact_sha256'] != digest(app.read_bytes())):
        raise ValueError('Ark source or artifact mismatch')
    # Only our fixed template may run. No imported source code or shell commands.
    from zipfile import ZipFile
    with ZipFile(app) as z:
        if sorted(z.namelist()) != ['README.md', '__main__.py'] or z.read('__main__.py') != program:
            raise ValueError('Unexpected app contents')
    for given, expected in recipe['tests']:
        actual = subprocess.run([sys.executable, '-I', '-S', str(app)],
                                input=given.encode(), capture_output=True, check=True, timeout=10)
        if actual.stdout != expected.encode():
            raise ValueError('Packaged tool failed replay')
    result = {'schema':'static-os.carpcrater-build/v2', 'gate':gate,
              'artifact':str(app.relative_to(target)), 'sha256':receipt['artifact_sha256'],
              'commit':commit, 'tests_passed':2, 'recipe':recipe}
    with (target/'verified.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recipe', type=Path)
    parser.add_argument('output', type=Path, help='A new folder inside an existing directory')
    args = parser.parse_args()
    try:
        with args.recipe.open('rb') as f:
            raw = f.read(100001)
        if len(raw) > 100000:
            raise ValueError('Recipe exceeds 100 KB')
        built = materialize(json.loads(raw), args.output)
        print('Passed both examples. App saved at', args.output/built['artifact'])
    except (ValueError, TypeError, OSError, RuntimeError, subprocess.SubprocessError) as err:
        parser.exit(2, 'Build stopped. '+str(err)+'\n')


if __name__ == '__main__':
    main()
