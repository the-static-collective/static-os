"""CARPSEED-RECON-004: offline, content-verified traveling reconstruction seed.

The carrier is an inert ZIP of a prior Workshop source-zip, its build receipt,
and an integrity manifest. It does NOT authenticate authors, execute source,
assert semantic equivalence, or grant local admission.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import re
import stat
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SCHEMA = 'living-ark.traveling-seed/v0'
INNER_SCHEMA = 'living-ark.carpseed-reconstruction.manifest/v0'
BUILD_SCHEMA = 'living-ark.build.v1'
MAX_ARCHIVE = 48 * 1024 * 1024
MAX_ENTRY = 32 * 1024 * 1024
MAX_FILES = 100
SEED_MANIFEST = 'traveling-seed.json'
ARTIFACT = 'source.zip'
RECEIPT = 'build-receipt.json'
MEMBERS = {SEED_MANIFEST, ARTIFACT, RECEIPT}
HEX = re.compile(r'[0-9a-f]{64}\Z')


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8')


def _safe_path(value: str) -> bool:
    if not isinstance(value, str) or not value or len(value) > 240 or '\\' in value:
        return False
    parts = value.split('/')
    return all(part and part not in ('.', '..', '.git')
               and not part.endswith((' ', '.'))
               and ':' not in part and not any(ord(c) < 32 for c in part)
               for part in parts)


def _read_zip(blob: bytes, *, expected: set[str] | None = None) -> dict[str, bytes]:
    if len(blob) > MAX_ARCHIVE:
        raise ValueError('ARCHIVE_TOO_LARGE')
    try:
        with ZipFile(io.BytesIO(blob)) as archive:
            infos = archive.infolist()
            if not 1 <= len(infos) <= MAX_FILES:
                raise ValueError('ARCHIVE_MEMBER_COUNT')
            names = set()
            total = 0
            for member in infos:
                name = member.filename
                mode = stat.S_IFMT(member.external_attr >> 16)
                if (not _safe_path(name) or name.casefold() in names
                        or member.is_dir() or mode not in (0, stat.S_IFREG)
                        or member.file_size > MAX_ENTRY):
                    raise ValueError('UNSAFE_ARCHIVE_MEMBER')
                names.add(name.casefold())
                total += member.file_size
                if total > MAX_ARCHIVE:
                    raise ValueError('ARCHIVE_EXPANSION_LIMIT')
            if expected is not None and set(m.filename for m in infos) != expected:
                raise ValueError('UNEXPECTED_ARCHIVE_MEMBER')
            return {info.filename: archive.read(info) for info in infos}
    except (OSError, EOFError, RuntimeError) as exc:
        raise ValueError('INVALID_ARCHIVE') from exc


def inspect_source_zip(artifact_bytes: bytes) -> dict:
    """Verify included source bytes against the actual reconstruction manifest."""
    entries = _read_zip(artifact_bytes)
    if 'carpseed-reconstruction-manifest.json' not in entries:
        raise ValueError('SOURCE_MANIFEST_MISSING')
    try:
        manifest = json.loads(entries['carpseed-reconstruction-manifest.json'])
    except (ValueError, TypeError) as exc:
        raise ValueError('INVALID_SOURCE_MANIFEST') from exc
    if (not isinstance(manifest, dict) or manifest.get('schema') != INNER_SCHEMA
            or manifest.get('execution') != 'not run'
            or manifest.get('authority') != 'NONE'):
        raise ValueError('SOURCE_MANIFEST_NOT_INERT')
    recipe = manifest.get('recipe')
    if (not isinstance(recipe, dict) or recipe.get('artifact') != 'source-zip'
            or recipe.get('schema') != 'living-ark.carpseed-reconstruction.recipe/v0'):
        raise ValueError('SOURCE_RECIPE_INVALID')
    expected = {'carpseed-reconstruction-manifest.json'}
    sources = manifest.get('sources')
    if not isinstance(sources, list) or not sources:
        raise ValueError('SOURCE_PINS_MISSING')
    for source in sources:
        if (not isinstance(source, dict) or not isinstance(source.get('commit'), str)
                or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', source['commit'])
                or not isinstance(source.get('files'), list)):
            raise ValueError('SOURCE_PINS_INVALID')
        for item in source['files']:
            if not isinstance(item, dict) or set(item) != {'source', 'target', 'sha256'}:
                raise ValueError('SOURCE_PIN_INVALID')
            target, hashed = item['target'], item['sha256']
            if (not _safe_path(target) or target in expected or target not in entries
                    or not isinstance(hashed, str) or not HEX.fullmatch(hashed)
                    or digest(entries[target]) != hashed):
                raise ValueError('SOURCE_BYTE_MISMATCH')
            expected.add(target)
    materials = recipe.get('inert_materials', [])
    if not isinstance(materials, list) or len(materials) > 8:
        raise ValueError('SOURCE_MATERIALS_INVALID')
    for item in materials:
        if not isinstance(item, dict) or set(item) != {'target', 'sha256', 'content'}:
            raise ValueError('SOURCE_MATERIAL_INVALID')
        name = item['target']
        if (not isinstance(name, str) or not name.startswith('evidence/')
                or not name.endswith('.json') or name in expected
                or name not in entries or not isinstance(item['content'], str)
                or entries[name] != item['content'].encode('utf-8')
                or digest(entries[name]) != item['sha256']):
            raise ValueError('SOURCE_MATERIAL_MISMATCH')
        expected.add(name)
    if expected != set(entries):
        raise ValueError('EXTRA_SOURCE_BYTES')
    return {'source_digest': digest(artifact_bytes),
            'source_count': len(expected) - 1,
            'source_commits': [x['commit'] for x in sources],
            'execution': 'NOT_RUN', 'authority': 'NONE'}


def _check_receipt(raw: bytes, source_digest: str) -> dict:
    try:
        receipt = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError('INVALID_BUILD_RECEIPT') from exc
    if (not isinstance(receipt, dict) or receipt.get('schema') != BUILD_SCHEMA
            or receipt.get('artifact_sha256') != source_digest
            or receipt.get('recipe') != 'source-zip'
            or receipt.get('execution') != 'not run'
            or receipt.get('edited_since_prepare') is not False):
        raise ValueError('BUILD_RECEIPT_MISMATCH')
    return receipt


def _zip_files(values: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with ZipFile(buffer, 'w', ZIP_DEFLATED) as archive:
        for name, value in sorted(values.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, value)
    return buffer.getvalue()


def make_seed(artifact: Path, receipt: Path, destination: Path) -> dict:
    """Seal an existing source-zip; never run it or contact a network."""
    artifact_data = Path(artifact).read_bytes()
    receipt_data = Path(receipt).read_bytes()
    source = inspect_source_zip(artifact_data)
    _check_receipt(receipt_data, source['source_digest'])
    manifest = {'schema': SCHEMA, 'source_sha256': source['source_digest'],
                'receipt_sha256': digest(receipt_data),
                'source_commits': source['source_commits'],
                'execution': 'NOT_RUN', 'authority': 'NONE'}
    output = _zip_files({ARTIFACT: artifact_data, RECEIPT: receipt_data,
                         SEED_MANIFEST: json_bytes(manifest)})
    if len(output) > MAX_ARCHIVE:
        raise ValueError('SEED_TOO_LARGE')
    target = Path(destination)
    if target.exists():
        raise FileExistsError('SEED_TARGET_EXISTS')
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as file:
        file.write(output)
    return {'schema': SCHEMA, 'disposition': 'SEALED_NOT_EXECUTED',
            'seed_sha256': digest(output), 'source_sha256': source['source_digest'],
            'execution': 'NOT_RUN', 'authority': 'NONE'}


def receive_seed(seed: Path, destination: Path, *, expected_sha256: str) -> dict:
    """Verify and write one source archive plus receipt on a disconnected host.

    The expected seed hash must arrive through a separate trusted channel;
    hashes embedded only in the seed are self-attestations, not provenance.
    """
    if not isinstance(expected_sha256, str) or not HEX.fullmatch(expected_sha256):
        raise ValueError('EXPECTED_HASH_REQUIRED')
    data = Path(seed).read_bytes()
    if digest(data) != expected_sha256:
        raise ValueError('SEED_DIGEST_MISMATCH')
    members = _read_zip(data, expected=MEMBERS)
    try:
        manifest = json.loads(members[SEED_MANIFEST])
    except (ValueError, TypeError) as exc:
        raise ValueError('SEED_MANIFEST_INVALID') from exc
    if (not isinstance(manifest, dict) or set(manifest) != {
        'schema', 'source_sha256', 'receipt_sha256', 'source_commits',
        'execution', 'authority'} or manifest['schema'] != SCHEMA
            or manifest['execution'] != 'NOT_RUN' or manifest['authority'] != 'NONE'
            or digest(members[ARTIFACT]) != manifest['source_sha256']
            or digest(members[RECEIPT]) != manifest['receipt_sha256']):
        raise ValueError('SEED_MANIFEST_MISMATCH')
    checked = inspect_source_zip(members[ARTIFACT])
    _check_receipt(members[RECEIPT], checked['source_digest'])
    if manifest['source_commits'] != checked['source_commits']:
        raise ValueError('SOURCE_COMMITS_MISMATCH')
    dest = Path(destination)
    if dest.exists():
        raise FileExistsError('RECEIVER_DESTINATION_EXISTS')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.seed-receive-', dir=dest.parent) as tmp:
        stage = Path(tmp)
        (stage / ARTIFACT).write_bytes(members[ARTIFACT])
        (stage / RECEIPT).write_bytes(members[RECEIPT])
        (stage / SEED_MANIFEST).write_bytes(members[SEED_MANIFEST])
        stage.rename(dest)
    return {'schema': SCHEMA, 'disposition': 'RECEIVED_NOT_EXECUTED',
            'seed_sha256': expected_sha256,
            'source_sha256': checked['source_digest'],
            'received_path': str(dest), 'execution': 'NOT_RUN',
            'authority': 'NONE', 'method_semantics_verified': False}
