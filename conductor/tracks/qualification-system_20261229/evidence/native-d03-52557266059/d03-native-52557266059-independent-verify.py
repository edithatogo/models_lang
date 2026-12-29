"""Read-only transport, identity and resource review; no evaluation or inference."""
from pathlib import Path, PurePosixPath
from collections import Counter
import ast
import hashlib
import json
import math
import subprocess
import zipfile

ROOT = Path('/workspace/scratch/d0fb80ffd22f')
SOURCE = '35af8227bc62824fd2170e3965dbfaaa98e7fe7c'
RUN = '52557266059'
CANDIDATE = ROOT / 'native-receiving-candidate'
EVIDENCE = ROOT / 'evidence' / ('d03-native-' + RUN)
ARCHIVED = CANDIDATE / 'conductor/tracks/qualification-system_20261229/evidence' / ('native-d03-' + RUN)
CONSUMER = ROOT / 'agent-reports/d03-native-52557266059-consumer-source'
COUNTS = {'base': 20, 'rubric': 20, 'pairs': 64, 'rank': 256}
PLANS = {
    'base': '57697a0f925bc57ef3bb0ddf03c09c60d02fb6730c84d3c6932b705c1f418338',
    'rubric': '5bd62f7271fa86d8c16dca77e33f51c996ec4f8476ea2d5188527ac8f322e79e',
    'pairs': '6ea68d62a73b8abf487eba829db5d5f74290a2aaca606cdd340b2e9aa4240e2c',
    'rank': '06dc40142505824488bc5d566336d2bfa2e01798b69ed0bd22bdf7e50df541b3',
}
sha = lambda raw: hashlib.sha256(raw).hexdigest()
wire = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
load = lambda path: json.loads(path.read_bytes())
git = lambda name: subprocess.check_output(['git', 'show', SOURCE + ':' + name], cwd=CANDIDATE)

api = load(ROOT / 'agent-reports/d03-native-52557266059-independent-api.json')
run = api['run']
assert str(run['id']) == RUN and run['head_sha'] == SOURCE and run['run_attempt'] == 1
assert run['event'] == 'workflow_dispatch' and run['head_branch'] == 'main'
assert run['path'] == '.github/workflows/d03-paired-development.yml'
assert run['status'] == 'completed' and run['conclusion'] == 'success'
assert all(j['conclusion'] == 'success' for j in api['jobs']['jobs'])
api_artifacts = {a['id']: a for a in api['artifacts']['artifacts']}
receiving = load(EVIDENCE / 'artifact-receiving.json')
assert (EVIDENCE / 'artifact-receiving.json').read_bytes() == (ARCHIVED / 'artifact-receiving.json').read_bytes()
archive_rows, member_rows, members = [], [], {}
for row in receiving:
    artifact = row['artifact']
    live = api_artifacts[artifact['id']]
    assert all(artifact[k] == live[k] for k in ('id', 'name', 'size_in_bytes', 'digest', 'workflow_run'))
    assert artifact['workflow_run']['head_sha'] == SOURCE and str(artifact['workflow_run']['id']) == RUN
    path = EVIDENCE / row['local_file']
    raw = path.read_bytes()
    assert len(raw) == artifact['size_in_bytes'] and 'sha256:' + sha(raw) == artifact['digest']
    assert raw == (ARCHIVED / path.name).read_bytes()
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)) and set(names) == set(row['members'])
        for name in names:
            member = archive.read(name)
            assert member == (EVIDENCE / 'original' / name).read_bytes()
            assert name not in members
            members[name] = member
            member_rows.append({'path': name, 'bytes': len(member), 'sha256': sha(member)})
    archive_rows.append({'name': artifact['name'], 'artifact_id': artifact['id'], 'bytes': len(raw),
                         'sha256': sha(raw), 'members': names})
assert len(members) == 30

# An existing hosted export contains the complete frozen request plans. Only its
# plan fields are read; no old or new response is scored or normalised here.
prior_path = ROOT / 'evidence/d03-hosted-replays-20261229/52557143264/d03-wave-replay/saved-wave.json'
prior = load(prior_path)
assert prior['source']['consumer_revision'] == '6df7e32428b66b90773524cce719e18b259fc566'
assert prior['plan_sha256'] == PLANS
added = {'status', 'elapsed_seconds', 'raw_response', 'yes_logit', 'no_logit', 'score'}
plans = {part: [{k: v for k, v in row.items() if k not in added}
                for row in prior['parts'][part]['records']] for part in COUNTS}
