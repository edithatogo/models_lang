"""Freeze and replay a held Liquid issue-triage workload through the shared recorder.

There is no live mode, transport, model loader, downloader or admission branch.
Consumer exports retain their ordered mixed questions and source bindings. Saved
response validity is a software observation, not native execution or task quality.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

from models_lang_decisions.contract import (
    ContractError, as_object, canonical_bytes, decode_object, digest_request,
    request_bytes, validate_bundle, validate_request,
)
from models_lang_decisions.runner import run_bundle


ROOT = Path(__file__).resolve().parents[2]
CANARY = Path(__file__).with_suffix('')
MAX_FILE_BYTES = 1048576
MAX_RESPONSES_BYTES = 16 * 1048576
MODEL = 'LiquidAI/d1-2B-GGUF'
REVISION = '4a181094d1b6addfaa3a0956f78e7ab2aa406a0c'
ALIAS = 'liquid-d1-q4-research'
SEMANTICS = 'liquid_lfm3_median'
CONSUMER_REVISION = '3f7abd1236011d8e7ee66c5be79cb77c525055f9'
RUNTIME_REFERENCE = {
    'engine': 'llama.cpp', 'release': 'b11960',
    'source_revision': '8642541b255bfb5dc39cd351a178be09013a55d6',
    'platform': 'linux-x86_64', 'quantization': 'Q4_0',
    'native_endpoint_path': '/v1/systemone',
    'model_asset': {'filename': 'd1-2B-Q4_0.gguf', 'bytes': 1049617728,
                    'sha256': 'ba3f4f437746636dfd51e3b68d5a7858b56de44b54299a189f91c246db0a08ea'},
    'runtime_asset': {'filename': 'llama-b11960-bin-ubuntu-x64.tar.gz', 'bytes': 22686210,
                      'sha256': '31cc3a6bc638ac6c48dc4b1b74888f1eaadf3d14227c1e5f67daf9a49541d97a'},
    'actual_runtime_verified': False,
}
# Prospective ceilings for this complete mixed workload, not observed capacity.
BUDGETS = {
    'max_request_bytes': 65536, 'max_response_bytes': 1048576,
    'max_complete_input_tokens': 8192, 'max_questions_per_request': 14,
    'max_requests': 8, 'max_answers': 100, 'max_elapsed_seconds': 480,
    'per_request_seconds': 60, 'load_seconds': 120, 'cleanup_seconds': 20,
    'worker_seconds': 660, 'cpu_threads': 3, 'resident_limit_bytes': 6442450944,
    'gpu_layers': 0,
}
CASE_IDS = [f'candidates_{index}' for index in range(4)]
QUESTION_NAMES = [
    'category', 'injection_or_abuse', 'severity', 'tracker_kind', 'tracker_intent',
    'complete_bug', 'complete_standard_update', 'complete_exemption_request',
    'complete_feature_request', 'complete_documentation', 'complete_question',
]
FLAGS = ('fresh', 'inventory_complete', 'privacy_cleared', 'scope_authorized')
SNAPSHOT_FIELDS = {'scope', 'repository_id', 'number', 'updated_at', 'title', 'body',
                   'form_kind', 'native_disposition', 'candidates', *FLAGS}


class CanaryError(ValueError):
    """One fixed diagnostic, without source text, local paths or provider messages."""


def _require(condition):
    if not condition:
        raise CanaryError('liquid_issue_canary_unverified')


def _hex(value, length):
    return type(value) is str and re.fullmatch(r'[0-9a-f]{' + str(length) + '}', value) is not None


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _consumer_digest(snapshot):
    # Repository Standards hashes sorted ASCII-escaped metadata. This differs
    # from order-preserving UTF-8 request serialization and is kept explicit.
    return _digest(json.dumps(snapshot, ensure_ascii=True, sort_keys=True,
                              separators=(',', ':'), allow_nan=False).encode('ascii'))


def _read(path, limit=MAX_FILE_BYTES):
    with Path(path).open('rb') as stream:
        raw = stream.read(limit + 1)
    _require(0 < len(raw) <= limit)
    return raw


def _source(value):
    source = as_object(value)
    _require(set(source) == {'repository', 'revision', 'files'}
             and source['repository'] == 'edithatogo/repository-standards'
             and source['revision'] == CONSUMER_REVISION)
    files = as_object(source['files'])
    _require({'scripts/issue_triage.py', 'scripts/issue_triage_native.py',
              'tooling/decision-native-assets.sha256'} <= files.keys() and len(files) <= 16)
    for name, digest in files.items():
        path = PurePosixPath(name)
        _require(not path.is_absolute() and '..' not in path.parts
                 and len(name) <= 256 and _hex(digest, 64))


def _case(row, index, runtime_digest):
    fields = {'case_id', 'candidate_count', 'snapshot', 'request', 'request_sha256',
              'snapshot_sha256', 'policy_sha256', 'native_identity', 'native_identity_sha256'}
    _require(type(row) is dict and set(row) == fields and row['case_id'] == CASE_IDS[index]
             and type(row['candidate_count']) is int and row['candidate_count'] == index)
    snapshot = as_object(row['snapshot'])
    _require(set(snapshot) == SNAPSHOT_FIELDS and snapshot['scope'] == 'synthetic'
             and snapshot['native_disposition'] == 'residual'
             and all(snapshot[key] is True for key in FLAGS)
             and row['snapshot_sha256'] == _consumer_digest(snapshot))
    candidates = snapshot['candidates']
    _require(type(candidates) is list and len(candidates) == index)
    request = validate_request(as_object(row['request']))
    _require(set(request) == {'model', 'state', 'questions'} and request['model'] == ALIAS
             and type(request['state']) is str and row['request_sha256'] == digest_request(request))
    state = decode_object(request['state'])
    _require(state == {key: snapshot[key] for key in ('title', 'body', 'candidates')})
    expected = QUESTION_NAMES + [f'duplicate_{number}' for number in range(index)]
    _require(list(request['questions']) == expected)
    for name, question in request['questions'].items():
        kind = ('choice' if name in ('category', 'tracker_kind', 'tracker_intent')
                else 'score' if name == 'severity' else 'noul')
        _require(question['type'] == kind)
    identity = {'model_id': MODEL, 'model_alias': ALIAS,
                'checkpoint_revision': REVISION, 'runtime_sha256': runtime_digest}
    _require(row['native_identity'] == identity
             and row['native_identity_sha256'] == _digest(canonical_bytes(identity))
             and _hex(row['policy_sha256'], 64))


def _inputs(directory):
    try:
        directory = Path(directory)
        protocol_raw = _read(directory / 'protocol.json')
        fixture_raw = _read(directory / 'fixtures.json')
        protocol = decode_object(protocol_raw, MAX_FILE_BYTES)
        fixture = decode_object(fixture_raw, MAX_FILE_BYTES)
        fields = {'schema_version', 'protocol_id', 'data_class', 'execution_enabled', 'fixture',
                  'fixture_sha256', 'candidate_id', 'checkpoint_revision', 'model_alias',
                  'score_semantics', 'repetitions', 'expected_requests', 'expected_answers',
                  'runtime_reference', 'resource_fit', 'tokenization_verified', 'budgets'}
        _require(set(protocol) == fields and type(protocol['schema_version']) is int
                 and protocol['schema_version'] == 1
                 and protocol['protocol_id'] == 'liquid-issue-triage-functional-v1'
                 and protocol['data_class'] == 'synthetic' and protocol['execution_enabled'] is False
                 and protocol['fixture'] == 'fixtures.json'
                 and protocol['fixture_sha256'] == _digest(fixture_raw)
                 and protocol['candidate_id'] == MODEL and protocol['checkpoint_revision'] == REVISION
                 and protocol['model_alias'] == ALIAS and protocol['score_semantics'] == SEMANTICS
                 and protocol['resource_fit'] == 'unknown' and protocol['tokenization_verified'] is False
                 and protocol['repetitions'] == [CASE_IDS, list(reversed(CASE_IDS))]
                 and type(protocol['expected_requests']) is int and protocol['expected_requests'] == 8
                 and type(protocol['expected_answers']) is int and protocol['expected_answers'] == 100
                 and canonical_bytes(protocol['runtime_reference']) == canonical_bytes(RUNTIME_REFERENCE)
                 and canonical_bytes(protocol['budgets']) == canonical_bytes(BUDGETS))
        _require(set(fixture) == {'schema_version', 'data_class', 'label_origin', 'source', 'cases'}
                 and type(fixture['schema_version']) is int and fixture['schema_version'] == 1
                 and fixture['data_class'] == 'synthetic'
                 and fixture['label_origin'] == 'consumer_authored_not_independently_adjudicated')
        _source(fixture['source'])
        catalogue = decode_object(_read(ROOT / 'catalog/candidates.json'), MAX_FILE_BYTES)
        candidates = [row for row in catalogue['models'] if row.get('hf_model_id') == MODEL]
        _require(len(candidates) == 1 and candidates[0]['revision'] == REVISION
                 and candidates[0]['candidate_role'] == 'typed_decision'
                 and candidates[0]['model_qualified'] is False)
        cases = fixture['cases']
        _require(type(cases) is list and len(cases) == 4)
        runtime_digest = _digest(canonical_bytes(protocol['runtime_reference']))
        for index, row in enumerate(cases):
            _case(row, index, runtime_digest)
        return protocol, fixture, _digest(protocol_raw), _digest(fixture_raw), runtime_digest
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError, OverflowError):
        raise CanaryError('liquid_issue_canary_unverified') from None


def _bundle(inputs):
    protocol, fixture, protocol_digest, fixture_digest, _ = inputs
    cases = {row['case_id']: row for row in fixture['cases']}
    requests = []
    for repetition, order in enumerate(protocol['repetitions'], 1):
        for name in order:
            case = cases[name]
            requests.append({
                'case_id': f'{name}:repeat_{repetition}', 'source_case_id': name,
                'repetition': repetition, 'candidate_count': case['candidate_count'],
                **{key: case[key] for key in ('request_sha256', 'snapshot_sha256',
                                              'policy_sha256', 'native_identity_sha256')},
                'request': copy.deepcopy(case['request']),
            })
    return validate_bundle({
        'schema_version': 2, 'evidence_kind': 'native_decision_request_bundle',
        'protocol_id': protocol['protocol_id'], 'protocol_sha256': protocol_digest,
        'fixture_sha256': fixture_digest, 'candidate_id': MODEL, 'checkpoint_revision': REVISION,
        'model_alias': ALIAS, 'score_semantics': SEMANTICS,
        'data_class': 'synthetic', 'requests': requests,
    })


def build_bundle(*, directory=CANARY):
    """Freeze the exact consumer workload without loading assets or invoking a model."""
    return _bundle(_inputs(directory))


def _record(inputs, bundle, mode, invoke=None):
    protocol, fixture, _, _, runtime_digest = inputs
    run = run_bundle(
        bundle, invoke, execution_mode=mode, max_elapsed_seconds=protocol['budgets']['max_elapsed_seconds'],
        runtime={'declared_reference': protocol['runtime_reference'], 'actual_identity_verified': False},
        provenance={'consumer_source': fixture['source'], 'runtime_reference_sha256': runtime_digest,
                    'embedded_bundle_sha256': _digest(request_bytes(bundle)),
                    'embedded_bundle_digest_kind': 'compact_order_preserving_utf8'},
    )
    answers = sum(len(row['normalized']['answers']) for row in run['records']
                  if row['status'] == 'response')
    return {
        'schema_version': 1, 'evidence_kind': 'held_liquid_issue_canary', 'preparation_status': 'held',
        'qualification_status': 'unqualified', 'execution_enabled': False,
        'inference_authorized': False, 'admission_authorized': False, 'promotion_authorized': False,
        'write_authorized': False, 'model_executed': False, 'identity_verified': False,
        'asset_bytes_verified': False, 'source_provenance_verified': False,
        'independent_labels_verified': False, 'semantic_accuracy_evaluated': False,
        'resource_fit': 'unknown', 'tokenization_verified': False, 'complete_input_tokens': None,
        'input_token_budget_scope': 'aggregate complete HTTP request, including all per-question prompts',
        'planned_requests': protocol['expected_requests'], 'planned_answers': protocol['expected_answers'],
        'validated_answers': answers, 'replay_complete': mode == 'replay' and run['valid_responses'] == 8,
        'runtime_reference_sha256': runtime_digest, 'runtime_identity_kind': 'declared_expected_reference',
        'source': fixture['source'], 'label_origin': fixture['label_origin'], 'budgets': protocol['budgets'],
        'holds': ['live_execution_disabled', 'current_loaded_identity_unverified',
                  'complete_native_tokenization_unverified', 'mixed_workload_resource_fit_unknown',
                  'workload_rights_not_admitted', 'independent_issue_quality_not_qualified'],
        'bundle': bundle, 'run': run,
    }


def preflight(*, directory=CANARY):
    """Return a held plan and the shared recorder's zero-invocation ledger."""
    inputs = _inputs(directory)
    return _record(inputs, _bundle(inputs), 'preflight')


