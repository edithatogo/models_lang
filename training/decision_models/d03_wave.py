"""Exact D03 development wave. No issue access, policy changes or service admission."""
from __future__ import annotations

import argparse
import hashlib
import math
import struct
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from models_lang_decisions.contract import digest_request, request_bytes, require, validate_request
from training.decision_models import liquid_cpu_canary as cpu
from training.decision_models import liquid_cpu_isolation as isolation
from training.decision_models import liquid_issue_canary as frozen
from training.decision_models import liquid_prompt_tokens as prompts

ROOT = Path(__file__).resolve().parents[2]
CONSUMER = ROOT.parent / 'consumer'
REVISION = '6df7e32428b66b90773524cce719e18b259fc566'
TREE = '9bf588fd22b11fb0c480c93a3a52dee3ea57f8b4'
PILOT = 'a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2'
CONDITION = 'd03-synthetic-paired-cpu-v1'
EXPECTED = {
    'GITHUB_REPOSITORY': 'edithatogo/models_lang', 'GITHUB_REPOSITORY_ID': '1255096671',
    'GITHUB_REF': 'refs/heads/main', 'GITHUB_RUN_ATTEMPT': '1', 'RUNNER_OS': 'Linux',
    'GITHUB_EVENT_NAME': 'workflow_dispatch', 'RUNNER_ENVIRONMENT': 'github-hosted',
    'RUNNER_ARCH': 'X64', 'DECISION_RUNNER_LABEL': 'ubuntu-24.04',
    'GITHUB_WORKFLOW_REF': 'edithatogo/models_lang/.github/workflows/d03-paired-development.yml@refs/heads/main',
}
PLAN_HASHES = {
    'base': '57697a0f925bc57ef3bb0ddf03c09c60d02fb6730c84d3c6932b705c1f418338',
    'rubric': '5bd62f7271fa86d8c16dca77e33f51c996ec4f8476ea2d5188527ac8f322e79e',
    'pairs': '6ea68d62a73b8abf487eba829db5d5f74290a2aaca606cdd340b2e9aa4240e2c',
    'rank': '06dc40142505824488bc5d566336d2bfa2e01798b69ed0bd22bdf7e50df541b3',
}
IDENTITY = dict(model_id=frozen.MODEL, model_alias=frozen.ALIAS, checkpoint_revision=frozen.REVISION,
                runtime_sha256='2cb90b1a03c9d644dbc82e3503816fb9c5a611d0e965f2f5c77686a72a080fa2',
                score_semantics=frozen.SEMANTICS)


def context(event, environment, source):
    require(all(environment.get(k) == v for k, v in EXPECTED.items()), 'manual_context')
    repo = event['repository']
    require(repo['id'] == 1255096671 and repo['full_name'] == EXPECTED['GITHUB_REPOSITORY']
            and repo['default_branch'] == 'main' and repo['visibility'] == 'public'
            and all(repo[k] is False for k in ('private', 'fork', 'archived')), 'repository')
    require(event.get('inputs') in ({'execute_development': 'true'}, {'execute_development': True})
            and type(event['inputs']['execute_development']) in (str, bool), 'dispatch')
    run = environment['GITHUB_RUN_ID']
    require(re.fullmatch('[1-9][0-9]*', run) and re.fullmatch('[a-f0-9]{40}', source)
            and source == environment['GITHUB_SHA'], 'source')
    return dict(run_id=run, source=source, consumer=REVISION, attempt=1, maximum_spend_usd=0,
                workflow=EXPECTED['GITHUB_WORKFLOW_REF'])


def checkout(root, name):
    return subprocess.check_output(['git', '-C', str(root), 'rev-parse', name], text=True).strip()


def checked_sources():
    for root in (ROOT, CONSUMER):
        require(not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain',
                                             '--untracked-files=all']), 'dirty_checkout')
    require(checkout(CONSUMER, 'HEAD') == REVISION and checkout(CONSUMER, 'HEAD^{tree}') == TREE,
            'consumer_revision')
    return checkout(ROOT, 'HEAD')