for part, rows in plans.items():
    assert sha(wire({'rows': rows})) == PLANS[part] and len(rows) == COUNTS[part]

condition_raw = (CONSUMER / 'profiles/qwen-reranker-cpu-condition.json').read_bytes()
condition = json.loads(condition_raw)
manifest_raw = (CONSUMER / condition['asset_manifest']['path']).read_bytes()
manifest = json.loads(manifest_raw)
lock_raw = (CONSUMER / condition['runtime_lock']['path']).read_bytes()
lock = json.loads(lock_raw)
assert sha(manifest_raw) == condition['asset_manifest']['sha256']
assert sha(lock_raw) == condition['runtime_lock']['sha256'] == condition['runtime_condition']['lock_sha256']
assert {w['name']: w['version'] for w in lock['wheels']} == condition['runtime_condition']['packages']
assets_expected = {k: {x: v[x] for x in ('bytes', 'sha256')} for k, v in manifest['assets'].items()}

pilot_raw = (CANDIDATE / 'catalog/datasets/d03-multicandidate-development-20261229/source/inputs.json').read_bytes()
assert sha(pilot_raw) == 'a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2'
pilot = json.loads(pilot_raw)
pair_ids = []
for family in pilot['families']:
    assert len(family['candidates']) == 4
    for item in family['candidates']:
        pair_ids.append((item['candidate_id'], sha(wire({'query': family['query'],
                            'document': {k: item[k] for k in ('title', 'body')}}))))
assert len(pilot['families']) == 16 and len(set(pair_ids)) == 64
assert [(r['id'], r['pair_sha256']) for r in plans['pairs']] == pair_ids
assert Counter(r['panel'] for r in plans['rank']) == {k: 64 for k in ('R00', 'R01', 'R02', 'R03')}
assert [(r['id'], r['pair_sha256']) for r in plans['rank'] if r['panel'] == 'R00'] == pair_ids

liquid_model = {'model_id': 'LiquidAI/d1-2B-GGUF', 'model_alias': 'liquid-d1-q4-research',
    'checkpoint_revision': '4a181094d1b6addfaa3a0956f78e7ab2aa406a0c',
    'runtime_sha256': '2cb90b1a03c9d644dbc82e3503816fb9c5a611d0e965f2f5c77686a72a080fa2',
    'score_semantics': 'liquid_lfm3_median'}
liquid_assets = {
    'model': {'filename': 'd1-2B-Q4_0.gguf', 'bytes': 1049617728,
        'sha256': 'ba3f4f437746636dfd51e3b68d5a7858b56de44b54299a189f91c246db0a08ea', 'verified': True},
    'runtime_archive': {'filename': 'llama-b11960-bin-ubuntu-x64.tar.gz', 'bytes': 22686210,
        'sha256': '31cc3a6bc638ac6c48dc4b1b74888f1eaadf3d14227c1e5f67daf9a49541d97a', 'verified': True}}
rights = json.loads(git('training/decision_models/liquid_d03_condition.json'))['rights']
renderer_sha = sha(git('training/decision_models/liquid_prompt_tokens.py'))

