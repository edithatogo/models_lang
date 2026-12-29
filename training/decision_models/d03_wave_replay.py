"""Verify saved D03 wave receipts for the consumer; never score or run a model.

Profiles bind original GitHub archives. A failed worker or supervisor remains
failed even when diagnostic responses exist. Adding a run or evaluator requires
new observed identities and ordinary source review, never a floating revision.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import zipfile

from training.decision_models import d03_wave as wave
from training.decision_models import liquid_cpu_canary as cpu
from training.decision_models import liquid_issue_canary as frozen

MAX_ARCHIVE_BYTES = 8 * 1024**2
MAX_MEMBER_BYTES = 4 * 1024**2
MAX_EXPANDED_BYTES = 16 * 1024**2
COUNTS = {'base': 20, 'rubric': 20, 'pairs': 64, 'rank': 256}
LIQUID_MEMBERS = ('assets.json', 'manifest.json', 'metadata.json', 'receipt.json',
                  'server.log', 'supervision.json', 'tokenization.json', 'worker.log')
RANK_MEMBERS = ('assets.json', 'receipt.json', 'supervision.json', 'tokenization.json', 'worker.log')
PROFILES = {
    'd03-wave-52524294766-v1': {
        'run_id': '52524294766', 'source': '8d3661f98bd821644538a2691ce97b222ee51e01', 'attempt': 1,
        'archives': {
            'base': {'artifact_id': 18146685573, 'bytes': 40513,
                     'sha256': 'a610fd9b0b38fbb7eba8cf9995d64741b29ccf7e3b12bd5fa41d17bd482d5baa',
                     'members': ['d03-wave-base-52524294766/' + name for name in LIQUID_MEMBERS]},
            'rubric': {'artifact_id': 18145439739, 'bytes': 46064,
                       'sha256': '72ef32605c52dbb907678612a4ca4f140256629bad6e0a76e2e5a9680453e5e5',
                       'members': ['d03-wave-rubric-52524294766/' + name for name in LIQUID_MEMBERS]},
            'pairs': {'artifact_id': 18146308153, 'bytes': 85163,
                      'sha256': 'd2ff5f2670334e066e4abc26ab83441243c3a5609420a724047801610c949b8d',
                      'members': (['d03-wave-pairs-52524294766/' + name for name in LIQUID_MEMBERS]
                                  + ['d03-wave-rank-52524294766/' + name for name in RANK_MEMBERS])},
        },
    },
    "d03-wave-52534037656-v1": {
        "run_id": "52534037656",
        "source": "13bf4bf3c01f5048d6af091e31e5ce62c699196a",
        "attempt": 1,
        "archives": {
            "base": {
                "artifact_id": 18151687470,
                "bytes": 40513,
                "sha256": "c3ad920e81d0dcf21583db224f07fe571f2252e82c06e1140979ea3e79c720a5",
                "members": [
                    "d03-wave-base-52534037656/assets.json",
                    "d03-wave-base-52534037656/manifest.json",
                    "d03-wave-base-52534037656/metadata.json",
                    "d03-wave-base-52534037656/receipt.json",
                    "d03-wave-base-52534037656/server.log",
                    "d03-wave-base-52534037656/supervision.json",
                    "d03-wave-base-52534037656/tokenization.json",
                    "d03-wave-base-52534037656/worker.log"
                ]
            },
            "rubric": {
                "artifact_id": 18151587972,
                "bytes": 44878,
                "sha256": "dba8635840ebd5439c5bdb04ac581b0b1cefd103a77f506f76e72474c3f86033",
                "members": [
                    "d03-wave-rubric-52534037656/assets.json",
                    "d03-wave-rubric-52534037656/metadata.json",
                    "d03-wave-rubric-52534037656/receipt.json",
                    "d03-wave-rubric-52534037656/server.log",
                    "d03-wave-rubric-52534037656/supervision.json",
                    "d03-wave-rubric-52534037656/tokenization.json",
                    "d03-wave-rubric-52534037656/worker.log"
                ]
            },
            "pairs": {
                "artifact_id": 18152132270,
                "bytes": 85982,
                "sha256": "5a1a72e8a161050dffc247edc3b2610da2a2e86983a9a14436d82f6005fa36c5",
                "members": [
                    "d03-wave-pairs-52534037656/assets.json",
                    "d03-wave-pairs-52534037656/manifest.json",
                    "d03-wave-pairs-52534037656/metadata.json",
                    "d03-wave-pairs-52534037656/receipt.json",
                    "d03-wave-pairs-52534037656/server.log",
                    "d03-wave-pairs-52534037656/supervision.json",
                    "d03-wave-pairs-52534037656/tokenization.json",
                    "d03-wave-pairs-52534037656/worker.log",
                    "d03-wave-rank-52534037656/assets.json",
                    "d03-wave-rank-52534037656/receipt.json",
                    "d03-wave-rank-52534037656/supervision.json",
                    "d03-wave-rank-52534037656/tokenization.json",
                    "d03-wave-rank-52534037656/worker.log"
                ]
            }
        }
    },
    "d03-wave-52557266059-v1": {
        "run_id": "52557266059",
        "source": "35af8227bc62824fd2170e3965dbfaaa98e7fe7c",
        "attempt": 1,
        "archives": {
            "base": {
                "artifact_id": 18161565296,
                "bytes": 40550,
                "sha256": "19d82ded86301f09c009179b9200cd3839dcb5589ee18ed18c609e6987c50996",
                "members": [
                    "d03-wave-base-52557266059/assets.json",
                    "d03-wave-base-52557266059/manifest.json",
                    "d03-wave-base-52557266059/metadata.json",
                    "d03-wave-base-52557266059/receipt.json",
                    "d03-wave-base-52557266059/server.log",
                    "d03-wave-base-52557266059/supervision.json",
                    "d03-wave-base-52557266059/tokenization.json",
                    "d03-wave-base-52557266059/worker.log"
                ]
            },
            "rubric": {
                "artifact_id": 18158479251,
                "bytes": 45998,
                "sha256": "58f1a3e7ec396c1c10a08eafac5e450a7200b189283a3640ec336fe91f648d6d",
                "members": [
                    "d03-wave-rubric-52557266059/assets.json",
                    "d03-wave-rubric-52557266059/manifest.json",
                    "d03-wave-rubric-52557266059/metadata.json",
                    "d03-wave-rubric-52557266059/receipt.json",
                    "d03-wave-rubric-52557266059/server.log",
                    "d03-wave-rubric-52557266059/supervision.json",
                    "d03-wave-rubric-52557266059/tokenization.json",
                    "d03-wave-rubric-52557266059/worker.log"
                ]
            },
            "pairs": {
                "artifact_id": 18159423644,
                "bytes": 86338,
                "sha256": "bdd83b8b66384fa73f969e6c320accefbe4b458e25dcf3b08d47525d3abd7201",
                "members": [
                    "d03-wave-pairs-52557266059/assets.json",
                    "d03-wave-pairs-52557266059/manifest.json",
                    "d03-wave-pairs-52557266059/metadata.json",
                    "d03-wave-pairs-52557266059/receipt.json",
                    "d03-wave-pairs-52557266059/server.log",
                    "d03-wave-pairs-52557266059/supervision.json",
                    "d03-wave-pairs-52557266059/tokenization.json",
                    "d03-wave-pairs-52557266059/worker.log",
                    "d03-wave-rank-52557266059/assets.json",
                    "d03-wave-rank-52557266059/manifest.json",
                    "d03-wave-rank-52557266059/receipt.json",
                    "d03-wave-rank-52557266059/supervision.json",
                    "d03-wave-rank-52557266059/tokenization.json",
                    "d03-wave-rank-52557266059/worker.log"
                ]
            }
        }
    },
}
# Protected receiving observed in RS PR785; the compiler pin stays separate.
# Required keys: revision, tree, script_sha256. An empty pin disables analysis.
EVALUATOR = {
    "revision": "a9eed3f1590bfe5a2cfa764921a13e310c1ba869",
    "tree": "1ad40762b231f25a52ed107e6358770a4d950918",
    "script_sha256": "7d3846430ab3050c64ce6bce7e937b8a94d6f5d4932714ef601eb5a44deca040"
}
ROW_STATUSES = {'validated', 'attempted', 'not_attempted', 'missing', 'invalid',
                'unavailable', 'refused', 'failed'}


def need(value, reason):
    if not value:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    # Native request hashes bind insertion order, including questions/options.
    return json.dumps(value, sort_keys=False, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode() + b'\n'


def number(value, lower=0, upper=float('inf')):
    return type(value) in (int, float) and math.isfinite(value) and lower < value <= upper


def verified_archive(path, binding):
    path = Path(path)
    need(type(binding['bytes']) is int and 0 < binding['bytes'] <= MAX_ARCHIVE_BYTES
         and path.is_file() and not path.is_symlink() and path.stat().st_size == binding['bytes'],
         'archive_identity')
    with path.open('rb') as stream:
        raw = stream.read(binding['bytes'] + 1)
    need(len(raw) == binding['bytes'] and digest(raw) == binding['sha256'], 'archive_identity')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        need(len(infos) == len(binding['members']) == len(set(binding['members']))
             and {row.filename for row in infos} == set(binding['members']),
             'archive_inventory')
        need(sum(row.file_size for row in infos) <= MAX_EXPANDED_BYTES, 'archive_expansion')
        for row in infos:
            name = PurePosixPath(row.filename)
            need(not name.is_absolute() and '..' not in name.parts and '\\' not in row.filename
                 and len(name.parts) == 2 and not row.is_dir()
                 and not stat.S_ISLNK(row.external_attr >> 16)
                 and 0 <= row.file_size <= MAX_MEMBER_BYTES, 'archive_member')
        return {row.filename: archive.read(row) for row in infos}


def verify_manifest(files):
    manifest = json.loads(files['manifest.json'])
    names = {name for name in files if name.endswith('.json') and name != 'manifest.json'}
    need(set(manifest) == {'files'} and set(manifest['files']) == names, 'manifest_inventory')
    need(all(manifest['files'][name] == digest(files[name]) for name in names), 'member_identity')


def saved_rows(part, plans, records):
    """Keep every planned slot and raw observation; this performs no scoring."""
    need(type(records) is list, 'records')
    key = lambda row: (row.get('panel'), row.get('id'))
    planned = {key(row): row for row in plans}
    need(len(planned) == len(plans), 'duplicate_plan')
    observed = {}
    for row in records:
        need(type(row) is dict and key(row) in planned and key(row) not in observed, 'record_identity')
        expected = {k: v for k, v in planned[key(row)].items() if k not in ('request', 'body')}
        need(all(row.get(k) == v for k, v in expected.items()) and row.get('status') in ROW_STATUSES,
             'record_identity')
        elapsed = row.get('elapsed_seconds')
        need(elapsed is None or number(elapsed, upper=60), 'record_time')
        if row['status'] == 'validated':
            need(number(elapsed, upper=60), 'record_time')
            if part == 'rank':
                wave.verify_logits(row)
            else:
                need(type(row.get('raw_response')) is dict, 'record_response')
        observed[key(row)] = row
    result = []
    for plan in plans:
        raw = observed.get(key(plan), {'status': 'missing'})
        fields = ('yes_logit', 'no_logit', 'score') if part == 'rank' else ('raw_response',)
        result.append({**plan, 'status': raw['status'], 'elapsed_seconds': raw.get('elapsed_seconds'),
                       **{field: raw.get(field) for field in fields}})
    return result


def verify_terminal(receipt, supervision):
    need(receipt['status'] == 'completed' and receipt['phase'] == 'worker_complete'
         and supervision['status'] == 'passed' and supervision['cleanup_confirmed'] is True
         and supervision['unit'] == receipt['service_unit'], 'terminal_completion')
    clock = receipt['runtime']
    need(clock['load_started_monotonic'] is None and clock['active_request_started_monotonic'] is None
         and all(number(clock[k]) for k in ('worker_started_monotonic', 'inference_started_monotonic',
                                            'inference_completed_monotonic'))
         and clock['worker_started_monotonic'] <= clock['inference_started_monotonic']
         and number(clock['inference_completed_monotonic'] - clock['inference_started_monotonic'], upper=480),
         'terminal_clocks')
    values, memory = supervision['before_stop_properties'], supervision['terminal_memory']
    need(all(values.get(k) == v for k, v in {'ExecMainStatus': '0', 'ExecMainCode': '1',
             'Result': 'success', 'MainPID': '0', 'ControlPID': '0'}.items()), 'terminal_exit')
    exit_time = int(values['ExecMainExitTimestampMonotonic']) / 1_000_000
    service_start = int(values['ExecMainStartTimestampMonotonic']) / 1_000_000
    need(clock['inference_completed_monotonic'] <= exit_time
         and 0 < service_start <= clock['worker_started_monotonic']
         and number(exit_time - service_start, upper=640), 'terminal_exit_time')
    snapshot = receipt['worker_terminal_memory']
    need(snapshot == memory['worker_snapshot'] and snapshot['verified'] is True
         and type(snapshot['main_pid']) is int and snapshot['main_pid'] > 0
         and str(snapshot['main_pid']) == snapshot['properties']['MainPID'] == values['ExecMainPID']
         and snapshot['properties']['InvocationID'] == values['InvocationID']
             == supervision['initial_properties']['InvocationID']
         and snapshot['properties']['ExecMainStartTimestampMonotonic'] == values['ExecMainStartTimestampMonotonic']
         and snapshot['control_group'] == '/system.slice/' + receipt['service_unit']
         and snapshot['parent_netns'] == receipt['parent_netns']
         and number(snapshot['observed_monotonic'])
         and clock['inference_completed_monotonic'] <= snapshot['observed_monotonic'] <= exit_time,
         'terminal_snapshot')
    need(supervision['cleanup']['confirmed'] is True
         and number(supervision['cleanup']['elapsed_seconds'], upper=20), 'terminal_cleanup')
    need(memory['verified'] is True and type(memory['memory_peak_bytes']) is int
         and number(memory['memory_peak_bytes'], upper=6 * 1024**3)
         and all(type(memory['memory_events'][k]) is int and memory['memory_events'][k] == 0
                 for k in ('oom', 'oom_kill')), 'terminal_memory')
    for key in ('observed_peak_rss_bytes', 'observed_cgroup_peak_bytes'):
        need(type(supervision.get(key)) is int and number(supervision[key], upper=6 * 1024**3),
             'terminal_resource_measurement')


def compiler():
    """Import only the exact received compiler, never a model or scoring entry point."""
    need(wave.checkout(wave.CONSUMER, 'HEAD') == wave.REVISION
         and wave.checkout(wave.CONSUMER, 'HEAD^{tree}') == wave.TREE, 'compiler_revision')
    need(not subprocess.check_output(['git', '-C', str(wave.CONSUMER), 'status', '--porcelain',
                                      '--untracked-files=all']), 'compiler_dirty')
    plans = wave.plans()
    for name, rows in plans.items():
        wave.verify_plan(name, rows)
    need({name: len(rows) for name, rows in plans.items()} == COUNTS, 'planned_denominator')
    import issue_reranker_canary as canary
    need(Path(canary.__file__).resolve().is_relative_to(wave.CONSUMER.resolve()), 'compiler_import')
    condition, inputs, _ = canary.load_inputs()
    return {'plans': plans, 'rank_manifest': inputs['asset_manifest'],
            'rank_runtime': condition['runtime_condition']}


def verify_identity(part, receipt, files, compiled):
    assets = json.loads(files['assets.json'])
    if part == 'rank':
        manifest, runtime = compiled['rank_manifest'], compiled['rank_runtime']
        need(receipt['model'] == {k: manifest[k] for k in ('model_id', 'revision')}, 'rank_model')
        observed, install = receipt['runtime_condition'], receipt['install']
        need(all(observed.get(k) == v for k, v in runtime.items())
             and observed['observed_packages'] == runtime['packages'] and install['verified'] is True
             and all(install[k] == runtime[k] for k in ('python_version', 'packages', 'lock_sha256')),
             'rank_runtime')
        verification = receipt['asset_verification']
        need(assets['verified'] is True and assets['status'] == 'passed'
             and assets['asset_verification'] == verification
             and verification['model_bytes_verified'] is True and verification['metadata_bytes_verified'] is True
             and verification['verified_assets'] == {name: {k: row[k] for k in ('bytes', 'sha256')}
                                                     for name, row in manifest['assets'].items()}, 'rank_assets')
    else:
        need(receipt['model'] == wave.IDENTITY, 'liquid_model')
        for key, reference in (('model', 'model_asset'), ('runtime_archive', 'runtime_asset')):
            need(assets[key] == {**frozen.RUNTIME_REFERENCE[reference], 'verified': True}, 'liquid_assets')
        metadata = json.loads(files['metadata.json'])
        need(all(metadata[k] is True for k in ('model_asset_verified', 'metadata_admitted', 'metadata_read_complete'))
             and metadata['model_sha256'] == assets['model']['sha256'], 'liquid_metadata')
        need(receipt['dependencies']['archive_members_verified'] is True
             and receipt['executable']['archive_member_verified'] is True
             and receipt['executable']['process_executable_verified'] is True, 'liquid_runtime')
        binary = PurePosixPath(assets['binary']).relative_to(PurePosixPath(assets['runtime_directory'])).as_posix()
        need(assets['runtime_files'][binary] == {k: receipt['executable'][k] for k in ('bytes', 'sha256')}
             and receipt['server_arguments'] == list(cpu.SERVER_ARGUMENTS)
             and receipt['renderer_sha256'] == digest(Path(wave.prompts.__file__).read_bytes()),
             'liquid_runtime_binding')


def _write(root, name, raw):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)


def _part(part, files, plans, compiled, profile, original_root):
    result = {'status': 'missing', 'execution_verified': False, 'receipt_sha256': None,
              'resources': {}, 'records': saved_rows(part, plans, [])}
    if not files:
        return result, 'archive_unavailable'
    error = None
    try:
        receipt, supervision = (json.loads(files[name]) for name in ('receipt.json', 'supervision.json'))
        need(type(receipt) is dict and type(supervision) is dict, 'receipt_object')
        result['receipt_sha256'] = digest(files['receipt.json'])
        result['resources'] = {k: receipt[k] for k in ('runtime', 'hardware', 'model', 'runtime_condition',
                                'install', 'server_cleanup', 'limits') if k in receipt}
        result['resources']['supervision'] = supervision
        context = {'run_id': profile['run_id'], 'source': profile['source'], 'consumer': wave.REVISION,
                   'attempt': profile['attempt'], 'maximum_spend_usd': 0,
                   'workflow': wave.EXPECTED['GITHUB_WORKFLOW_REF']}
        need(receipt['context'] == context and receipt['part'] == part and receipt['condition'] == wave.CONDITION
             and receipt['plan_sha256'] == wave.PLAN_HASHES[part] and receipt['planned_calls'] == len(plans)
             and receipt['service_unit'] == 'liquid-wave-' + part + '-' + profile['run_id'] + '.service'
             and receipt['qualification_status'] == 'unqualified' and receipt['write_authorized'] is False,
             'receipt_binding')
        result['records'] = saved_rows(part, plans, receipt['records'])
        verify_identity(part, receipt, files, compiled)
        tokens = json.loads(files['tokenization.json'])['records']
        need(len(tokens) == len(plans), 'token_denominator')
        for index, (plan, row, token) in enumerate(zip(plans, result['records'], tokens, strict=True)):
            if part == 'rank':
                manifest = compiled['rank_manifest']
                text = manifest['prompt']['prefix'] + plan['body'] + manifest['prompt']['suffix']
                need(token['number'] == index + 1 and type(token['input_tokens']) is int
                     and 0 < token['input_tokens'] <= 2048 and token['prompt_digest'] == digest(text.encode()),
                     'rank_token_binding')
            else:
                need(token['request_sha256'] == plan['request_sha256'] and token['case_id'] == str(index)
                     and [q['name'] for q in token['questions']] == list(plan['request']['questions'])
                     and sum(q['token_count'] for q in token['questions']) == token['complete_input_tokens']
                     and 0 < token['complete_input_tokens'] <= 8192, 'liquid_token_binding')
                if row['status'] == 'validated':
                    cpu.normalize_native_response(plan['request'], row['raw_response'], token)
        if 'manifest.json' in files:
            verify_manifest(files)
        if receipt['status'] != 'completed' or supervision['status'] != 'passed':
            result['status'] = 'failed'
            error = 'original_execution_failed'
        else:
            if part != 'rank':
                cleanup = receipt.get('server_cleanup')
                need(type(cleanup) is dict and cleanup.get('status') == 'passed', 'liquid_cleanup')
            need('manifest.json' in files, 'successful_manifest_missing')
            verify_terminal(receipt, supervision)
            # Reuse the producer's existing receiving interface; no task scoring.
            wave.received(original_root, part, context)
            result.update(status='passed', execution_verified=True)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as failure:
        result.update(status='invalid', execution_verified=False)
        error = str(failure) if type(failure) is ValueError else type(failure).__name__
    return result, error


def prepare(archives, output, profile_name):
    need(profile_name in PROFILES, 'unreviewed_profile')
    profile = PROFILES[profile_name]
    compiled = compiler()
    output, archives = Path(output), Path(archives)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    imported, all_files = {}, {}
    for name, binding in profile['archives'].items():
        path = archives / (name + '.zip')
        imported[name] = {'expected': binding, 'status': 'missing', 'members': {}}
        if not path.exists():
            continue
        try:
            files = verified_archive(path, binding)
            with path.open('rb') as stream:
                raw = stream.read(binding['bytes'] + 1)
            need(len(raw) == binding['bytes'] and digest(raw) == binding['sha256'], 'archive_changed')
            _write(output, 'archives/' + name + '.zip', raw)
            for filename, raw in files.items():
                _write(output, 'original/' + filename, raw)
                imported[name]['members'][filename] = {'bytes': len(raw), 'sha256': digest(raw)}
            all_files.update(files)
            imported[name]['status'] = 'verified'
        except (ValueError, OSError, zipfile.BadZipFile) as failure:
            imported[name].update(status='invalid', reason=type(failure).__name__)
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_ARCHIVE_BYTES:
                with path.open('rb') as stream:
                    raw = stream.read(MAX_ARCHIVE_BYTES + 1)
                if len(raw) <= MAX_ARCHIVE_BYTES:
                    _write(output, 'archives/' + name + '-unverified.zip', raw)
                    imported[name]['unverified_bytes'] = {'bytes': len(raw), 'sha256': digest(raw)}
    parts, diagnostics = {}, {}
    for part, plans in compiled['plans'].items():
        prefix = 'd03-wave-' + part + '-' + profile['run_id'] + '/'
        files = {name[len(prefix):]: raw for name, raw in all_files.items() if name.startswith(prefix)}
        parts[part], diagnostics[part] = _part(part, files, plans, compiled, profile, output / 'original' / prefix)
        archive = 'pairs' if part == 'rank' else part
        if imported[archive]['status'] == 'invalid':
            parts[part]['status'] = 'invalid'
            diagnostics[part] = 'archive_invalid'
    if parts['rank']['receipt_sha256'] is not None:
        rank = json.loads(all_files['d03-wave-rank-' + profile['run_id'] + '/receipt.json'])
        if rank.get('decision_receipt_sha256') != parts['pairs']['receipt_sha256']:
            parts['rank'].update(status='invalid', execution_verified=False)
            diagnostics['rank'] = 'matched_decision_receipt'
    imports = {'schema_version': 1, 'profile': profile_name, 'archives': imported, 'parts': diagnostics,
               'new_model_calls': 0, 'task_scores_computed': False, 'qualification_status': 'unqualified'}
    envelope = {'schema_version': 1, 'evidence_kind': 'd03_prompt_wave_saved_observations',
                'scope': 'synthetic_development', 'source': {'repository': 'edithatogo/models_lang',
                    'revision': profile['source'], 'run_id': profile['run_id'], 'attempt': profile['attempt'],
                    'consumer_revision': wave.REVISION}, 'plan_sha256': dict(wave.PLAN_HASHES),
                'imports': imports, 'parts': parts}
    _write(output, 'saved-wave.json', encode(envelope))
    _write(output, 'import-receipt.json', encode(imports))
    return envelope


def evaluator_pin():
    if EVALUATOR is None:
        return {'ready': False, 'reason': 'consumer_evaluator_not_received'}
    need(set(EVALUATOR) == {'revision', 'tree', 'script_sha256'}
         and all(re.fullmatch('[0-9a-f]{' + str(size) + '}', EVALUATOR[key])
                 for key, size in [('revision', 40), ('tree', 40), ('script_sha256', 64)]), 'evaluator_pin')
    return {'ready': True, **EVALUATOR}


def verify_evaluator(path):
    pin = evaluator_pin()
    need(pin['ready'], 'consumer_evaluator_not_received')
    need(wave.checkout(path, 'HEAD') == pin['revision'] and wave.checkout(path, 'HEAD^{tree}') == pin['tree']
         and digest((Path(path) / 'scripts/issue_prompt_panel_evaluation.py').read_bytes()) == pin['script_sha256'],
         'evaluator_identity')
    need(not subprocess.check_output(['git', '-C', str(path), 'status', '--porcelain',
                                     '--untracked-files=all']), 'evaluator_dirty')
    return pin


def receive_evaluation(output):
    """Receive the untouched hosted consumer wrapper through the existing intake."""
    from models_lang_decisions import consumer_evaluation as intake

    pin = evaluator_pin()
    need(pin['ready'], 'consumer_evaluator_not_received')
    consumer = {'repository': 'edithatogo/repository-standards', 'revision': pin['revision'],
                'tree': pin['tree'], 'evaluator_path': 'scripts/issue_prompt_panel_evaluation.py',
                'evaluator_sha256': pin['script_sha256']}
    need(intake.WAVE_CONSUMER == consumer, 'intake_evaluator_identity')
    output = Path(output).resolve()
    wrapper = output / 'consumer-wrapper.json'
    projection = output / 'raw-evaluation.json'
    need(wrapper.is_file() and not wrapper.is_symlink()
         and 0 < wrapper.stat().st_size <= intake.MAX_REPORT_BYTES
         and projection.is_file() and not projection.is_symlink(), 'consumer_outputs_required')
    with wrapper.open('rb') as stream:
        raw = stream.read(intake.MAX_REPORT_BYTES + 1)
    need(0 < len(raw) <= intake.MAX_REPORT_BYTES, 'consumer_report_bound')
    envelope = {'schema_version': 1, 'profile': intake.WAVE_PROFILE, 'consumer': consumer,
                'report': {'path': wrapper.name, 'sha256': digest(raw)}}
    name = 'consumer-evaluation-intake.json'
    _write(output, name, encode(envelope))
    receipt = intake.load_intake(output, output / name)
    _write(output, 'intake-receipt.json', encode(receipt))
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'profile', 'evaluator-pin', 'verify-evaluator',
                                          'receive-evaluation'))
    parser.add_argument('--profile', default='d03-wave-52524294766-v1')
    parser.add_argument('--archives', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--consumer', type=Path)
    args = parser.parse_args(argv)
    if args.action == 'prepare':
        need(args.archives is not None and args.output is not None, 'paths_required')
        envelope = prepare(args.archives, args.output, args.profile)
        result = {'profile': args.profile, 'parts': {k: v['status'] for k, v in envelope['parts'].items()},
                  'planned_slots': sum(len(v['records']) for v in envelope['parts'].values()), 'new_model_calls': 0}
    elif args.action == 'profile':
        need(args.profile in PROFILES, 'unreviewed_profile')
        result = PROFILES[args.profile]
    elif args.action == 'verify-evaluator':
        need(args.consumer is not None, 'consumer_required')
        result = verify_evaluator(args.consumer)
    elif args.action == 'receive-evaluation':
        need(args.output is not None, 'output_required')
        receipt = receive_evaluation(args.output)
        result = {key: receipt[key] for key in ('profile', 'status', 'report_sha256', 'qualification_admitted')}
    else:
        result = evaluator_pin()
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
