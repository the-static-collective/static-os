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
from line_tool import transform, validate
from loadout.bind import evaluate_binding, validate_execution_attempt

EFFECTS = ['LOCAL_COMPUTE', 'LOCAL_READ', 'CREATE_LOCAL_PROJECT',
           'LOCAL_GIT', 'CREATE_LOCAL_ARTIFACT', 'TEST_GENERATED_APP']


def generate(recipe):
    encoded = base64.b64encode(json.dumps(validate(recipe)).encode()).decode()
    return (LAB/'line_tool.py').read_text(encoding='utf-8').replace('__TOOL__', encoded)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    with path.open('rb') as f:
        raw = f.read(100001)
    if len(raw) > 100000:
        raise ValueError('Use a JSON file up to 100 KB')
    return json.loads(raw)


def replay_cases(checks):
    if (type(checks) is not dict or set(checks) != {'schema', 'cases'}
            or checks['schema'] != 'carpcrater.checks/v1'):
        raise ValueError('Expected one CarpCrater regression check file')
    cases = checks['cases']
    if type(cases) is not list or not 1 <= len(cases) <= 8:
        raise ValueError('Use one to eight regression checks')
    labels = set()
    for case in cases:
        if (type(case) is not dict or set(case) != {'label', 'input', 'expected'}
                or any(type(value) is not str for value in case.values())
                or not case['label'].strip() or len(case['label'].encode()) > 128
                or len(case['input'].encode()) > 2048 or len(case['expected'].encode()) > 2048):
            raise ValueError('Use named regression checks with text up to 2 KiB per box')
        if case['label'] in labels:
            raise ValueError('Use distinct regression check names')
        labels.add(case['label'])
    return cases


def materialize(recipe, target, fence=None, *, checks=None):
    """Only a fresh destination. Keep failed builds outside the tool shelf."""
    target = Path(target).absolute()
    if target.exists() or target.is_symlink():
        raise ValueError('Choose a new output directory')
    program = generate(recipe).encode('utf-8')
    cases = replay_cases(checks) if checks is not None else []
    for i, case in enumerate(cases, 1):
        if transform(case['input'], recipe['steps']) != case['expected']:
            raise ValueError(f'Regression check {i} failed: {case["label"]!r}. No project created')
    parameters = {'source_sha256': digest(program), 'output': str(target)}
    if cases:
        parameters['checks_sha256'] = digest(json.dumps(checks, sort_keys=True).encode())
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
    pairs = recipe['tests'] + [[c['input'], c['expected']] for c in cases]
    for given, expected in pairs:
        actual = subprocess.run([sys.executable, '-I', '-S', str(app)],
                                input=given.encode(), capture_output=True, check=True, timeout=10)
        if actual.stdout != expected.encode():
            raise ValueError('Packaged tool failed replay')
    result = {'schema':'static-os.carpcrater-build/v2', 'gate':gate,
              'artifact':str(app.relative_to(target)), 'sha256':receipt['artifact_sha256'],
              'commit':commit, 'tests_passed':2, 'recipe':recipe}
    if cases:
        result['regression_checks_passed'] = [c['label'] for c in cases]
    with (target/'verified.json').open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recipe', type=Path)
    parser.add_argument('output', type=Path, help='A new folder inside an existing directory')
    parser.add_argument('--checks', type=Path, help='Replay independent regression checks before and after packaging')
    args = parser.parse_args()
    try:
        built = materialize(read_json(args.recipe), args.output,
                            checks=read_json(args.checks) if args.checks is not None else None)
        extra = built.get('regression_checks_passed', [])
        print('Passed both examples' + (f' and {len(extra)} regression checks' if extra else '')
              + '. App saved at', args.output/built['artifact'])
    except (ValueError, TypeError, OSError, RuntimeError, subprocess.SubprocessError) as err:
        parser.exit(2, 'Build stopped. '+str(err)+'\n')


if __name__ == '__main__':
    main()