parts = {}
for part, count in COUNTS.items():
    prefix = f'd03-wave-{part}-{RUN}/'
    raw = lambda name: members[prefix + name]
    receipt, supervision, tokens, assets = [json.loads(raw(name)) for name in
        ('receipt.json', 'supervision.json', 'tokenization.json', 'assets.json')]
    files = json.loads(raw('manifest.json'))['files']
    assert set(files) == ({'receipt.json', 'supervision.json', 'assets.json', 'tokenization.json'} |
                          ({'metadata.json'} if part != 'rank' else set()))
    assert all(sha(raw(name)) == digest for name, digest in files.items())
    assert receipt['condition'] == 'd03-synthetic-paired-cpu-v1' and receipt['part'] == part
    assert receipt['plan_sha256'] == PLANS[part] and receipt['purpose'] == 'synthetic_paired_development'
    assert receipt['context'] == {'run_id': RUN, 'source': SOURCE,
        'consumer': '6df7e32428b66b90773524cce719e18b259fc566', 'attempt': 1, 'maximum_spend_usd': 0,
        'workflow': 'edithatogo/models_lang/.github/workflows/d03-paired-development.yml@refs/heads/main'}
    assert receipt['planned_calls'] == len(receipt['records']) == len(tokens['records']) == count
    assert receipt['qualification_status'] == 'unqualified' and receipt['write_authorized'] is False
    assert receipt['status'] == 'completed' and receipt['phase'] == 'worker_complete'
    assert Counter(r['status'] for r in receipt['records']) == {'validated': count}
    assert receipt['limits'] == {'aggregate_seconds': 480, 'per_call_seconds': 60, 'load_seconds': 120,
                                 'memory_bytes': 6 * 1024**3, 'max_tokens': 2048 if part == 'rank' else 8192}
    for index, (plan, record, token) in enumerate(zip(plans[part], receipt['records'], tokens['records'], strict=True)):
        assert all(record[k] == v for k, v in plan.items() if k not in ('request', 'body'))
        assert math.isfinite(record['elapsed_seconds']) and 0 < record['elapsed_seconds'] <= 60
        if part == 'rank':
            prompt = manifest['prompt']['prefix'] + plan['body'] + manifest['prompt']['suffix']
            assert token['number'] == index + 1 and token['prompt_digest'] == sha(prompt.encode())
            assert 0 < token['input_tokens'] <= 2048
            assert token['input_tokens'] == sum(token[k] for k in ('prefix_tokens', 'body_tokens', 'suffix_tokens'))
        else:
            assert sha(wire(plan['request'])) == plan['request_sha256'] == token['request_sha256']
            assert token['case_id'] == str(index)
            assert [q['name'] for q in token['questions']] == list(plan['request']['questions'])
            assert sum(q['token_count'] for q in token['questions']) == token['complete_input_tokens']
            assert 0 < token['complete_input_tokens'] <= 8192
    hw = receipt['hardware']
    assert hw['passed'] is True and hw['architecture'] == 'x86_64'
    assert hw['effective_available_memory_bytes'] >= 8 * 1024**3 and hw['disk_free_bytes'] >= 6 * 1024**3
    clock = receipt['runtime']
    assert clock['load_started_monotonic'] is None and clock['active_request_started_monotonic'] is None
    assert clock['worker_started_monotonic'] <= clock['inference_started_monotonic']
    assert 0 < clock['inference_completed_monotonic'] - clock['inference_started_monotonic'] <= 480
    assert supervision['status'] == 'passed' and supervision['stop_reason'] is None
    assert supervision['last_phase'] == 'worker_complete' and supervision['cleanup_confirmed'] is True
    assert supervision['unit'] == receipt['service_unit']
    terminal = supervision['terminal_memory']; snapshot = receipt['worker_terminal_memory']
    assert terminal['verified'] is True and terminal['source'] == 'worker_pre_exit_snapshot'
    assert terminal['kernel_cgroup_pruned'] is True and terminal['worker_snapshot'] == snapshot
    final = supervision['before_stop_properties']
    assert all(final[k] == v for k, v in {'Result':'success', 'MainPID':'0', 'ControlPID':'0',
                                         'ExecMainCode':'1', 'ExecMainStatus':'0'}.items())
    assert str(snapshot['main_pid']) == snapshot['properties']['MainPID'] == final['ExecMainPID']
    assert snapshot['properties']['InvocationID'] == final['InvocationID'] == supervision['initial_properties']['InvocationID']
    assert snapshot['properties']['ExecMainStartTimestampMonotonic'] == final['ExecMainStartTimestampMonotonic']
    start = int(final['ExecMainStartTimestampMonotonic']) / 1e6
    end = int(final['ExecMainExitTimestampMonotonic']) / 1e6
    assert 0 < start <= clock['worker_started_monotonic'] <= clock['inference_completed_monotonic']
    assert clock['inference_completed_monotonic'] <= snapshot['observed_monotonic'] <= end and end - start <= 640
    assert terminal['memory_peak_bytes'] == snapshot['memory_peak_bytes'] <= 6 * 1024**3
    assert terminal['memory_events'] == snapshot['memory_events']
    for sample in (receipt['initial_memory'], receipt['pre_inference_memory'], snapshot):
        assert all(sample[k] is True for k in ('verified', 'active', 'limits_read_back_verified',
                   'all_processes_contained', 'manager_limits_verified', 'private_network_verified'))
        assert sample['process_containment']['verified'] is True
        assert sample['cgroup']['accounting_complete'] is True
        assert sample['memory_max_bytes'] == 6 * 1024**3 and sample['memory_swap_max_bytes'] == 0
        assert sample['memory_oom_group'] == 1
        assert 0 <= sample['memory_current_bytes'] <= sample['memory_peak_bytes'] <= 6 * 1024**3
        assert all(sample['memory_events'][k] == 0 for k in ('oom', 'oom_kill', 'oom_group_kill'))
        assert sample['parent_netns'] == receipt['parent_netns'] != sample['network_namespace']
    cleanup = supervision['cleanup']
    assert cleanup['confirmed'] is True and cleanup['cgroup_empty'] is True and cleanup['forced_kill'] is False
    assert not cleanup['errors'] and 0 < cleanup['elapsed_seconds'] <= 20
    assert all(0 < supervision[k] <= 6 * 1024**3 for k in ('observed_peak_rss_bytes', 'observed_cgroup_peak_bytes'))
    if part == 'rank':
        assert receipt['model'] == {k:manifest[k] for k in ('model_id', 'revision')}
        assert receipt['decision_receipt_sha256'] == sha(members[f'd03-wave-pairs-{RUN}/receipt.json'])
        observed, install = receipt['runtime_condition'], receipt['install']
        runtime = condition['runtime_condition']
        assert all(observed[k] == v for k,v in runtime.items())
        assert observed['observed_packages'] == runtime['packages'] and install['verified'] is True
        assert all(install[k] == runtime[k] for k in ('python_version', 'packages', 'lock_sha256'))
        assert assets['status'] == 'passed' and assets['verified'] is True
        assert assets['condition_sha256'] == sha(condition_raw) and assets['verified_files'] == assets['attempted_files'] == 6
        assert assets['retries'] == 0 and assets['stop_reason'] is None
        verification = receipt['asset_verification']
        assert verification == assets['asset_verification'] and verification['verified_assets'] == assets_expected
        assert verification['model_bytes_verified'] is True and verification['metadata_bytes_verified'] is True
        for asset in assets['files']:
            assert asset['status'] == 'verified' and asset['observed_bytes'] == assets_expected[asset['name']]['bytes']
            assert asset['sha256'] == assets_expected[asset['name']]['sha256']
        identity = {'model':receipt['model'], 'assets':assets_expected, 'runtime': observed,
                    'declared_license':manifest['declared_license'], 'metadata_hold_reasons':verification['hold_reasons']}
    else:
        assert receipt['model'] == liquid_model and receipt['rights'] == rights
        assert all(assets[k] == v for k,v in liquid_assets.items())
        assert receipt['renderer_sha256'] == renderer_sha == tokens['renderer_source_sha256']
        assert tokens['actual_tokenizer_verified'] is True and tokens['actual_template_verified'] is True
        assert tokens['runtime_source_revision'] == '8642541b255bfb5dc39cd351a178be09013a55d6'
        assert tokens['model_sha256'] == liquid_assets['model']['sha256']
        binary = PurePosixPath(assets['binary']).relative_to(assets['runtime_directory']).as_posix()
        assert assets['runtime_files'][binary] == {k:receipt['executable'][k] for k in ('bytes','sha256')}
        assert all(receipt['executable'][k] is True for k in ('archive_member_verified','process_executable_verified'))
        assert receipt['dependencies']['archive_members_verified'] is True
        for dependency in receipt['dependencies']['files']:
            path = PurePosixPath(dependency['path'])
            if path.is_relative_to(assets['runtime_directory']):
                assert assets['runtime_files'][path.relative_to(assets['runtime_directory']).as_posix()] == {
                    k:dependency[k] for k in ('bytes','sha256')}
        server = receipt['server_cleanup']
        assert server['status'] == 'passed' and server['returncode'] == 0
        assert server['owned_group_gone'] is True and server['listener_gone'] is True
        assert 0 < clock['model_load_elapsed_seconds'] <= 120
        identity = {'model':receipt['model'],'assets':liquid_assets,'executable':receipt['executable'],
                    'runtime_version_output':clock['version_output'],'dependencies':receipt['dependencies'],
                    'rights':rights,'renderer_sha256':renderer_sha}
    parts[part] = {'planned_slots':count,'original_status_counts':dict(Counter(r['status'] for r in receipt['records'])),
        'receipt_sha256':sha(raw('receipt.json')),'manifest_sha256':sha(raw('manifest.json')),
        'original_manifest_all_members_verified':True,'exact_plan_record_token_bindings':True,
        'identity':identity,'supervision_status':supervision['status'],
        'resource_observations':{'supervisor_elapsed_seconds':supervision['elapsed_seconds'],
            'inference_elapsed_seconds':clock['inference_completed_monotonic']-clock['inference_started_monotonic'],
            'load_elapsed_seconds':clock.get('model_load_elapsed_seconds'),
            'max_call_elapsed_seconds':max(r['elapsed_seconds'] for r in receipt['records']),
            'observed_peak_rss_bytes':supervision['observed_peak_rss_bytes'],
            'observed_cgroup_peak_bytes':supervision['observed_cgroup_peak_bytes'],
            'rss_semantics':supervision['rss_semantics'],'sampling_interval_seconds':supervision['sampling_interval_seconds'],
            'cleanup_elapsed_seconds':cleanup['elapsed_seconds']},
        'terminal_snapshot_sha256':sha(wire(snapshot)), 'terminal_manager_identity':{k:final[k] for k in
            ('InvocationID','ExecMainPID','ExecMainCode','ExecMainStatus','ExecMainStartTimestampMonotonic','ExecMainExitTimestampMonotonic')},
        'source_qualification_status':receipt['qualification_status'],'write_authorized':receipt['write_authorized']}