def plans():
    """Use the pinned compiler. One matched pair per state, without reference labels."""
    sys.path.insert(0, str(CONSUMER / 'scripts'))
    import issue_prompt_panels as panels
    import issue_reranker_canary as canary
    import issue_reranker_native as native
    import systemone_issue_collection as collection

    raw = collection.export_collection(IDENTITY, source_revision=panels.SOURCE_REVISION)
    data = (json.dumps(raw, ensure_ascii=True, sort_keys=True, separators=(',', ':')) + '\n').encode()
    arms = panels.compile_collection(data)['native_arms']
    output = {}
    for part, variants in [('base', ('P00', 'P01')), ('rubric', ('P02', 'P03'))]:
        output[part] = [dict(panel=name, id=row['case_id'], request=json.loads(row['request_utf8']),
                             request_sha256=row['request_sha256'])
                        for name in variants for row in arms[name]['rows']]
    pilot = CONSUMER / 'tests/fixtures/d03-multicandidate-pilot/inputs.json'
    require(cpu.sha256(pilot) == PILOT, 'pilot_bytes')
    _, inputs, _ = canary.load_inputs()
    template = inputs['asset_manifest']['prompt']['body_format']
    sample = json.loads(raw['requests']['semantic_duplicate']['request_utf8'])
    questions = {'original': sample['questions']['duplicate_0'],
                 'scope': next(req['questions']['duplicate_0'] for name, _, req in panels.variants(sample)
                               if name == 'P12')}
    pairs, ranking = [], []
    for family in json.loads(pilot.read_bytes())['families']:
        query = family['query']
        for item in family['candidates']:
            document = {k: item[k] for k in ('title', 'body')}
            pair = dict(id=item['candidate_id'], pair_sha256=digest_request(dict(query=query, document=document)))
            state = panels.wire({**query, 'candidates': [document]})
            request = dict(model=frozen.ALIAS, state=state, questions=questions)
            pairs.append({**pair, 'request': request, 'request_sha256': digest_request(request)})
            for panel, instruction in panels.RERANKER.items():
                body = template.format(instruction=instruction, query=native.render_issue(query, body_limit=16384),
                                       document=native.render_issue(document, body_limit=4096))
                ranking.append({**pair, 'panel': panel, 'body': body})
    output.update(pairs=pairs, rank=ranking)
    return output


def verify_plan(part, rows):
    require(part in PLAN_HASHES and digest_request({'rows': rows}) == PLAN_HASHES[part], 'wave_inventory')
    if part != 'rank':
        for row in rows:
            request = validate_request(row['request'])
            require(request['model'] == frozen.ALIAS and digest_request(request) == row['request_sha256']
                    and len(request_bytes(request)) <= 65536 and len(request['questions']) <= 14, 'wave_request')


def memory(work, report):
    sample = isolation.service_memory(report['service_unit'], work=work,
                                      expected_parent_netns=report['parent_netns'])
    require(sample['verified'] and sample['main_pid'] == os.getpid(), 'worker_isolation')
    return sample


def collect(work, report, rows, invoke):
    """Share a wall clock and persist each attempt, including an interrupted call."""
    clock = report['runtime']
    require(time.monotonic() - clock['load_started_monotonic'] <= 120, 'load_timeout')
    report['pre_inference_memory'] = memory(work, report)
    clock['load_started_monotonic'] = None
    report['phase'] = 'native'
    for i, row in enumerate(rows):
        start = time.monotonic()
        first = clock.setdefault('inference_started_monotonic', start)
        clock['active_request_started_monotonic'] = start
        record = report['records'][i]
        record['status'] = 'attempted'
        cpu.checkpoint(work / 'receipt.json', report)
        seconds = cpu.remaining_native_seconds(start, first, time.monotonic())
        invoke(row, record, i, seconds)
        end = time.monotonic()
        cpu.remaining_native_seconds(start, first, end)
        record.update(status='validated', elapsed_seconds=end-start)
        clock['active_request_started_monotonic'] = None
        cpu.checkpoint(work / 'receipt.json', report)
    clock['inference_completed_monotonic'] = time.monotonic()
    require(clock['inference_completed_monotonic'] - first <= 480, 'aggregate_timeout')
    cpu.checkpoint(work / 'receipt.json', report)


