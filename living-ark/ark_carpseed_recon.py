"""CARPSEED-RECON-001: explicit, local, source-pinned Living Ark recipe.

No network fetch, dependency installation, program execution, source mutation,
or public method admission. This is distinct from CARPFORGE's Android
'carpseed' generator recipe.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import ark_workshop as shop

SCHEMA = 'living-ark.carpseed-reconstruction.recipe/v0'
MANIFEST = 'carpseed-reconstruction-manifest.json'
MAX_FILES = 80
MAX_BYTES = 32 * 1024 * 1024
_RESERVED = {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}


def _path(value: str) -> str:
    if not isinstance(value, str) or not value or len(value) > 240:
        raise ValueError('INVALID_FILE_PATH')
    parts = value.split('/')
    if any(not part or part in {'.', '..', '.git'} or part.lower() == '.git'
           or part.endswith((' ', '.')) or part.upper().split('.')[0] in _RESERVED
           or any(ord(c) < 32 or c in '<>:"\\|?*' for c in part)
           for part in parts):
        raise ValueError('UNSAFE_FILE_PATH:' + value)
    return value


def validate_recipe(recipe: dict) -> dict:
    if not isinstance(recipe, dict) or not {'schema', 'name', 'artifact', 'sources'} <= set(recipe) or set(recipe) - {'schema', 'name', 'artifact', 'sources', 'inert_materials'} or recipe['schema'] != SCHEMA:
        raise ValueError('INVALID_RECIPE_SCHEMA')
    shop.safe_name(recipe['name'])
    if recipe['artifact'] not in ('source-zip', 'python-zipapp'):
        raise ValueError('UNSUPPORTED_ARTIFACT_RECIPE')
    sources = recipe['sources']
    if not isinstance(sources, list) or not (1 <= len(sources) <= 16):
        raise ValueError('INVALID_SOURCE_SET')
    names, destinations, count, exact_targets = set(), set(), 0, set()
    for source in sources:
        if not isinstance(source, dict) or set(source) != {'id', 'commit', 'files'}:
            raise ValueError('INVALID_SOURCE')
        ident, sha, files = source['id'], source['commit'], source['files']
        if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,60}', ident) or ident in names:
            raise ValueError('DUPLICATE_OR_INVALID_SOURCE_ID')
        names.add(ident)
        if not isinstance(sha, str) or not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', sha):
            raise ValueError('INVALID_COMMIT_PIN')
        if not isinstance(files, list) or not files:
            raise ValueError('EMPTY_SOURCE_FILES')
        for row in files:
            if not isinstance(row, dict) or set(row) != {'source', 'target'}:
                raise ValueError('INVALID_FILE_MAPPING')
            _path(row['source'])
            target = _path(row['target'])
            if target.casefold() in destinations or target.casefold() == MANIFEST.casefold():
                raise ValueError('DUPLICATE_OR_RESERVED_TARGET')
            destinations.add(target.casefold())
            exact_targets.add(target)
            count += 1
            if count > MAX_FILES:
                raise ValueError('TOO_MANY_FILES')
    materials = recipe.get('inert_materials', [])
    if not isinstance(materials, list) or len(materials) > 8:
        raise ValueError('INVALID_INERT_MATERIALS')
    material_total = 0
    for material in materials:
        if not isinstance(material, dict) or set(material) != {'target', 'sha256', 'content'}:
            raise ValueError('INVALID_INERT_MATERIAL')
        target = _path(material['target'])
        if (not target.startswith('evidence/') or not target.endswith('.json')
                or target.casefold() in destinations):
            raise ValueError('INERT_MATERIAL_PATH_INVALID')
        data = material['content']
        digest = material['sha256']
        if not isinstance(data, str) or not isinstance(digest, str):
            raise ValueError('INVALID_INERT_MATERIAL')
        material_total += len(data.encode('utf-8'))
        if material_total > 160000:
            raise ValueError('INERT_MATERIAL_TOO_LARGE')
        if hashlib.sha256(data.encode('utf-8')).hexdigest() != digest:
            raise ValueError('INERT_MATERIAL_HASH_MISMATCH')
        try:
            json.loads(data)
        except ValueError as exc:
            raise ValueError('INERT_MATERIAL_NOT_JSON') from exc
        destinations.add(target.casefold())
    if recipe['artifact'] == 'python-zipapp' and '__main__.py' not in exact_targets:
        raise ValueError('MISSING_EXPLICIT_ENTRYPOINT')
    return recipe


def reconstruct(root: Path, recipe: dict, mirrors: dict[str, Path]) -> dict:
    """Build using existing Workshop prepare/new_project/build only.

    The recipe identifies logical sources; local mirror paths are supplied
    separately so moving between machines never rewrites the recipe.
    """
    validate_recipe(recipe)
    if not isinstance(mirrors, dict) or set(mirrors) != {s['id'] for s in recipe['sources']}:
        raise ValueError('SOURCE_MIRROR_BINDING_MISMATCH')
    root = Path(root).resolve()
    staged, pins, total = {}, [], 0
    paths = []
    for source in recipe['sources']:
        path = Path(mirrors[source['id']]).resolve()
        if path in paths:
            raise ValueError('DUPLICATE_MIRROR_BINDING')
        paths.append(path)
        prepared = shop.prepare(root, path, source['commit'])
        record = json.loads((prepared / '.ark-source.json').read_text(encoding='utf-8'))
        if record.get('commit') != source['commit'] or shop.files(prepared) != record.get('files'):
            raise ValueError('PREPARED_SOURCE_DRIFT')
        selected = []
        for mapping in source['files']:
            src, target = mapping['source'], mapping['target']
            if src not in record['files']:
                raise ValueError('MISSING_SOURCE_FILE:' + src)
            item = prepared.joinpath(*src.split('/'))
            if not item.is_file() or item.is_symlink():
                raise ValueError('UNSAFE_SOURCE_FILE:' + src)
            data = item.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest != record['files'][src]:
                raise ValueError('SOURCE_DIGEST_MISMATCH:' + src)
            total += len(data)
            if total > MAX_BYTES:
                raise ValueError('SELECTED_SOURCE_SIZE_EXCEEDED')
            staged[target] = data
            selected.append({'source': src, 'target': target, 'sha256': digest})
        pins.append({'id': source['id'], 'commit': source['commit'], 'files': selected})
    for material in recipe.get('inert_materials', []):
        staged[material['target']] = material['content'].encode('utf-8')
    manifest = {'schema': 'living-ark.carpseed-reconstruction.manifest/v0',
                'recipe': recipe, 'sources': pins, 'execution': 'not run',
                'authority': 'NONE', 'dependency_installation': 'none'}
    # The only newly authored content is a non-executable, finite receipt.
    staged[MANIFEST] = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode('utf-8')
    project = shop.new_project(root, recipe['name'])
    for name in ('README.md', '__main__.py'):
        (project / name).unlink()
    for name, data in staged.items():
        target = project.joinpath(*name.split('/'))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    shop.git(project, 'add', '--all')
    shop.git(project, '-c', 'core.hooksPath=' + str(project / '.no-hooks'),
             '-c', 'user.name=Living Ark CARPSEED',
             '-c', 'user.email=carpseed@localhost',
             '-c', 'commit.gpgsign=false', 'commit',
             '-m', 'Assemble pinned CARPSEED reconstruction sources')
    constructed = shop.git(project, 'rev-parse', '--verify', 'HEAD')
    prepared = shop.prepare(root, project, constructed)
    artifact = shop.build(root, prepared, recipe['artifact'])
    receipt = artifact.with_suffix(artifact.suffix + '.receipt.json')
    built = json.loads(receipt.read_text(encoding='utf-8'))
    if built.get('source_commit') != constructed or built.get('edited_since_prepare') or built.get('execution') != 'not run':
        raise AssertionError('WORKSHOP_BUILD_RECEIPT_MISMATCH')
    return {'disposition': 'BUILT_NOT_EXECUTED',
            'schema': 'living-ark.carpseed-reconstruction.result/v0',
            'artifact': str(artifact), 'receipt': str(receipt),
            'artifact_sha256': built['artifact_sha256'],
            'local_synthesis_commit': constructed, 'sources': pins,
            'execution': 'not run', 'operator_admission': 'NONE'}