paths = {'training/decision_models/d03_wave_replay.py':'801e4660b86de6265fa8fb8160bf0609157cc75d9f8bb5de66b971e902897d0c',
    'training/tests/test_d03_wave_replay.py':'b4e46335b635dca933be1caf5bd772492d19751380b62b7b41df94743c39fcfd',
    '.github/workflows/d03-wave-replay.yml':'33ee63c6ee426540de719e7173ca8675dac45c717dbb050caf65e403cc6b6658',
    'docs/d03-wave-replay.md':'49e5d445d27adf1b93164ca3c9109a5c0dedf45fee8c4190ced386e790b7c68a'}
assert all(sha((CANDIDATE / p).read_bytes()) == digest for p,digest in paths.items())
module='training/decision_models/d03_wave_replay.py'
oldtree, newtree = ast.parse(git(module)), ast.parse((CANDIDATE/module).read_bytes())
for node in newtree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PROFILES' for t in node.targets):
        index=next(i for i,k in enumerate(node.value.keys) if isinstance(k,ast.Constant) and k.value=='d03-wave-52557266059-v1')
        node.value.keys.pop(index); node.value.values.pop(index)
assert ast.dump(oldtree,include_attributes=False)==ast.dump(newtree,include_attributes=False)
source_files=['training/decision_models/d03_wave.py','training/decision_models/liquid_cpu_canary.py',
    'training/decision_models/liquid_issue_canary.py','training/decision_models/liquid_prompt_tokens.py']
