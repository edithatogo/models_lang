"""Explicit, default-held Liquid CPU execution of the frozen synthetic bundle.

The offline plan never downloads or starts anything. A received, enabled
condition and a first-attempt manual main-branch public Actions dispatch are
required before asset acquisition. Native execution is additionally conditional
on actual assets, isolation, template and complete tokenizer receipts.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

from models_lang_decisions.contract import (
    ContractError, IDENTITY_FIELDS, OPTIONAL_IDENTITY_FIELDS, decode_object,
    normalize_response, request_bytes, require, validate_run,
)
from models_lang_decisions.liquid_admission import (
    BUDGETS, CONDITION, FROZEN_BUNDLE_SHA256, SERVER_ARGUMENTS,
    SERVER_ARGUMENTS_SHA256, validate_liquid_cpu_ready,
    D03_CONDITION, D03_PROTOCOL_ID, D03_PROTOCOL_SHA256, D03_FIXTURE_SHA256,
    D03_FROZEN_BUNDLE_SHA256, D03_BUDGETS, D03_INPUT_REFERENCE,
    validate_liquid_d03_cpu_ready,
)
from models_lang_decisions.runner import run_bundle
from training.decision_models import liquid_issue_canary as frozen
from training.decision_models import liquid_d03_inputs as d03_inputs


ROOT = Path(__file__).resolve().parents[2]
CONDITION_FILE = Path(__file__).with_name('liquid_cpu_condition.json')
D03_CONDITION_FILE = Path(__file__).with_name('liquid_d03_condition.json')
PORT = 8091
ORIGIN = 'http://127.0.0.1:8091'
# Eight bounded responses may each be retained as raw/response/normalized data.
# The extra four response-sized units cover fixed source and controller receipts.
MAX_RECEIPT_BYTES = (3 * 8 + 4) * 1048576
D03_MAX_RECEIPT_BYTES = (3 * 10 + 4) * 1048576
LICENCE_SHA256 = '4d28ca14dedc0b3d0fcc2b3339f0e79931faa33874f3d24f522183a8fc70068c'
PROTOCOL_SHA256 = 'a5abe851e456c712f3123d32b475fa17389005913cab11d1f8881f1b9cad6794'
FIXTURE_SHA256 = '5273793d7c08cca251b73204136ed52c60bcb29633d278eaeac7daaa18a0aca0'
MODEL_URL = ('https://huggingface.co/LiquidAI/d1-2B-GGUF/resolve/'
             + frozen.REVISION + '/d1-2B-Q4_0.gguf')
RUNTIME_URL = ('https://github.com/ggml-org/llama.cpp/releases/download/b11960/'
               'llama-b11960-bin-ubuntu-x64.tar.gz')


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def d03_work(work):
    return re.fullmatch(r'liquid-d03-cpu-[1-9][0-9]*', Path(work).name) is not None


def receipt_limit(path):
    return D03_MAX_RECEIPT_BYTES if d03_work(Path(path).parent) else MAX_RECEIPT_BYTES


def read_json(path):
    limit = receipt_limit(path)
    with Path(path).open('rb') as stream:
        return decode_object(stream.read(limit + 1), limit)


def checkpoint(path, value, *, exclusive=False):
    """Durable whole-file replacement; reservations and final files never overwrite."""
    path = Path(path)
    raw = request_bytes(value) + b'\n'
    require(len(raw) <= receipt_limit(path), 'receipt_too_large')
    descriptor, name = tempfile.mkstemp(prefix='.' + path.name + '.', suffix='.partial', dir=path.parent)
    temporary = Path(name)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        if exclusive:
            os.link(temporary, path)
            temporary.unlink()
        else:
            os.replace(temporary, path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except BaseException:
        # Keep an interrupted staging file for diagnosis; a future publication
        # uses a unique name and cannot be blocked by this incomplete write.
        raise


def condition_and_bundle(path=CONDITION_FILE):
    condition = read_json(path)
    bundle = frozen.build_bundle()
    require(set(condition) == {
        'schema_version', 'execution_condition', 'execution_enabled', 'purpose',
        'bundle_sha256', 'protocol_sha256', 'fixture_sha256', 'manual_dispatch_only',
        'maximum_spend_usd', 'asset_acquisition_seconds', 'rights', 'qualification_status',
    }, 'liquid_condition_fields')
    for key, value in {
        'schema_version': 1, 'execution_condition': CONDITION,
        'purpose': 'synthetic_native_canary', 'bundle_sha256': FROZEN_BUNDLE_SHA256,
        'protocol_sha256': PROTOCOL_SHA256, 'fixture_sha256': FIXTURE_SHA256,
        'manual_dispatch_only': True, 'maximum_spend_usd': 0,
        'asset_acquisition_seconds': 180, 'qualification_status': 'unqualified',
    }.items():
        require(condition.get(key) == value and type(condition.get(key)) is type(value),
                'liquid_condition_identity')
    require(type(condition['execution_enabled']) is bool, 'liquid_condition_enabled')
    require(hashlib.sha256(request_bytes(bundle)).hexdigest() == FROZEN_BUNDLE_SHA256,
            'liquid_frozen_bundle')
    require(bundle['protocol_sha256'] == PROTOCOL_SHA256
            and bundle['fixture_sha256'] == FIXTURE_SHA256, 'liquid_frozen_inputs')
    validate_rights(condition, 'authored_synthetic_issue_triage_functional_canary')
    return condition, bundle


def validate_rights(condition, scope):
    rights = condition['rights']
    require(type(rights) is dict and set(rights) == {
        'licence', 'source_url', 'bytes', 'sha256', 'disposition', 'use_basis', 'scope',
    }, 'liquid_rights')
    require(rights['licence'] == 'LicenseRef-LFM-Open-1.0'
            and rights['source_url'] == MODEL_URL.rsplit('/', 1)[0] + '/LICENSE'
            and type(rights['bytes']) is int and rights['bytes'] == 10574
            and rights['sha256'] == LICENCE_SHA256
            and rights['scope'] == scope,
            'liquid_rights_identity')
    if rights['disposition'] == 'synthetic_research_permitted':
        require(type(rights['use_basis']) is str and 1 <= len(rights['use_basis']) <= 2048,
                'liquid_rights_unresolved')
    else:
        require(not condition['execution_enabled'], 'liquid_rights_unresolved')
        require(rights['disposition'] == 'held_use_specific_eligibility_unresolved'
                and rights['use_basis'] is None, 'liquid_held_rights')


def d03_bundle(bundle):
    return bundle.get('protocol_id') == D03_PROTOCOL_ID


def profile(bundle):
    if d03_bundle(bundle):
        require(hashlib.sha256(request_bytes(bundle)).hexdigest() == D03_FROZEN_BUNDLE_SHA256,
                'liquid_d03_bundle')
        return D03_CONDITION, D03_CONDITION_FILE, D03_FROZEN_BUNDLE_SHA256, D03_BUDGETS
    return CONDITION, CONDITION_FILE, FROZEN_BUNDLE_SHA256, BUDGETS


def d03_binding(files):
    return {**D03_INPUT_REFERENCE,
            'preflight_sha256': d03_inputs.sha(files['preflight.json']),
            'manifest_sha256': d03_inputs.sha(files['manifest.json'])}


def d03_condition_and_bundle(directory, *, prefix=''):
    files, bundle = d03_inputs.verify_inputs(directory, prefix=prefix)
    name, path, digest, budgets = profile(bundle)
    require(name == D03_CONDITION, 'liquid_d03_condition')
    condition = read_json(path)
    expected = {
        'schema_version': 1, 'execution_condition': name,
        'purpose': 'synthetic_native_canary', 'bundle_sha256': digest,
        'protocol_sha256': D03_PROTOCOL_SHA256, 'fixture_sha256': D03_FIXTURE_SHA256,
        'manual_dispatch_only': True, 'maximum_spend_usd': 0,
        'asset_acquisition_seconds': 180, 'qualification_status': 'unqualified',
        'input_reference': D03_INPUT_REFERENCE,
    }
    require(set(condition) == set(expected) | {'rights', 'execution_enabled'},
            'liquid_d03_condition_fields')
    for key, value in expected.items():
        require(type(condition.get(key)) is type(value) and condition[key] == value,
                'liquid_d03_condition_identity')
    require(type(condition['execution_enabled']) is bool, 'liquid_condition_enabled')
    validate_rights(condition, 'authored_synthetic_d03_diagnostic')
    require(len(bundle['requests']) == budgets['max_requests']
            and sum(len(r['request']['questions']) for r in bundle['requests']) == budgets['max_answers'],
            'liquid_d03_population')
    return condition, bundle, files


def d03_plan(directory):
    condition, bundle, files = d03_condition_and_bundle(directory)
    _, path, digest, budgets = profile(bundle)
    return {
        'evidence_kind': 'liquid_d03_cpu_execution_plan',
        'execution_enabled': condition['execution_enabled'],
        'condition_sha256': sha256(path), 'bundle_sha256': digest,
        'input_reference': d03_binding(files),
        'planned_requests': budgets['max_requests'], 'planned_answers': budgets['max_answers'],
        'budgets': dict(budgets), 'rights_disposition': condition['rights']['disposition'],
        'manual_dispatch_only': True, 'model_executed': False,
        'actual_runtime_verified': False, 'complete_tokenization_verified': False,
        'resource_fit': 'unknown', 'qualification_status': 'unqualified',
    }


def validate_profile_admission(bundle, admission):
    if d03_bundle(bundle):
        return validate_liquid_d03_cpu_ready(bundle, admission)
    return validate_liquid_cpu_ready(bundle, admission)


def plan():
    condition, bundle = condition_and_bundle()
    return {
        'evidence_kind': 'liquid_cpu_execution_plan', 'execution_enabled': condition['execution_enabled'],
        'condition_sha256': sha256(CONDITION_FILE), 'bundle_sha256': FROZEN_BUNDLE_SHA256,
        'planned_requests': len(bundle['requests']), 'planned_answers': 100,
        'budgets': dict(BUDGETS), 'rights_disposition': condition['rights']['disposition'],
        'manual_dispatch_only': True, 'model_executed': False,
        'actual_runtime_verified': False, 'complete_tokenization_verified': False,
        'resource_fit': 'unknown', 'qualification_status': 'unqualified',
    }


def github_context(event, environment, checked_out_sha, *, d03=False):
    """A context receipt is a prerequisite, never an authority token or credential."""
    required = {
        'GITHUB_REPOSITORY': 'edithatogo/models_lang', 'GITHUB_REPOSITORY_ID': '1255096671',
        'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_REF': 'refs/heads/main',
        'GITHUB_RUN_ATTEMPT': '1', 'RUNNER_ENVIRONMENT': 'github-hosted',
        'RUNNER_OS': 'Linux', 'RUNNER_ARCH': 'X64', 'DECISION_RUNNER_LABEL': 'ubuntu-24.04',
        ('LIQUID_D03_CANARY_EXECUTE' if d03 else 'LIQUID_CANARY_EXECUTE'): 'true',
    }
    require(all(environment.get(key) == value for key, value in required.items()),
            'liquid_public_manual_context')
    repository = event.get('repository', {})
    require(type(repository) is dict and repository.get('id') == 1255096671
            and repository.get('full_name') == 'edithatogo/models_lang'
            and repository.get('visibility') == 'public' and repository.get('private') is False
            and repository.get('fork') is False and repository.get('archived') is False
            and repository.get('default_branch') == 'main', 'liquid_repository_context')
    input_name = 'execute_d03_cpu_canary' if d03 else 'execute_cpu_canary'
    require(event.get('inputs', {}).get(input_name) in (True, 'true'),
            'liquid_explicit_dispatch_required')
    if d03:
        require(environment.get('GITHUB_WORKFLOW_REF') ==
                'edithatogo/models_lang/.github/workflows/liquid-d03-cpu-canary.yml@refs/heads/main',
                'liquid_d03_workflow_identity')
    run_id = environment.get('GITHUB_RUN_ID', '')
    source = environment.get('GITHUB_SHA', '')
    require(re.fullmatch(r'[1-9][0-9]*', run_id) is not None
            and re.fullmatch(r'[0-9a-f]{40}', source) is not None
            and source == checked_out_sha, 'liquid_checkout_identity')
    return {
        'route': 'github_standard_public', 'repository': 'edithatogo/models_lang',
        'repository_visibility': 'public', 'runner_environment': 'github-hosted',
        'runner_label': 'ubuntu-24.04', 'maximum_spend_usd': 0,
        'ref': 'refs/heads/main', 'run_id': run_id, 'reviewed_source_sha': source,
        'checked_out_source_sha': checked_out_sha,
    }


def verify_asset(path, expected):
    require(path.is_file() and not path.is_symlink(), 'liquid_asset_file')
    require(path.stat().st_size == expected['bytes'] and sha256(path) == expected['sha256'],
            'liquid_asset_digest')
    return {**expected, 'verified': True}


def acquire_asset(url, destination, expected, deadline):
    remaining = deadline - time.monotonic()
    require(remaining > 0, 'liquid_acquisition_deadline')
    partial = destination.with_suffix(destination.suffix + '.part')
    require(not destination.exists() and not partial.exists(), 'liquid_asset_reservation')
    command = [
        'curl', '--fail', '--silent', '--show-error', '--location', '--proto', '=https',
        '--proto-redir', '=https', '--retry', '0', '--connect-timeout', '20',
        '--max-time', str(max(1, int(remaining))), '--max-filesize', str(expected['bytes']),
        '--output', str(partial), url,
    ]
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            timeout=remaining, check=False)
    require(result.returncode == 0, 'liquid_asset_acquisition_failed')
    verify_asset(partial, expected)
    os.link(partial, destination)
    partial.unlink()
    destination.chmod(0o444)
    return verify_asset(destination, expected)


def extract_runtime(archive, target):
    """Only an exact verified release reaches extraction; bind every regular member."""
    verify_asset(archive, frozen.RUNTIME_REFERENCE['runtime_asset'])
    target.mkdir()
    with tarfile.open(archive, 'r:gz') as stream:
        members = stream.getmembers()
        require(len(members) <= 1024 and sum(row.size for row in members) <= 256 * 1048576,
                'liquid_runtime_archive_size')
        stream.extractall(target, members=members, filter='data')
    files = {}
    for path in sorted(target.rglob('*')):
        if path.is_file():
            require(path.resolve().is_relative_to(target.resolve()), 'liquid_runtime_member')
            files[str(path.relative_to(target))] = {
                'bytes': path.stat().st_size, 'sha256': sha256(path),
            }
    binaries = [path for path in target.rglob('llama-server') if path.is_file() and not path.is_symlink()]
    require(len(binaries) == 1 and os.access(binaries[0], os.X_OK), 'liquid_runtime_binary')
    return binaries[0], files


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ContractError('liquid_redirect_rejected')


@contextmanager
def absolute_deadline(seconds):
    """Main-thread Linux deadline, including a response which trickles indefinitely."""
    require(0 < seconds <= BUDGETS['worker_seconds'], 'liquid_deadline')
    previous = signal.getsignal(signal.SIGALRM)
    require(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0), 'liquid_nested_deadline')

    def expired(_number, _frame):
        raise TimeoutError('liquid_absolute_deadline')

    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def local_json(path, payload=None, *, seconds=10):
    require(path in ('/health', '/props', '/tokenize', '/v1/systemone'), 'liquid_local_route')
    if path == '/v1/systemone':
        require(payload is not None and len(request_bytes(payload)) <= BUDGETS['max_request_bytes'],
                'liquid_request_size')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    message = urllib.request.Request(
        ORIGIN + path, data=None if payload is None else request_bytes(payload),
        headers={'Content-Type': 'application/json', 'Connection': 'close'},
        method='GET' if payload is None else 'POST',
    )
    with absolute_deadline(seconds):
        with opener.open(message, timeout=seconds) as response:
            raw = response.read(BUDGETS['max_response_bytes'] + 1)
    return decode_object(raw, BUDGETS['max_response_bytes'])


def tokenize_bundle(bundle, metadata, tokenize):
    """Count every real, fully rendered per-question input before any decision POST."""
    from training.decision_models import liquid_prompt_tokens as prompts

    _, _, _, budgets = profile(bundle)
    render = prompts.render_d03_request if d03_bundle(bundle) else prompts.render_request
    return count_prompt_tokens(bundle, metadata, tokenize, render, budgets)


def count_prompt_tokens(bundle, metadata, tokenize, render, budgets):
    from training.decision_models import liquid_prompt_tokens as prompts

    started = time.monotonic()
    calls = 0

    def counted(payload):
        nonlocal calls
        calls += 1
        return tokenize(payload)

    probes = {label: counted(body) for label, body in prompts.LABEL_PROBES.items()}
    labels = prompts.validate_label_tokens(probes, metadata)
    records = []
    cache = {}
    for row in bundle['requests']:
        digest = row['request_sha256']
        if digest not in cache:
            questions = []
            for prompt in render(row['request'], metadata, label_tokens=labels):
                result = counted({'content': prompt['text'], 'add_special': False,
                                  'parse_special': True, 'with_pieces': False})
                tokens = result.get('tokens')
                require(type(tokens) is list and 0 < len(tokens) <= 8192
                        and all(type(token) is int and 0 <= token < metadata.tokenizer_vocab_size
                                for token in tokens), 'liquid_prompt_token_count')
                questions.append({'name': prompt['question_id'], 'prompt_sha256': prompt['utf8_sha256'],
                                  'token_vector_sha256': hashlib.sha256(request_bytes({'tokens': tokens})).hexdigest(),
                                  'token_count': len(tokens)})
            total = sum(question['token_count'] for question in questions)
            require(total <= budgets['max_complete_input_tokens'], 'liquid_complete_input_tokens')
            cache[digest] = {'complete_input_tokens': total, 'questions': questions}
        records.append({'case_id': row['case_id'], 'request_sha256': digest, **cache[digest]})
    return {
        'evidence_kind': 'liquid_complete_input_tokens',
        'runtime_source_revision': frozen.RUNTIME_REFERENCE['source_revision'],
        'model_sha256': frozen.RUNTIME_REFERENCE['model_asset']['sha256'],
        'named_template_sha256': metadata.template_sha256,
        'renderer_source_sha256': sha256(Path(prompts.__file__)),
        'add_special': False, 'parse_special': True, 'actual_tokenizer_verified': True,
        'actual_template_verified': True, 'inference_performed': False,
        'label_token_ids': labels, 'records': records,
        'tokenization_http_calls': calls, 'tokenization_elapsed_seconds': time.monotonic() - started,
    }


def reserve(work, condition, bundle, context, hardware, *, input_files=None):
    name, condition_path, digest, budgets = profile(bundle)
    require(d03_bundle(bundle) == d03_work(work) == (input_files is not None),
            'liquid_d03_reservation')
    work.mkdir(parents=False, exist_ok=False)
    if input_files is not None:
        require(set(input_files) == set(d03_inputs.NAMES), 'liquid_d03_input_inventory')
        for filename in d03_inputs.NAMES:
            with (work / ('input-' + filename)).open('xb') as stream:
                stream.write(input_files[filename])
                stream.flush()
                os.fsync(stream.fileno())
        verified, verified_bundle = d03_inputs.verify_inputs(work, prefix='input-')
        require(verified == input_files and request_bytes(verified_bundle) == request_bytes(bundle),
                'liquid_d03_reserved_inputs')
    checkpoint(work / 'bundle.json', bundle, exclusive=True)
    report = {
        'schema_version': 1, 'evidence_kind': 'liquid_cpu_execution_receipt',
        'status': 'incomplete', 'phase': 'reserved', 'qualification_status': 'unqualified',
        'condition_sha256': sha256(condition_path), 'execution_condition': name,
        'bundle_sha256': digest, 'runner_context': context,
        'condition': condition, 'hardware_preflight': hardware,
        'parent_netns': hardware['parent_netns'], 'budgets': dict(budgets),
        'planned_requests': budgets['max_requests'], 'planned_answers': budgets['max_answers'],
        'native_request_attempts': 0,
        'actual_native_inference_observed': False, 'semantic_accuracy_evaluated': False,
        'independent_labels_verified': False, 'runtime': {}, 'admission': None,
        'records': [{'case_id': row['case_id'], 'request_sha256': row['request_sha256'],
                     'status': 'not_attempted', 'raw_response': None, 'normalized': None,
                     'latency_ms': None, 'error': None} for row in bundle['requests']],
    }
    if input_files is not None:
        report['d03_inputs'] = d03_binding(input_files)
    checkpoint(work / 'receipt.json', report, exclusive=True)
    return report


def verify_extracted_files(assets):
    root = Path(assets['runtime_directory'])
    for name, expected in assets['runtime_files'].items():
        path = root / name
        require(path.resolve().is_relative_to(root.resolve()) and path.is_file(),
                'liquid_runtime_file_missing')
        require(path.stat().st_size == expected['bytes'] and sha256(path) == expected['sha256'],
                'liquid_runtime_file_changed')


def runtime_environment(binary, assets):
    return {
        'PATH': '/usr/bin:/bin', 'HOME': str(assets), 'TMPDIR': str(assets),
        'LD_LIBRARY_PATH': str(binary.parent), 'LANG': 'C.UTF-8',
        'CUDA_VISIBLE_DEVICES': '', 'OMP_NUM_THREADS': '3', 'MKL_NUM_THREADS': '3',
        'HF_HUB_OFFLINE': '1', 'HF_HUB_DISABLE_IMPLICIT_TOKEN': '1',
        'TRANSFORMERS_OFFLINE': '1',
    }


def stop_server(server):
    """Always terminate the owned session, including descendants of an exited leader."""
    started = time.monotonic()
    if server is None:
        return {'status': 'not_started', 'elapsed_seconds': 0, 'owned_group_gone': True}
    group = server.pid  # created with start_new_session=True, before any server exec.
    for number, seconds in ((signal.SIGTERM, 4), (signal.SIGKILL, 4)):
        try:
            os.killpg(group, number)
        except ProcessLookupError:
            break
        try:
            server.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            continue
        try:
            os.killpg(group, 0)
        except ProcessLookupError:
            break
    try:
        os.killpg(group, 0)
        gone = False
    except ProcessLookupError:
        gone = True
    with socket.socket() as probe:
        probe.settimeout(0.25)
        listener_gone = probe.connect_ex(('127.0.0.1', PORT)) != 0
    return {'status': 'passed' if gone and listener_gone else 'failed',
            'owned_group_gone': gone, 'listener_gone': listener_gone,
            'elapsed_seconds': time.monotonic() - started, 'returncode': server.poll()}


def mounted_dependencies(pid, root, files):
    paths = set()
    for line in Path(f'/proc/{pid}/maps').read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) == 6 and fields[5].startswith('/'):
            path = Path(fields[5])
            if '.so' in path.name:
                paths.add(path)
    require(paths, 'liquid_runtime_dependencies_missing')
    records = []
    for path in sorted(paths):
        require(path.is_file(), 'liquid_runtime_dependency_unreadable')
        value = {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha256(path)}
        if path.is_relative_to(root):
            require(files.get(str(path.relative_to(root))) == {
                'bytes': value['bytes'], 'sha256': value['sha256'],
            }, 'liquid_runtime_dependency_changed')
        records.append(value)
    return {'files': records, 'manifest_sha256': hashlib.sha256(request_bytes({'files': records})).hexdigest(),
            'archive_members_verified': True}


def make_admission(report, assets, binary_receipt, dependencies, metadata, tokens, memory, *, bundle=None):
    bundle = frozen.build_bundle() if bundle is None else bundle
    name, _, digest, budgets = profile(bundle)
    hardware = report['hardware_preflight']
    runtime = {
        key: frozen.RUNTIME_REFERENCE[key]
        for key in ('engine', 'release', 'source_revision', 'platform', 'quantization')
    }
    runtime.update(
        reference_sha256=hashlib.sha256(frozen.canonical_bytes(frozen.RUNTIME_REFERENCE)).hexdigest(),
        argv=list(SERVER_ARGUMENTS), argv_sha256=SERVER_ARGUMENTS_SHA256,
        tokenizer_model_sha256=frozen.RUNTIME_REFERENCE['model_asset']['sha256'],
        named_template_sha256=metadata.template_sha256, actual_tokenizer_verified=True,
        actual_template_verified=True, private_weight_loading=True,
    )
    admission = {
        'schema_version': 3, 'execution_condition': name, 'purpose': 'synthetic_native_canary',
        **{key: bundle[key] for key in (*IDENTITY_FIELDS, *OPTIONAL_IDENTITY_FIELDS)},
        'bundle_sha256': digest, 'licence_disposition': 'synthetic_research_permitted',
        'qualification_status': 'unqualified', 'paid_fallback': False, 'runtime_ready': True,
        'run_attempt': 1, 'trigger': 'workflow_dispatch', 'budgets': dict(budgets),
        'runner_context': report['runner_context'],
        'hardware': {'architecture': platform.machine(), 'cuda_available': False, 'gpu_memory_bytes': 0,
                     'effective_available_memory_bytes': hardware['effective_available_memory_bytes'],
                     'disk_free_bytes': hardware['disk_free_bytes']},
        'verified_assets': {
            'identity_kind': 'verified_mounted_assets', 'model': assets['model'],
            'runtime_archive': assets['runtime_archive'], 'runtime_binary': binary_receipt,
            'runtime_dependencies': dependencies,
        },
        'runtime': runtime, 'memory_enforcement': memory,
        'supervision': {'external_supervisor': True, 'absolute_deadlines': True,
                        'owned_process_group': True, 'cleanup_reserved': True},
        'tokenization': tokens,
    }
    if d03_bundle(bundle):
        admission['d03_inputs'] = report['d03_inputs']
    return validate_profile_admission(bundle, admission)


def normalize_native_response(request, raw, token_receipt):
    """Use the same readout and complete-usage checks in live, recovery and receiving."""
    normalized = normalize_response(request, raw, score_semantics=frozen.SEMANTICS)
    require(raw.get('usage', {}).get('input_tokens') == token_receipt['complete_input_tokens'],
            'liquid_native_input_usage_mismatch')
    require(type(raw.get('usage', {}).get('output_tokens')) is int
            and raw['usage']['output_tokens'] == 0, 'liquid_native_output_usage_mismatch')
    return normalized


def remaining_native_seconds(request_started, inference_started, now):
    """Include durable pre-call work in the absolute native request allowance."""
    per_request = BUDGETS['per_request_seconds'] - (now - request_started)
    aggregate = BUDGETS['max_elapsed_seconds'] - (now - inference_started)
    require(per_request > 0, 'liquid_request_deadline')
    require(aggregate > 0, 'liquid_aggregate_deadline')
    return min(per_request, aggregate)


def verified_server_inputs(work, report):
    """Verify the fixed model, runtime and metadata before launch."""
    from training.decision_models import liquid_prompt_tokens as prompts

    assets = read_json(work / 'assets.json')
    directory = work / 'assets'
    model = directory / frozen.RUNTIME_REFERENCE['model_asset']['filename']
    archive = directory / frozen.RUNTIME_REFERENCE['runtime_asset']['filename']
    verify_asset(model, frozen.RUNTIME_REFERENCE['model_asset'])
    verify_asset(archive, frozen.RUNTIME_REFERENCE['runtime_asset'])
    verify_extracted_files(assets)
    metadata_diagnostic = {
        'evidence_kind': 'liquid_gguf_metadata_observation',
        'model_sha256': frozen.RUNTIME_REFERENCE['model_asset']['sha256'],
        'model_asset_verified': True, 'metadata_admitted': False,
    }
    report['phase'] = 'metadata_validation'
    checkpoint(work / 'receipt.json', report)
    try:
        metadata = prompts.read_metadata(model, diagnostic=metadata_diagnostic)
        metadata_diagnostic['metadata_admitted'] = True
    finally:
        checkpoint(work / 'metadata.json', metadata_diagnostic, exclusive=True)
    binary = Path(assets['binary'])
    require(binary.resolve().is_relative_to(directory.resolve()), 'liquid_binary_path')
    environment = runtime_environment(binary, directory)
    version = subprocess.run([str(binary), '--version'], cwd=directory, env=environment,
                             capture_output=True, timeout=10, check=False)
    version_text = (version.stdout + version.stderr).decode('utf-8', errors='strict')
    require(version.returncode == 0 and len(version_text) <= 16384
            and '11960' in version_text and frozen.RUNTIME_REFERENCE['source_revision'][:7] in version_text,
            'liquid_runtime_version')
    report['runtime']['version_output'] = version_text
    # Check the isolated namespace's listener before starting our owned process.
    with socket.socket() as port_probe:
        port_probe.bind(('127.0.0.1', PORT))
    return assets, directory, model, metadata, binary, environment


def verify_server(work, report, server, assets, directory, model, binary):
    """Check the running process and its mounted dependencies."""
    deadline = report['runtime']['load_started_monotonic'] + BUDGETS['load_seconds']
    while True:
        require(server.poll() is None, 'liquid_server_exited_during_load')
        remaining = deadline - time.monotonic()
        require(remaining > 0, 'liquid_load_deadline')
        try:
            health = local_json('/health', seconds=min(2, remaining))
            if health.get('status') == 'ok':
                break
        except (OSError, TimeoutError):
            pass
        time.sleep(min(0.1, max(0, deadline - time.monotonic())))
    report['runtime']['model_load_elapsed_seconds'] = time.monotonic() - report['runtime']['server_started_monotonic']
    require(Path(f'/proc/{server.pid}/exe').resolve() == binary.resolve(), 'liquid_process_executable')
    require(Path(f'/proc/{server.pid}/cmdline').read_bytes().split(b'\0')[:-1]
            == [os.fsencode(str(binary)), *(os.fsencode(arg) for arg in SERVER_ARGUMENTS)],
            'liquid_process_arguments')
    require(Path(f'/proc/{server.pid}/cwd').resolve() == directory.resolve(), 'liquid_process_directory')
    require(Path(f'/proc/{server.pid}/cgroup').read_bytes() == Path('/proc/self/cgroup').read_bytes(),
            'liquid_server_cgroup')
    verify_asset(model, frozen.RUNTIME_REFERENCE['model_asset'])
    verify_extracted_files(assets)
    dependencies = mounted_dependencies(server.pid, Path(assets['runtime_directory']), assets['runtime_files'])
    binary_receipt = {'bytes': binary.stat().st_size, 'sha256': sha256(binary),
                      'archive_member_verified': True, 'process_executable_verified': True}
    return dependencies, binary_receipt


def worker(work):
    """Private-network, CPU-only service worker; the parent owns external deadlines."""
    from training.decision_models import liquid_cpu_isolation as isolation
    from training.decision_models import liquid_prompt_tokens as prompts

    if d03_work(work):
        condition, bundle, files = d03_condition_and_bundle(work, prefix='input-')
    else:
        condition, bundle = condition_and_bundle()
        files = None
    name, condition_path, digest, budgets = profile(bundle)
    require(condition['execution_enabled'], 'liquid_execution_disabled')
    report = read_json(work / 'receipt.json')
    require(report['condition_sha256'] == sha256(condition_path)
            and report['bundle_sha256'] == digest, 'liquid_worker_identity')
    if files is not None:
        require(report['execution_condition'] == name
                and report['d03_inputs'] == d03_binding(files)
                and sha256(work / 'bundle.json') == d03_inputs.FILE_SHA256['bundle.json'],
                'liquid_d03_worker_binding')
    server = None
    server_log = None
    report['runtime']['worker_started_monotonic'] = time.monotonic()
    report['runtime']['load_started_monotonic'] = report['runtime']['worker_started_monotonic']
    checkpoint(work / 'receipt.json', report)
    try:
        memory = isolation.service_memory(report['service_unit'], work=work,
                                           expected_parent_netns=report['parent_netns'])
        require(memory['active'] and memory['limits_read_back_verified']
                and memory['all_processes_contained'], 'liquid_memory_enforcement')
        assets, directory, model, metadata, binary, environment = verified_server_inputs(work, report)
        report['phase'] = 'loading'
        report['runtime']['server_started_monotonic'] = time.monotonic()
        checkpoint(work / 'receipt.json', report)
        server_log = (work / 'server.log').open('xb')
        server = subprocess.Popen([str(binary), *SERVER_ARGUMENTS], cwd=directory, env=environment,
                                  stdout=server_log, stderr=subprocess.STDOUT, start_new_session=True)
        report['runtime']['server_pid'] = server.pid
        checkpoint(work / 'receipt.json', report)
        dependencies, binary_receipt = verify_server(work, report, server, assets, directory, model, binary)
        report['phase'] = 'tokenizing'
        checkpoint(work / 'receipt.json', report)
        tokens = tokenize_bundle(bundle, metadata, lambda payload: local_json('/tokenize', payload, seconds=5))
        checkpoint(work / 'tokenization.json', tokens, exclusive=True)
        # Refresh actual controller readback immediately before admission.
        memory = isolation.service_memory(report['service_unit'], work=work,
                                           expected_parent_netns=report['parent_netns'])
        admission = make_admission(report, assets, binary_receipt, dependencies, metadata, tokens, memory,
                                   bundle=bundle)
        require(time.monotonic() - report['runtime']['load_started_monotonic'] <= BUDGETS['load_seconds'],
                'liquid_preparation_deadline')
        report['admission'] = admission
        report['runtime']['native_identity'] = admission['runtime']
        report['phase'] = 'native'
        report['runtime']['preparation_elapsed_seconds'] = time.monotonic() - report['runtime']['load_started_monotonic']
        report['runtime']['load_started_monotonic'] = None
        checkpoint(work / 'receipt.json', report)
        position = 0

        def invoke(request):
            nonlocal position
            index = position
            position += 1
            row = report['records'][index]
            started = time.monotonic()
            first = report['runtime'].setdefault('inference_started_monotonic', started)
            remaining = BUDGETS['max_elapsed_seconds'] - (started - first)
            require(remaining > 0, 'liquid_aggregate_deadline')
            row['status'] = 'in_progress_unknown_if_interrupted'
            report['runtime']['active_request_started_monotonic'] = started
            report['native_request_attempts'] += 1
            checkpoint(work / 'receipt.json', report)
            try:
                remaining = remaining_native_seconds(started, first, time.monotonic())
                raw = local_json('/v1/systemone', request, seconds=remaining)
                row['raw_response'] = raw
                # Save raw evidence even when validation or usage comparison fails.
                checkpoint(work / 'receipt.json', report)
                normalized = normalize_native_response(request, raw, tokens['records'][index])
                # A late result cannot pass merely because the sampled parent
                # happened not to observe the final interval.
                remaining_native_seconds(started, first, time.monotonic())
                row.update(status='response', normalized=normalized, error=None)
                report['actual_native_inference_observed'] = True
                return raw
            except (OSError, TimeoutError):
                row.update(status='error', error='transport_failed_outcome_unknown')
                raise
            except (ContractError, ValueError, TypeError):
                row.update(status='error', error='native_response_invalid')
                raise
            finally:
                row['latency_ms'] = (time.monotonic() - started) * 1000
                report['runtime']['active_request_started_monotonic'] = None
                checkpoint(work / 'receipt.json', report)

        run = run_bundle(bundle, invoke, execution_mode='live', admission=admission,
                         runtime=admission['runtime'], max_elapsed_seconds=BUDGETS['max_elapsed_seconds'],
                         provenance={'bundle_sha256': digest,
                                     'condition_sha256': report['condition_sha256'],
                                     'runner_context': report['runner_context']})
        report['runtime']['inference_completed_monotonic'] = time.monotonic()
        require(report['runtime']['inference_completed_monotonic']
                - report['runtime']['inference_started_monotonic'] <= BUDGETS['max_elapsed_seconds'],
                'liquid_aggregate_deadline')
        checkpoint(work / 'receipt.json', report)
        # A callback can receive JSON then reject a usage/normalization check.
        # The durable raw object remains evidence even though it was not returned.
        for row, durable in zip(run['records'], report['records'], strict=True):
            if row['status'] == 'error' and durable['raw_response'] is not None:
                row['raw_response'] = durable['raw_response']
            if row['status'] == 'error' and durable['error'] is not None:
                row['error'] = durable['error']
        run = validate_run(bundle, run)
        checkpoint(work / 'native-run.json', run, exclusive=True)
        report['status'] = 'completed' if run['valid_responses'] == budgets['max_requests'] else 'failed'
        report['valid_responses'] = run['valid_responses']
    except (ContractError, OSError, TimeoutError, ValueError, TypeError, subprocess.SubprocessError) as error:
        report['status'] = 'failed'
        report['failure_phase'] = report['phase']
        report['failure_kind'] = (str(error) if isinstance(error, (ContractError, prompts.PromptError))
                                  else type(error).__name__)
    finally:
        report['phase'] = 'cleanup'
        try:
            checkpoint(work / 'receipt.json', report)
        except (OSError, ContractError):
            report['status'] = 'failed'
            report['cleanup_checkpoint_failed'] = True
        try:
            report['server_cleanup'] = stop_server(server)
        except OSError:
            report['server_cleanup'] = {'status': 'failed', 'owned_group_gone': False,
                                        'listener_gone': None, 'reason': 'cleanup_observation_unavailable'}
        finally:
            if server_log is not None:
                server_log.close()
        if report['server_cleanup']['status'] not in ('passed', 'not_started'):
            report['status'] = 'failed'
        try:
            report['worker_terminal_memory'] = isolation.service_memory(
                report['service_unit'], work=work, expected_parent_netns=report['parent_netns'])
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            report['status'] = 'failed'
            report['worker_terminal_memory'] = {'verified': False, 'reason': 'terminal_observation_unavailable'}
        report['phase'] = 'worker_complete'
        checkpoint(work / 'receipt.json', report)
    return 0 if report['status'] == 'completed' else 1


def interrupted_run(bundle, report):
    """Reconstruct evidence only; never replay a request to fill an interrupted slot."""
    admission = report.get('admission')
    ready = type(admission) is dict
    if ready:
        validate_profile_admission(bundle, admission)
    run = run_bundle(bundle, execution_mode='preflight')
    run.update(execution_mode='live' if ready and report['native_request_attempts'] else 'preflight',
               admission=admission or {}, runtime=report.get('runtime', {}),
               attempted_requests=report['native_request_attempts'])
    valid = 0
    for index, (source, durable, row) in enumerate(zip(bundle['requests'], report['records'], run['records'], strict=True)):
        require(durable['case_id'] == source['case_id']
                and durable['request_sha256'] == source['request_sha256'], 'liquid_interrupted_rows')
        row['latency_ms'] = durable['latency_ms']
        row['raw_response'] = durable['raw_response']
        if ready and durable['status'] == 'response':
            normalized = normalize_native_response(source['request'], durable['raw_response'],
                                                    admission['tokenization']['records'][index])
            require(durable['normalized'] == normalized, 'liquid_interrupted_response')
            row.update(status='response', response=durable['raw_response'], normalized=normalized, error=None)
            valid += 1
        else:
            row['error'] = ('supervisor_interrupted_outcome_unknown'
                            if durable['status'] == 'in_progress_unknown_if_interrupted'
                            else durable.get('error') or 'not_attempted_after_supervisor_stop')
    run.update(valid_responses=valid, inference_executed=ready and valid > 0)
    run['provenance']['reconstructed_after_interruption'] = True
    return validate_run(bundle, run)


def finish(work, supervision):
    bundle = read_json(work / 'bundle.json')
    report = read_json(work / 'receipt.json')
    name, condition_path, digest, budgets = profile(bundle)
    require(hashlib.sha256(request_bytes(bundle)).hexdigest() == digest
            and report['bundle_sha256'] == digest, 'liquid_final_bundle_identity')
    if d03_bundle(bundle):
        condition, exact, files = d03_condition_and_bundle(work, prefix='input-')
        require(request_bytes(bundle) == request_bytes(exact)
                and report['condition_sha256'] == sha256(condition_path)
                and report['condition'] == condition
                and report['execution_condition'] == name
                and report['d03_inputs'] == d03_binding(files),
                'liquid_d03_final_binding')
    if not (work / 'native-run.json').exists():
        checkpoint(work / 'native-run.json', interrupted_run(bundle, report), exclusive=True)
    run = validate_run(bundle, read_json(work / 'native-run.json'))
    admission = report.get('admission')
    if admission is not None:
        validate_profile_admission(bundle, admission)
        if d03_bundle(bundle):
            require(admission.get('d03_inputs') == report['d03_inputs'], 'liquid_d03_admission_binding')
    expected_mode = 'live' if admission is not None and report['native_request_attempts'] else 'preflight'
    require(run['execution_mode'] == expected_mode, 'liquid_final_execution_mode')
    require(run.get('admission') == (report.get('admission') or {})
            and run.get('attempted_requests') == report['native_request_attempts'],
            'liquid_final_attempt_binding')
    valid = 0
    for index, (row, durable) in enumerate(zip(run['records'], report['records'], strict=True)):
        require(row['case_id'] == durable['case_id']
                and row['request_sha256'] == durable['request_sha256']
                and row['raw_response'] == durable['raw_response'], 'liquid_final_durable_row')
        require((row['status'] == 'response') == (durable['status'] == 'response'),
                'liquid_final_outcome_binding')
        if row['status'] == 'response':
            valid += 1
            normalized = normalize_native_response(bundle['requests'][index]['request'], row['raw_response'],
                                                    admission['tokenization']['records'][index])
            require(row['response'] == durable['raw_response']
                    and row['normalized'] == durable['normalized'] == normalized, 'liquid_final_response_binding')
    require(run.get('valid_responses') == valid, 'liquid_final_response_count')
    passed = (report['status'] == 'completed' and run['valid_responses'] == budgets['max_requests']
              and supervision.get('status') == 'passed')
    summary = {
        'evidence_kind': 'liquid_cpu_canary_summary', 'status': 'passed' if passed else 'failed',
        'qualification_status': 'unqualified', 'semantic_accuracy_evaluated': False,
        'planned_requests': budgets['max_requests'], 'planned_answers': budgets['max_answers'],
        'attempted_requests': run['attempted_requests'], 'valid_responses': run['valid_responses'],
        'validated_answers': sum(len(row['normalized']['answers']) for row in run['records']
                                 if row['status'] == 'response'),
        'actual_native_inference_observed': run['inference_executed'],
        'source_sha': report['runner_context']['checked_out_source_sha'],
        'condition_sha256': report['condition_sha256'], 'bundle_sha256': digest,
        'supervision_status': supervision.get('status'), 'stop_reason': supervision.get('stop_reason'),
    }
    if d03_bundle(bundle):
        summary.update(execution_condition=name, d03_inputs=report['d03_inputs'])
    checkpoint(work / 'summary.json', summary, exclusive=True)
    members = {}
    for path in sorted(work.iterdir()):
        if path.is_file() and path.suffix in ('.json', '.log', '.partial', '.tmp') and path.name != 'manifest.json':
            members[path.name] = {'bytes': path.stat().st_size, 'sha256': sha256(path)}
    checkpoint(work / 'manifest.json', {'evidence_kind': 'liquid_cpu_evidence_manifest', 'files': members},
               exclusive=True)
    return 0 if passed else 1


def acquire_verified_assets(work, report, condition):
    directory = work / 'assets'
    directory.mkdir()
    deadline = time.monotonic() + condition['asset_acquisition_seconds']
    report['phase'] = 'preparing'
    checkpoint(work / 'receipt.json', report)
    acquire_asset(condition['rights']['source_url'], directory / 'LICENSE', condition['rights'], deadline)
    model = acquire_asset(MODEL_URL, directory / frozen.RUNTIME_REFERENCE['model_asset']['filename'],
                          frozen.RUNTIME_REFERENCE['model_asset'], deadline)
    runtime = acquire_asset(RUNTIME_URL, directory / frozen.RUNTIME_REFERENCE['runtime_asset']['filename'],
                            frozen.RUNTIME_REFERENCE['runtime_asset'], deadline)
    binary, files = extract_runtime(directory / runtime['filename'], directory / 'runtime')
    assets = {'model': model, 'runtime_archive': runtime, 'binary': str(binary),
              'runtime_directory': str(directory / 'runtime'), 'runtime_files': files}
    checkpoint(work / 'assets.json', assets, exclusive=True)


def execute(work, *, d03_input=None):
    from training.decision_models import liquid_cpu_isolation as isolation

    if d03_input is None:
        condition, bundle = condition_and_bundle()
        files = None
    else:
        condition, bundle, files = d03_condition_and_bundle(d03_input)
    require(condition['execution_enabled'], 'liquid_execution_disabled')
    source = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    require(not subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT), 'liquid_dirty_checkout')
    context = github_context(read_json(Path(os.environ['GITHUB_EVENT_PATH'])), dict(os.environ), source,
                             d03=files is not None)
    work = work.resolve()
    runner_temp = Path(os.environ['RUNNER_TEMP']).resolve()
    prefix = 'liquid-d03-cpu-' if files is not None else 'liquid-cpu-'
    require(work.parent == runner_temp and work.name == prefix + context['run_id'], 'liquid_work_reservation')
    hardware = isolation.hardware_preflight(work.parent)
    require(hardware['passed'], 'liquid_hardware_headroom')
    report = reserve(work, condition, bundle, context, hardware, input_files=files)
    supervision = {'status': 'failed', 'stop_reason': 'preparation_failed', 'service_started': False}
    try:
        acquire_verified_assets(work, report, condition)
        hardware = isolation.hardware_preflight(work)
        require(hardware['passed'], 'liquid_hardware_headroom')
        report['hardware_preflight'] = hardware
        report['service_unit'] = 'liquid-canary-' + context['run_id'] + '.service'
        checkpoint(work / 'receipt.json', report)
        command = isolation.service_command(report['service_unit'], work, ROOT, Path(sys.executable), os.getuid())
        launch = subprocess.run(command, capture_output=True, timeout=20, check=False)
        # A launch error may occur after service creation; the monitor owns cleanup on every outcome.
        supervision = isolation.monitor_service(report['service_unit'], work)
        if launch.returncode != 0:
            supervision.update(status='failed', stop_reason='service_launch_failed')
            checkpoint(work / 'supervision.json', supervision)
    except (ContractError, OSError, TimeoutError, ValueError, TypeError, subprocess.SubprocessError) as error:
        if 'service_unit' in report:
            supervision = isolation.monitor_service(report['service_unit'], work)
        current = read_json(work / 'receipt.json')
        current.update(status='failed', failure_kind=str(error) if isinstance(error, ContractError) else type(error).__name__)
        checkpoint(work / 'receipt.json', current)
    if not (work / 'supervision.json').exists():
        checkpoint(work / 'supervision.json', supervision, exclusive=True)
    return finish(work, supervision)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', choices=('plan', 'run', 'worker'), default='plan')
    parser.add_argument('--work', type=Path)
    parser.add_argument('--d03-input', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'plan':
            require(args.work is None, 'liquid_plan_has_no_work_directory')
            print(json.dumps(d03_plan(args.d03_input) if args.d03_input else plan(), indent=2))
            return 0
        require(args.work is not None and args.work.is_absolute(), 'liquid_absolute_work_directory')
        if args.command == 'worker':
            require(args.d03_input is None, 'liquid_worker_reserved_input_only')
            return worker(args.work)
        return execute(args.work, d03_input=args.d03_input)
    except (ContractError, OSError, ValueError, KeyError) as error:
        reason = str(error) if isinstance(error, ContractError) else type(error).__name__
        print(json.dumps({'evidence_kind': 'liquid_cpu_execution_hold', 'reason': reason,
                          'qualification_status': 'unqualified',
                          'execution_observation': 'consult_durable_receipt_or_unknown'}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
