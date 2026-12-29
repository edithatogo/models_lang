"""Verify the frozen D03 synthetic preflight; never execute a model.

The three input files are byte-identical to the received consumer export.
The historical preflight and manifest are retained separately. Reproduction
permits a new preparation timestamp and its manifest binding only.
"""
from datetime import datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import stat

CONSUMER_REVISION = 'f295b29315cc1763f73ed2d7b05212f6ed9cc52d'
CONSUMER_TREE = 'c2d14012c43e011ab0019106e34a53124f8a9396'
PROTOCOL_ID = 'd03-liquid-native-collection-preflight-v1'
COLLECTION_SHA256 = 'd88f232170440f806bc0b6c00912aba92a6a6ae61a450ccd580d35c776856d6f'
FIXTURE_SHA256 = '8c8f94a797e88daa6e5442ea26b88ff1cca1c4744c30b34449a5dde94af7c1c2'
PROTOCOL_SHA256 = '6cf70d8149e203c837ac30aef1c4323e84a592e50abe11d8c4ce660890f210e5'
BUNDLE_SHA256 = 'ece5c668aea37b0d9547dce6a14a9251292dac002f567b4ae896d9e0d9d1f99b'
ORIGINAL_ARCHIVE_SHA256 = 'a4cc3af4f182f4f903e9d50fb96c36e6472fb73848b7d61e47f301f8847f8c73'
FILE_SHA256 = {
    'collection.json': FIXTURE_SHA256,
    'protocol.json': PROTOCOL_SHA256,
    'bundle.json': '7e573e3fd0bc7152b6b7533cadbad60b4d0eaa3b6ff4f8dc80d82712e122fc5f',
}
PREFLIGHT_NO_TIMESTAMP_SHA256 = 'd6f5e10ded1f381a134679e24383b981a3673bb12cfa8a2e4ceafdc8be7b32ba'
MANIFEST_WITHOUT_PREFLIGHT_SHA256 = '0956dcb59691eb16f768f2bca83cd5c06d6b674a759930cc9c63124eec333fe3'
NAMES = (*FILE_SHA256, 'preflight.json', 'manifest.json')
MAX_FILE_BYTES = 2 * 1048576
REQUESTS = 10
ANSWERS = 111


def need(condition, code):
    if not condition:
        raise ValueError(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical_file(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'),
                      allow_nan=False).encode('utf-8') + b'\n'


def read_input(path):
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        info = os.fstat(stream.fileno())
        need(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_FILE_BYTES, 'd03_input_file')
        raw = stream.read(MAX_FILE_BYTES + 1)
        need(len(raw) == info.st_size, 'd03_input_size')
    return raw


def verify_inputs(directory, *, prefix=''):
    """Read five bounded files and bind every byte except a fresh UTC timestamp.

    prefix='input-' is reserved for the worker's copy inside its own
    evidence directory. No labels or live model receipts are admitted here.
    """
    directory = Path(directory)
    need(prefix in ('', 'input-'), 'd03_input_prefix')
    need(directory.is_dir() and not directory.is_symlink(), 'd03_input_directory')
    if not prefix:
        need({p.name for p in directory.iterdir()} == set(NAMES), 'd03_input_inventory')
    files = {name: read_input(directory / (prefix + name)) for name in NAMES}
    for name, digest in FILE_SHA256.items():
        need(sha(files[name]) == digest, 'd03_frozen_input_' + name)
    bundle = json.loads(files['bundle.json'])
    need(sha(files['bundle.json'][:-1]) == BUNDLE_SHA256, 'd03_bundle_wire')
    need(len(bundle['requests']) == REQUESTS and
         sum(len(r['request']['questions']) for r in bundle['requests']) == ANSWERS,
         'd03_denominator')
    preflight = json.loads(files['preflight.json'])
    manifest = json.loads(files['manifest.json'])
    for name, value in (('preflight.json', preflight), ('manifest.json', manifest)):
        need(canonical_file(value) == files[name], 'd03_noncanonical_metadata')
    need(set(manifest['files']) == set(NAMES) - {'manifest.json'}, 'd03_manifest_inventory')
    for name, binding in manifest['files'].items():
        need(binding == {'bytes': len(files[name]), 'digest_kind': 'exact_file_bytes',
                         'sha256': sha(files[name])}, 'd03_manifest_binding')
    timestamp = preflight['provenance'].pop('recorded_at')
    need(type(timestamp) is str and len(timestamp) <= 40 and
         datetime.fromisoformat(timestamp).utcoffset() == timedelta(0), 'd03_preflight_timestamp')
    need(sha(canonical_file(preflight)[:-1]) == PREFLIGHT_NO_TIMESTAMP_SHA256, 'd03_preflight_identity')
    manifest['files'].pop('preflight.json')
    need(sha(canonical_file(manifest)[:-1]) == MANIFEST_WITHOUT_PREFLIGHT_SHA256, 'd03_manifest_identity')
    return files, bundle