def replay(responses, *, directory=CANARY):
    """Validate saved responses exhaustively; no latency or native execution claims."""
    inputs = _inputs(directory)
    bundle = _bundle(inputs)
    try:
        _require(type(responses) is dict)
        # Freeze caller-owned values before recording, including nested fields.
        responses = decode_object(request_bytes(responses), MAX_RESPONSES_BYTES)
        identifiers = [row['case_id'] for row in bundle['requests']]
        _require(responses.keys() <= set(identifiers))
    except (ValueError, TypeError, OverflowError):
        raise CanaryError('liquid_issue_canary_unverified') from None
    remaining = iter(identifiers)

    def saved(_):
        case_id = next(remaining)
        if case_id not in responses:
            raise ContractError('missing_response')
        return as_object(responses[case_id], 'response_object')

    return _record(inputs, bundle, 'replay', saved)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('preflight', 'replay'), nargs='?', default='preflight')
    parser.add_argument('--responses', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'replay':
            _require(args.responses is not None)
            responses = decode_object(_read(args.responses, MAX_RESPONSES_BYTES), MAX_RESPONSES_BYTES)
            report = replay(responses)
        else:
            _require(args.responses is None)
            report = preflight()
    except (CanaryError, ContractError, OSError, TypeError, ValueError):
        print(json.dumps({'schema_version': 1, 'evidence_kind': 'held_liquid_issue_canary',
                          'preparation_status': 'held', 'reason': 'liquid_issue_canary_unverified',
                          'qualification_status': 'unqualified', 'execution_enabled': False,
                          'model_executed': False, 'inference_authorized': False}))
        return 2
    # Nested question and option order is part of the native request identity.
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if args.command == 'preflight' or report['replay_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