def decisions(work, report, rows):
    assets, directory, model, metadata, binary, environment = cpu.verified_server_inputs(work, report)
    server = None
    try:
        report['runtime']['server_started_monotonic'] = time.monotonic()
        with (work / 'server.log').open('xb') as log:
            server = subprocess.Popen([str(binary), *cpu.SERVER_ARGUMENTS], cwd=directory, env=environment,
                                      stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        deps, executable = cpu.verify_server(work, report, server, assets, directory, model, binary)
        report.update(dependencies=deps, executable=executable, server_arguments=list(cpu.SERVER_ARGUMENTS),
                      model=IDENTITY, renderer_sha256=cpu.sha256(prompts.__file__))
        allowed = frozenset(row['request_sha256'] for row in rows)

        def render(request, metadata, *, label_tokens):
            return prompts._render_request(request, metadata, label_tokens=label_tokens, allowed=allowed)

        bundle = {'requests': [{'case_id': str(i), 'request': r['request'], 'request_sha256': r['request_sha256']}
                               for i, r in enumerate(rows)]}
        tokens = cpu.count_prompt_tokens(bundle, metadata, lambda p: cpu.local_json('/tokenize', p, seconds=5),
                                         render, cpu.BUDGETS)
        cpu.checkpoint(work / 'tokenization.json', tokens, exclusive=True)

        def invoke(row, record, i, seconds):
            raw = cpu.local_json('/v1/systemone', row['request'], seconds=seconds)
            record['raw_response'] = raw
            cpu.normalize_native_response(row['request'], raw, tokens['records'][i])

        collect(work, report, rows, invoke)
    finally:
        report['server_cleanup'] = cpu.stop_server(server)
    require(report['server_cleanup']['status'] == 'passed', 'server_cleanup')


def rankings(work, report, rows):
    import issue_reranker_canary as canary
    import issue_reranker_native as native
    import issue_reranker_assets as assets
    condition, inputs, _ = canary.load_inputs()
    runtime = native.validate_runtime(condition['runtime_condition'])
    manifest = inputs['asset_manifest']
    directory = work / 'assets'
    verification = assets.verify_assets(directory, manifest=manifest)
    require(verification['model_bytes_verified'] and verification['metadata_bytes_verified'], 'rank_assets')
    import torch
    import transformers
    require(torch.__version__ == runtime['packages']['torch']
            and transformers.__version__ == runtime['packages']['transformers'], 'runtime_identity')
    tokenizer = transformers.AutoTokenizer.from_pretrained(str(directory), use_fast=True, padding_side='left',
                                                          local_files_only=True, trust_remote_code=False)
    inputs = native.tokenize_pairs(tokenizer, [dict(number=i+1, body=r['body']) for i, r in enumerate(rows)],
                                   manifest)
    cpu.checkpoint(work / 'tokenization.json',
                   {'records': [{k: v for k, v in r.items() if k != 'ids'} for r in inputs]}, exclusive=True)
    report.update(model={'model_id': manifest['model_id'], 'revision': manifest['revision']},
                  runtime_condition=runtime, asset_verification=verification)
    model = native._load_model(torch, transformers, directory, runtime)

    def invoke(row, record, i, seconds):
        with cpu.absolute_deadline(seconds):
            record.update(native._score_logits(torch, native._forward(torch, model, inputs[i])))

    collect(work, report, rows, invoke)


def worker(work):
    report = cpu.read_json(work / 'receipt.json')
    part = report['part']
    require(part in PLAN_HASHES and report['condition'] == CONDITION and report['phase'] == 'preparing'
            and work.name == 'd03-wave-' + part + '-' + report['context']['run_id']
            and report['plan_sha256'] == PLAN_HASHES[part], 'reserved_condition')
    start = time.monotonic()
    report.update(phase='loading', runtime=dict(worker_started_monotonic=start, load_started_monotonic=start))
    cpu.checkpoint(work / 'receipt.json', report)
    try:
        report['initial_memory'] = memory(work, report)
        rows = plans()[part]
        verify_plan(part, rows)
        require(report['records'] == pending(rows), 'reserved_rows')
        if part == 'rank':
            rankings(work, report, rows)
        else:
            decisions(work, report, rows)
        report['status'] = 'completed'
    except Exception as exc:
        report.update(status='failed', failure=type(exc).__name__)
        raise
    finally:
        report.update(phase='worker_complete', worker_terminal_memory=memory(work, report))
        cpu.checkpoint(work / 'receipt.json', report)


def pending(rows):
    return [{**{k: v for k, v in r.items() if k not in ('request', 'body')}, 'status': 'not_attempted'}
            for r in rows]


def verify_logits(row):
    fields = ('yes_logit', 'no_logit', 'score')
    require(all(type(row.get(k)) is str for k in fields), 'missing_logits')
    yes, no, score = (float(row[k]) for k in fields)
    require(all(math.isfinite(n) for n in (yes, no, score))
            and struct.unpack('f', struct.pack('f', yes - no))[0] == score, 'invalid_logits')


def received(work, part, ctx):
    report = cpu.read_json(work / 'receipt.json')
    supervision = cpu.read_json(work / 'supervision.json')
    require(report['context'] == ctx and report['part'] == part and report['condition'] == CONDITION
            and report['plan_sha256'] == PLAN_HASHES[part] and report['status'] == 'completed'
            and supervision['status'] == 'passed' and supervision['cleanup_confirmed'] is True,
            'wave_incomplete')
    rows = plans()[part]
    verify_plan(part, rows)
    expected = pending(rows)
    require(len(report['records']) == len(expected)
            and all(row['status'] == 'validated' and all(row[k] == v for k, v in original.items() if k != 'status')
                    for row, original in zip(report['records'], expected, strict=True)), 'wave_records')
    clock = report['runtime']
    require(0 < clock['inference_completed_monotonic'] - clock['inference_started_monotonic'] <= 480,
            'aggregate_time')
    tokens = cpu.read_json(work / 'tokenization.json')['records']
    require(len(tokens) == len(rows), 'missing_tokens')
    if part == 'rank':
        import issue_reranker_canary as canary
        manifest = canary.load_inputs()[1]['asset_manifest']
        require(report['model'] == {k: manifest[k] for k in ('model_id', 'revision')}, 'rank_identity')
    else:
        require(report['model'] == IDENTITY and report['server_cleanup']['status'] == 'passed', 'liquid_identity')
    for i, (plan, record, tok) in enumerate(zip(rows, report['records'], tokens, strict=True)):
        require(0 < record['elapsed_seconds'] <= 60, 'request_time')
        if part == 'rank':
            verify_logits(record)
            text = manifest['prompt']['prefix'] + plan['body'] + manifest['prompt']['suffix']
            require(tok['number'] == i+1 and 0 < tok['input_tokens'] <= 2048
                    and tok['prompt_digest'] == hashlib.sha256(text.encode()).hexdigest(), 'rank_tokens')
        else:
            require(tok['request_sha256'] == plan['request_sha256'] and tok['case_id'] == str(i)
                    and [q['name'] for q in tok['questions']] == list(plan['request']['questions'])
                    and 0 < tok['complete_input_tokens'] <= 8192, 'liquid_tokens')
            cpu.normalize_native_response(plan['request'], record['raw_response'], tok)
    return report


def run(part):
    source = checked_sources()
    ctx = context(cpu.read_json(Path(os.environ['GITHUB_EVENT_PATH'])), os.environ, source)
    rows = plans()[part]
    verify_plan(part, rows)
    temp = Path(os.environ['RUNNER_TEMP']).resolve()
    work = temp / ('d03-wave-' + part + '-' + ctx['run_id'])
    work.mkdir(mode=0o700, exist_ok=False)
    unit = 'liquid-wave-' + part + '-' + ctx['run_id'] + '.service'
    hardware = isolation.hardware_preflight(temp)
    require(hardware['passed'] and hardware['disk_free_bytes'] >= 6 * 1024**3, 'headroom')
    report = dict(condition=CONDITION, part=part, plan_sha256=PLAN_HASHES[part], context=ctx,
                  purpose='synthetic_paired_development', planned_calls=len(rows),
                  limits=dict(aggregate_seconds=480, per_call_seconds=60, load_seconds=120,
                              memory_bytes=6*1024**3, max_tokens=2048 if part == 'rank' else 8192),
                  service_unit=unit, parent_netns=hardware['parent_netns'], hardware=hardware,
                  runtime={}, phase='preparing', status='reserved', records=pending(rows),
                  qualification_status='unqualified', write_authorized=False)
    cpu.checkpoint(work / 'receipt.json', report, exclusive=True)
    if part == 'rank':
        import issue_reranker_canary as canary
        previous = temp / ('d03-wave-pairs-' + ctx['run_id'])
        paired = received(previous, 'pairs', ctx)
        require([r['pair_sha256'] for r in paired['records']] ==
                [r['pair_sha256'] for r in rows if r['panel'] == 'R00'], 'matched_inventory')
        report['decision_receipt_sha256'] = cpu.sha256(previous / 'receipt.json')
        condition, inputs, _ = canary.load_inputs()
        report['install'] = canary.verify_install(inputs['runtime_lock'], canary.read_json(temp / 'install.json'),
                                                  condition['runtime_condition'])
        acquired = canary.acquire_assets(inputs['asset_manifest'], work / 'assets', receipt_path=work / 'assets.json')
        require(acquired['verified'], 'acquisition')
    else:
        condition = cpu.read_json(cpu.D03_CONDITION_FILE)
        cpu.validate_rights(condition, 'authored_synthetic_d03_diagnostic')
        require(condition['rights']['disposition'] == 'synthetic_research_permitted'
                and condition['asset_acquisition_seconds'] == 180, 'synthetic_use')
        report['rights'] = condition['rights']
        cpu.acquire_verified_assets(work, report, condition)
    require(isolation.hardware_preflight(work)['passed'], 'post_download_headroom')
    cpu.checkpoint(work / 'receipt.json', report)
    command = isolation.service_command(unit, work, ROOT, Path(sys.executable), os.getuid())
    try:
        subprocess.run(command, capture_output=True, timeout=20, check=True)
    finally:
        supervision = isolation.monitor_service(unit, work)
        require(supervision['status'] == 'passed', 'supervision')
    received(work, part, ctx)
    inventory = {p.name: cpu.sha256(p) for p in work.glob('*.json')}
    cpu.checkpoint(work / 'manifest.json', {'files': inventory}, exclusive=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'worker', *PLAN_HASHES))
    parser.add_argument('--work', type=Path)
    args = parser.parse_args()
    if args.action == 'worker':
        worker(args.work)
    elif args.action == 'plan':
        checked_sources()
        for part, rows in plans().items():
            verify_plan(part, rows)
            print(part, len(rows), PLAN_HASHES[part])
    else:
        run(args.action)


if __name__ == '__main__':
    main()