assert all((CANDIDATE/p).read_bytes()==git(p) for p in source_files)
report={'evidence_kind':'independent_original_receipt_identity_and_resource_review','run_id':RUN,'source':SOURCE,
    'hosted_success_verified':True,'api_artifact_identities_independently_read':True,
    'archives':archive_rows,'original_members':member_rows,'retained_archive_copies_byte_identical':True,
    'parts':parts,'planned_total':sum(COUNTS.values()),'native_collection_complete':True,
    'prior_hosted_export_used_only_for_frozen_plan_fields':{'path':str(prior_path),'sha256':sha(prior_path.read_bytes()),
        'all_ordered_plan_hashes_match_received_source':True},
    'pilot_sha256':sha(pilot_raw),'pilot_families':16,'candidate_pairs':64,'profile_files':paths,
    'replay_ast_unchanged_after_removing_only_new_profile':True,
    'producer_source_files':{p:sha(git(p)) for p in source_files},
    'no_model_execution':True,'no_saved_response_scoring':True,'no_response_normalization':True,
    'qualification_decision':'none; synthetic development observations only',
    'comparative_analysis':'requires separately received profile and hosted consumer evaluation',
    'limitations':['Authored development labels are not independent holdout labels.',
        'No accuracy, calibration, ranking difference or uncertainty interval is computed in this review.',
        'Hosted measurements attest the original run; the reviewer did not reacquire or execute weights.',
        'Per-part runner/platform evidence does not establish identical physical CPU hardware across parts.']}
destination=ROOT/'agent-reports/d03-native-52557266059-independent-verification.json'
destination.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'report':str(destination),'sha256':sha(destination.read_bytes()),'verified_slots':sum(COUNTS.values()),
                  'archives':len(archive_rows),'original_members':len(members),'scoring_performed':False}))
