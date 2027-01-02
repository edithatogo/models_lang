"""Held, development-only Liquid prompting through the existing bounded worker.

`plan` and tests are inert. Native execution and evaluation are separate Actions
steps; qualification, policy changes and operational admission remain disabled.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
import urllib.error

from models_lang_decisions import liquid_admission
from models_lang_decisions.contract import TOLERANCE, decode_object, digest_request, request_bytes, require, validate_request
from training.decision_models import d03_wave as wave
from training.decision_models import liquid_cpu_canary as cpu
from training.decision_models import liquid_cpu_isolation as isolation
from training.decision_models import liquid_issue_canary as frozen
from training.decision_models import liquid_prompt_tokens as prompts

ROOT = Path(__file__).resolve().parents[1]
CONSUMER = ROOT.parent / 'consumer'
CONDITION = 'maintenance-prompt-stage-cpu-v1'
# Candidate source only; exact receiving and independent runtime review precede
# enabling this separate condition. Inventory success is never admission.
EXECUTION_ENABLED = False
REVISION = '61739374c9e1ff8c5493fb5f4c3e940d99a755e8'
TREE = '9ac7e1a36d879abbcfadfaf0abfc1ad584210d43'
INPUTS = ROOT / 'catalog/datasets/maintenance-prompt-qualification-20261230/source/inputs.json'
INPUT_SHA256 = 'b8706e06d9f573cf60af30e1c20428888cc63440993e72ca051467dc22a4b9e9'
REFERENCES = INPUTS.parent.parent / 'adjudicated-manifest-v1.1.0.json'
REFERENCE_SHA256 = 'ddeb1a47b85a35b6286c264976bbb89294b4205c6f10c4630affeb3774d0f813'
LOG_FLOOR = 1e-12
ARMS = {'p00': ('P00', 'historical'), 'instructions': ('P01', 'instructions'),
        'definitions': ('P01', 'definitions'), 'combined': ('P01', 'combined')}
PLAN_HASHES = {
    'p00': '71d204a45afebf40cb69f41baf27879d1dc466721dae50a31031108909d3ab61',
    'instructions': '8e1c04a32ba7e2134bed77608f6993d2154a063f729f1bb2baddb6f55244043c',
    'definitions': '23ff44977e572e216bd48c108a10c7ba48085b033adbfe030f2a0b4c1973cdd2',
    'combined': 'e65bdd50444c2d2373a3bc68991b0e010fdad1369c172b045bd1c4de28bac541',
}
EXPECTED = {**wave.EXPECTED, 'GITHUB_WORKFLOW_REF':
            'edithatogo/models_lang/.github/workflows/prompt-qualification-stage.yml@refs/heads/main'}
AUTHORITY = dict.fromkeys(('operational_admission', 'task_qualification_admitted', 'write_authorized',
                           'merge_authorized', 'policy_change_authorized', 'promotion_authorized',
                           'paid_fallback'), False)
LIMITS = dict(aggregate_seconds=480, per_call_seconds=60, load_seconds=120,
              memory_bytes=6 * 1024**3, cpu_threads=3, max_tokens=8192, planned_calls=36)


def context(event, environment, source):
    """Explicit condition identity, independent of the historical workflow."""
    require(all(environment.get(k) == v for k, v in EXPECTED.items()), 'prompt_stage_manual_context')
    repo = event['repository']
    require(repo['id'] == 1255096671 and repo['full_name'] == EXPECTED['GITHUB_REPOSITORY']
            and repo['default_branch'] == 'main' and repo['visibility'] == 'public'
            and all(repo[k] is False for k in ('private', 'fork', 'archived')), 'prompt_stage_repository')
    require(event.get('inputs') in ({'execute_development': 'true'}, {'execute_development': True})
            and type(event['inputs']['execute_development']) in (str, bool), 'prompt_stage_dispatch')
    run = environment['GITHUB_RUN_ID']
    require(re.fullmatch('[1-9][0-9]*', run) and re.fullmatch('[a-f0-9]{40}', source)
            and source == environment['GITHUB_SHA'], 'prompt_stage_source')
    return dict(run_id=run, source=source, consumer=REVISION, consumer_tree=TREE, attempt=1,
                maximum_spend_usd=0, workflow=EXPECTED['GITHUB_WORKFLOW_REF'])


def checked_sources():
    for root in (ROOT, CONSUMER):
        require(not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain',
                                             '--untracked-files=all']), 'prompt_stage_dirty_checkout')
    require(wave.checkout(CONSUMER, 'HEAD') == REVISION and wave.checkout(CONSUMER, 'HEAD^{tree}') == TREE,
            'prompt_stage_consumer_revision')
    return wave.checkout(ROOT, 'HEAD')


def development_cases(inputs):
    """Select by frozen partition before reading issue text; never load labels."""
    cases, families, ids = [], set(), set()
    for family in inputs['families']:
        require(family['partition'] in ('development', 'calibration', 'holdout'), 'prompt_stage_partition')
        if family['partition'] != 'development':
            continue
        require(family['family_id'] not in families, 'prompt_stage_duplicate_family')
        families.add(family['family_id'])
        for issue in family['issues']:
            require(set(issue) == {'case_id', 'title', 'body'}
                    and all(type(value) is str and value for value in issue.values())
                    and issue['case_id'] not in ids, 'prompt_stage_issue')
            ids.add(issue['case_id'])
            cases.append({**issue, 'family_id': family['family_id']})
    require(cases, 'prompt_stage_empty_development')
    return cases


def compile_plans(inputs, template, registry, render):
    """Same issue, question bundle and policy across four category wording arms."""
    plans = {arm: [] for arm in ARMS}
    for issue in development_cases(inputs):
        source = deepcopy(template)
        source['state'] = request_bytes(dict(title=issue['title'], body=issue['body'], candidates=[])).decode()
        raw = request_bytes(source)
        for arm, (panel, condition) in ARMS.items():
            result = render(registry, panel, raw, model_family='liquid_decision', condition=condition)
            require(len(result['rows']) == 1, 'prompt_stage_bundled_request')
            rendered = result['rows'][0]
            request = json.loads(rendered['logical_input_utf8'])
            require(request_bytes(request) == rendered['logical_input_utf8'].encode()
                    and digest_request(request) == rendered['logical_input_sha256'], 'prompt_stage_wire_binding')
            plans[arm].append(dict(arm=arm, case_id=issue['case_id'], family_id=issue['family_id'],
                                   partition='development', panel=panel, prompt_condition=condition,
                                   variant_id=result['variant_id'], variant_version=result['variant_version'],
                                   variant_sha256=result['variant_sha256'], source_request_sha256=digest_request(source),
                                   request_sha256=digest_request(request), request=request))
    return plans


def plans():
    require(cpu.sha256(INPUTS) == INPUT_SHA256, 'prompt_stage_frozen_inputs')
    sys.path.insert(0, str(CONSUMER / 'scripts'))
    import issue_prompt_registry as registry
    import issue_prompt_panels as historical
    import systemone_issue_collection as collection

    for module in (registry, historical, collection):
        require(Path(module.__file__).resolve().parent == (CONSUMER / 'scripts').resolve(),
                'prompt_stage_compiler_location')
    exported = collection.export_collection(wave.IDENTITY, source_revision=historical.SOURCE_REVISION)
    template = json.loads(exported['requests']['bug_complete']['request_utf8'])
    return compile_plans(cpu.read_json(INPUTS), template, registry.load_registry(), registry.render_variant)


def verify_plan(arm, rows):
    require(arm in PLAN_HASHES and digest_request({'rows': rows}) == PLAN_HASHES[arm], 'prompt_stage_plan')
    require(len(rows) == LIMITS['planned_calls'] and len({r['family_id'] for r in rows}) == 18,
            'prompt_stage_denominator')
    for row in rows:
        request = validate_request(row['request'])
        require(row['partition'] == 'development' and row['arm'] == arm
                and request['model'] == frozen.ALIAS and len(request['questions']) == 11
                and len(request_bytes(request)) <= 65536 and digest_request(request) == row['request_sha256']
                and json.loads(request['state'])['candidates'] == [], 'prompt_stage_request')


def native_response(work, record, index, request, seconds):
    """Fixed private endpoint; save the exact bounded body before parsing it."""
    wire = request_bytes(request)
    require(len(wire) <= cpu.BUDGETS['max_request_bytes'], 'prompt_stage_request_size')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), cpu._NoRedirect())
    message = urllib.request.Request(cpu.ORIGIN + '/v1/systemone', data=wire,
                                     headers={'Content-Type': 'application/json', 'Connection': 'close'}, method='POST')
    name = f'response-{index:03}.bin'
    raw, failure, complete, observed, status = bytearray(), None, False, False, None
    limit = cpu.BUDGETS['max_response_bytes']
    # Reserve before POST: an existing response must never trigger another call.
    with (work / name).open('xb') as stream:
        try:
            with cpu.absolute_deadline(seconds):
                try:
                    response = opener.open(message, timeout=seconds)
                except urllib.error.HTTPError as error:
                    response, failure = error, error
                with response as response:
                    observed = True
                    status = getattr(response, 'status', getattr(response, 'code', None))
                    while len(raw) < limit + 1:
                        try:
                            chunk = response.read(min(65536, limit + 1 - len(raw)))
                        except http.client.IncompleteRead as error:
                            raw.extend(error.partial[:limit + 1 - len(raw)])
                            raise
                        require(type(chunk) is bytes, 'prompt_stage_response_bytes')
                        if not chunk:
                            complete = True
                            break
                        raw.extend(chunk[:limit + 1 - len(raw)])
                    declared = getattr(response, 'headers', {}).get('Content-Length')
                    if declared is not None:
                        complete = (complete and type(declared) is str and len(declared) <= 20
                                    and declared.isdecimal() and int(declared) == len(raw))
        except Exception as error:
            failure = error
        finally:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            record.update(response_file=name, response_sha256=hashlib.sha256(raw).hexdigest(),
                          response_bytes=len(raw), response_observed=observed, http_status=status,
                          response_complete=complete and len(raw) <= limit,
                          transport_failure=type(failure).__name__ if failure is not None else None)
    if failure is not None:
        raise failure
    require(record['response_complete'], 'prompt_stage_incomplete_response')
    return decode_object(bytes(raw), cpu.BUDGETS['max_response_bytes'])


def decisions(work, report, rows):
    """Existing native assets, render/readout, verified server and timed collector."""
    assets, directory, model, metadata, binary, environment = cpu.verified_server_inputs(work, report)
    server = None
    try:
        report['runtime']['server_started_monotonic'] = time.monotonic()
        with (work / 'server.log').open('xb') as log:
            server = subprocess.Popen([str(binary), *cpu.SERVER_ARGUMENTS], cwd=directory, env=environment,
                                      stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        deps, executable = cpu.verify_server(work, report, server, assets, directory, model, binary)
        report.update(dependencies=deps, executable=executable, server_arguments=list(cpu.SERVER_ARGUMENTS),
                      model=wave.IDENTITY, renderer_sha256=cpu.sha256(prompts.__file__))
        allowed = frozenset(row['request_sha256'] for row in rows)

        def render(request, metadata, *, label_tokens):
            return prompts._render_request(request, metadata, label_tokens=label_tokens, allowed=allowed)

        bundle = {'requests': [{'case_id': str(i), 'request': row['request'],
                                'request_sha256': row['request_sha256']} for i, row in enumerate(rows)]}
        tokens = cpu.count_prompt_tokens(bundle, metadata, lambda p: cpu.local_json('/tokenize', p, seconds=5),
                                         render, cpu.BUDGETS)
        cpu.checkpoint(work / 'tokenization.json', tokens, exclusive=True)

        def invoke(row, record, index, seconds):
            raw = native_response(work, record, index, row['request'], seconds)
            cpu.normalize_native_response(row['request'], raw, tokens['records'][index])
            record['validated_answers'] = len(row['request']['questions'])

        wave.collect(work, report, rows, invoke)
    finally:
        report['server_cleanup'] = cpu.stop_server(server)
    require(report['server_cleanup']['status'] == 'passed', 'prompt_stage_server_cleanup')


def worker(work):
    require(EXECUTION_ENABLED, 'prompt_stage_execution_held')
    import resource  # Only the admitted Linux worker needs process CPU accounting.
    report = cpu.read_json(work / 'receipt.json')
    arm = report['arm']
    require(arm in ARMS and report['condition'] == CONDITION and report['phase'] == 'preparing'
            and work.name == 'prompt-stage-' + arm + '-' + report['context']['run_id']
            and report['plan_sha256'] == PLAN_HASHES[arm] and report['limits'] == LIMITS
            and all(report[key] is False for key in AUTHORITY), 'prompt_stage_reservation')
    require(checked_sources() == report['context']['source'], 'prompt_stage_worker_source')
    rows = plans()[arm]
    verify_plan(arm, rows)
    require(cpu.read_json(work / 'plan.json') == {'rows': rows} and report['records'] == wave.pending(rows),
            'prompt_stage_reserved_plan')
    start = time.monotonic()
    report.update(phase='loading', runtime=dict(worker_started_monotonic=start, load_started_monotonic=start))
    cpu.checkpoint(work / 'receipt.json', report)
    try:
        report['initial_memory'] = wave.memory(work, report)
        decisions(work, report, rows)
        report['status'] = 'completed'
    except Exception as error:
        report.update(status='failed', failure=type(error).__name__)
        raise
    finally:
        report['phase'] = 'worker_complete'
        own, child = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
        report['process_cpu_seconds'] = own.ru_utime + own.ru_stime + child.ru_utime + child.ru_stime
        try:
            report['worker_terminal_memory'] = wave.memory(work, report)
        finally:
            cpu.checkpoint(work / 'receipt.json', report)


def received(work, arm, ctx, rows):
    report = cpu.read_json(work / 'receipt.json')
    supervision = cpu.read_json(work / 'supervision.json')
    verify_plan(arm, rows)
    require(report['context'] == ctx and report['arm'] == arm and report['condition'] == CONDITION
            and report['plan_sha256'] == PLAN_HASHES[arm] and report['input_sha256'] == INPUT_SHA256
            and report['status'] == 'completed' and report['limits'] == LIMITS
            and report['source_sha256'] == cpu.sha256(__file__)
            and report['native_runtime'] == frozen.RUNTIME_REFERENCE
            and report['service_unit'] == 'liquid-prompt-stage-' + arm + '-' + ctx['run_id'] + '.service'
            and supervision['unit'] == report['service_unit']
            and supervision['status'] == 'passed' and supervision['cleanup_confirmed'] is True
            and all(report[key] is False for key in AUTHORITY), 'prompt_stage_incomplete')
    require(cpu.read_json(work / 'plan.json') == {'rows': rows}, 'prompt_stage_saved_plan')
    expected = wave.pending(rows)
    require(len(report['records']) == len(expected)
            and all(record['status'] == 'validated'
                    and all(record[key] == value for key, value in original.items() if key != 'status')
                    for record, original in zip(report['records'], expected, strict=True)), 'prompt_stage_records')
    clock = report['runtime']
    require(0 < clock['inference_completed_monotonic'] - clock['inference_started_monotonic'] <= 480,
            'prompt_stage_aggregate_time')
    tokenization = cpu.read_json(work / 'tokenization.json')
    bundle = {'requests': [{'case_id': str(i), 'request': row['request'],
                            'request_sha256': row['request_sha256']} for i, row in enumerate(rows)]}
    liquid_admission._tokenization(tokenization, bundle,
                                  {'named_template_sha256': prompts.EXPECTED_TEMPLATE_SHA256},
                                  request_count=len(rows),
                                  answer_total=sum(len(row['request']['questions']) for row in rows))
    require(tokenization['renderer_source_sha256'] == cpu.sha256(prompts.__file__), 'prompt_stage_token_renderer')
    tokens = tokenization['records']
    require(len(tokens) == len(rows) and report['model'] == wave.IDENTITY
            and report['renderer_sha256'] == cpu.sha256(prompts.__file__)
            and report['server_arguments'] == list(cpu.SERVER_ARGUMENTS)
            and report['server_cleanup']['status'] == 'passed', 'prompt_stage_identity')
    for i, (row, record, tok) in enumerate(zip(rows, report['records'], tokens, strict=True)):
        require(0 < record['elapsed_seconds'] <= 60 and record['validated_answers'] == 11,
                'prompt_stage_request_result')
        require(tok['request_sha256'] == row['request_sha256'] and tok['case_id'] == str(i)
                and [q['name'] for q in tok['questions']] == list(row['request']['questions'])
                and 0 < tok['complete_input_tokens'] <= 8192, 'prompt_stage_tokens')
        require(record['response_file'] == f'response-{i:03}.bin' and record['response_complete'] is True
                and record['response_observed'] is True and record['http_status'] == 200
                and record['transport_failure'] is None,
                'prompt_stage_response_file')
        with (work / record['response_file']).open('rb') as stream:
            raw = stream.read(cpu.BUDGETS['max_response_bytes'] + 1)
        require(len(raw) == record['response_bytes'] <= cpu.BUDGETS['max_response_bytes']
                and hashlib.sha256(raw).hexdigest() == record['response_sha256'], 'prompt_stage_response_binding')
        cpu.normalize_native_response(row['request'], decode_object(raw, cpu.BUDGETS['max_response_bytes']), tok)
    return report


def run(arm):
    require(EXECUTION_ENABLED, 'prompt_stage_execution_held')
    require(arm in ARMS, 'prompt_stage_arm')
    source = checked_sources()
    ctx = context(cpu.read_json(Path(os.environ['GITHUB_EVENT_PATH'])), os.environ, source)
    rows = plans()[arm]
    verify_plan(arm, rows)
    temp = Path(os.environ['RUNNER_TEMP']).resolve()
    work = temp / ('prompt-stage-' + arm + '-' + ctx['run_id'])
    work.mkdir(mode=0o700, exist_ok=False)
    hardware = isolation.hardware_preflight(temp)
    unit = 'liquid-prompt-stage-' + arm + '-' + ctx['run_id'] + '.service'
    rights = deepcopy(cpu.read_json(cpu.D03_CONDITION_FILE)['rights'])
    rights.update(scope='authored_synthetic_prompt_development',
                  use_basis='The owner authorized permitted native Liquid evaluation of authored synthetic maintenance '
                            'prompts on 30 December 2026. No commercial, entity or revenue status is inferred.')
    condition = dict(execution_condition=CONDITION, execution_enabled=EXECUTION_ENABLED,
                     asset_acquisition_seconds=180, maximum_spend_usd=0, rights=rights)
    cpu.validate_rights(condition, 'authored_synthetic_prompt_development')
    require(rights['disposition'] == 'synthetic_research_permitted', 'prompt_stage_rights')
    report = dict(condition=CONDITION, arm=arm, plan_sha256=PLAN_HASHES[arm], input_sha256=INPUT_SHA256,
                  context=ctx, purpose='synthetic_prompt_development', limits=LIMITS, rights=rights,
                  source_sha256=cpu.sha256(__file__), native_runtime=frozen.RUNTIME_REFERENCE,
                  service_unit=unit, parent_netns=hardware['parent_netns'], hardware=hardware,
                  runtime={}, phase='preparing', status='reserved', records=wave.pending(rows),
                  qualification_status='unqualified', **AUTHORITY)
    cpu.checkpoint(work / 'plan.json', {'rows': rows}, exclusive=True)
    cpu.checkpoint(work / 'receipt.json', report, exclusive=True)
    try:
        require(hardware['passed'] and hardware['disk_free_bytes'] >= 6 * 1024**3, 'prompt_stage_headroom')
        cpu.acquire_verified_assets(work, report, condition)
        require(isolation.hardware_preflight(work)['passed'], 'prompt_stage_post_download_headroom')
        command = isolation.service_command(unit, work, ROOT, Path(sys.executable), os.getuid())
        try:
            subprocess.run(command, capture_output=True, timeout=20, check=True)
        finally:
            supervision = isolation.monitor_service(unit, work)
            require(supervision['status'] == 'passed', 'prompt_stage_supervision')
        received(work, arm, ctx, rows)
    except Exception as error:
        current = cpu.read_json(work / 'receipt.json')
        current.update(status='failed', collection_failure=type(error).__name__)
        cpu.checkpoint(work / 'receipt.json', current)
        raise
    finally:
        files = {p.name: cpu.sha256(p) for p in sorted(work.iterdir()) if p.is_file()}
        cpu.checkpoint(work / 'manifest.json', dict(condition=CONDITION, files=files, **AUTHORITY), exclusive=True)


def category_references(manifest, rows):
    """Select references only after the frozen development input inventory."""
    expected = {row['case_id']: row for row in rows}
    require(len(expected) == len(rows) and all(row['partition'] == 'development' for row in rows)
            and expected.keys() <= set(manifest['partitions']['development']), 'prompt_stage_reference_partition')
    result = {}
    for case in manifest['cases']:
        if case['case_id'] not in expected:
            continue
        row = expected[case['case_id']]
        state = json.loads(row['request']['state'])
        require(case['input'] == state['title'] + '\n\n' + state['body']
                and case['groups']['family'] == row['family_id'] and case['case_id'] not in result,
                'prompt_stage_reference_binding')
        result[case['case_id']] = dict(label=case['reference']['category'], family_id=row['family_id'])
    require(result.keys() == expected.keys(), 'prompt_stage_missing_reference')
    return result


def category_metrics(cases, observations, labels):
    """Prespecified category diagnostics: missing predictions never disappear."""
    require(cases and observations.keys() <= cases.keys() and len(set(labels)) == len(labels)
            and all(row['label'] in labels for row in cases.values()), 'prompt_stage_metric_inventory')
    confusion = {truth: dict.fromkeys([*labels, 'tie', 'unavailable'], 0) for truth in labels}
    counts, result = dict.fromkeys(('validated', 'invalid', 'missing'), 0), {}
    for key, case in cases.items():
        observed = observations.get(key, {'status': 'missing'})
        status = observed['status']
        require(status in counts, 'prompt_stage_metric_status')
        counts[status] += 1
        probabilities, prediction, raw_brier, brier, loss = None, None, None, None, None
        column = 'unavailable'
        if status == 'validated':
            probabilities = observed['probabilities']
            require(set(probabilities) == set(labels)
                    and all(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1
                            for value in probabilities.values())
                    and abs(math.fsum(probabilities.values()) - 1) <= TOLERANCE,
                    'prompt_stage_probability')
            winners = [label for label in labels if probabilities[label] == max(probabilities.values())]
            prediction = winners[0] if len(winners) == 1 else None
            column = prediction if prediction is not None else 'tie'
            raw_brier = math.fsum((value - int(label == case['label'])) ** 2 for label, value in probabilities.items())
            # Rounded native distributions can exceed the mathematical ceiling
            # by sum-tolerance squared. Preserve raw probabilities and score.
            require(raw_brier <= 2 + TOLERANCE ** 2 + 1e-12, 'prompt_stage_brier_rounding_bound')
            brier = min(2., raw_brier)
            loss = -math.log(max(LOG_FLOOR, probabilities[case['label']]))
        confusion[case['label']][column] += 1
        result[key] = dict(status=status, prediction=prediction,
                           correct=int(prediction == case['label']) if status == 'validated' else None,
                           brier=brier, raw_brier=raw_brier, log_loss=loss)
    per_category = {}
    for label in labels:
        support = sum(row['label'] == label for row in cases.values())
        predicted = sum(row['prediction'] == label for row in result.values())
        true_positive = confusion[label][label]
        per_category[label] = dict(support=support, predicted=predicted, true_positive=true_positive,
                                   precision=true_positive / predicted if predicted else None,
                                   recall=true_positive / support if support else None,
                                   f1=2 * true_positive / (support + predicted) if support + predicted else None)
    supported = [row for row in per_category.values() if row['support']]
    macro = {}
    for metric in ('precision', 'recall', 'f1'):
        values = [row[metric] for row in supported if row[metric] is not None]
        macro[metric] = dict(value=math.fsum(values) / len(values) if values else None,
                             defined_supported_categories=len(values))
    known = [row for row in result.values() if row['status'] == 'validated']
    correct = sum(row['correct'] for row in known)
    return dict(planned_cases=len(cases), planned_families=len({row['family_id'] for row in cases.values()}),
                counts=counts, correct=correct, tied_maxima=sum(row['prediction'] is None for row in known),
                accuracy_all_planned=correct / len(cases), accuracy_validated=correct / len(known) if known else None,
                balanced_accuracy_supported_categories=macro['recall']['value'], macro=macro,
                macro_scope='categories_with_reference_support; undefined_precision_excluded_with_denominator',
                per_category=per_category, confusion=confusion, probability_denominator=len(known),
                brier_0_2=math.fsum(row['brier'] for row in known) / len(known) if known else None,
                raw_brier_mean=math.fsum(row['raw_brier'] for row in known) / len(known) if known else None,
                brier_rounding_clamps=sum(row['raw_brier'] > 2 for row in known),
                brier_rounding_excess_limit=TOLERANCE ** 2 + 1e-12,
                log_loss=math.fsum(row['log_loss'] for row in known) / len(known) if known else None,
                log_loss_probability_floor=LOG_FLOOR, rows=result)


def paired_metrics(cases, baseline, challenger, paired_difference):
    groups = {key: row['family_id'] for key, row in cases.items()}
    paired = [key for key in cases if baseline['rows'][key]['correct'] is not None
              and challenger['rows'][key]['correct'] is not None]
    result = dict(planned_pairs=len(cases), complete_pairs=len(paired), missing_pairs=len(cases) - len(paired),
                  improvements=sum(challenger['rows'][key]['correct'] > baseline['rows'][key]['correct'] for key in paired),
                  regressions=sum(challenger['rows'][key]['correct'] < baseline['rows'][key]['correct'] for key in paired))
    for name, field, bound in (('correctness', 'correct', 1), ('brier', 'brier', 2)):
        comparison = paired_difference({key: baseline['rows'][key][field] for key in cases},
                                       {key: challenger['rows'][key][field] for key in cases}, groups, bound=bound)
        # The existing numerical helper is unchanged. This new analysis plan is
        # frozen before its own collection, independently of historical timing.
        comparison['protocol_timing'] = 'prespecified_before_this_stage_collection'
        result[name] = comparison
    return result


def verify_manifest(directory):
    manifest = cpu.read_json(directory / 'manifest.json')
    files = manifest['files']
    require(type(files) is dict and {'receipt.json', 'plan.json', 'supervision.json', 'tokenization.json',
                                    'assets.json', 'metadata.json', 'server.log'} <= set(files)
            and manifest['condition'] == CONDITION
            and all(manifest[key] is False for key in AUTHORITY)
            and all(type(name) is str and re.fullmatch('[A-Za-z0-9_.-]+', name)
                    and type(digest) is str and re.fullmatch('[a-f0-9]{64}', digest)
                    for name, digest in files.items()), 'prompt_stage_manifest')
    for name, expected in files.items():
        path = directory / name
        require(path.is_file() and not path.is_symlink() and cpu.sha256(path) == expected,
                'prompt_stage_evidence_digest')
    require({path.name for path in directory.iterdir()} == set(files) | {'manifest.json'},
            'prompt_stage_evidence_inventory')


def evaluate(work):
    """Actions-only saved-response diagnostics, with explicit failed-arm holds."""
    source = checked_sources()
    ctx = context(cpu.read_json(Path(os.environ['GITHUB_EVENT_PATH'])), os.environ, source)
    inventory = plans()
    for arm, rows in inventory.items():
        verify_plan(arm, rows)
    require(cpu.sha256(REFERENCES) == REFERENCE_SHA256, 'prompt_stage_reference_bytes')
    cases = category_references(cpu.read_json(REFERENCES), inventory['p00'])
    labels = list(inventory['p00'][0]['request']['questions']['category']['criteria'])
    import issue_prompt_panel_evaluation as existing
    require(Path(existing.__file__).resolve().parent == (CONSUMER / 'scripts').resolve(),
            'prompt_stage_evaluator_location')
    metrics, resources, evidence = {}, {}, {}
    for arm, rows in inventory.items():
        directory = work / ('prompt-stage-' + arm + '-' + ctx['run_id'] + '-1')
        observed = {}
        resources[arm] = dict(input_tokens=None, output_tokens=None, request_latency_seconds=None,
                              process_cpu_seconds=None, peak_cgroup_memory_bytes=None, peak_process_tree_rss_bytes=None,
                              monetary_cost_usd=None, maximum_permitted_spend_usd=0,
                              reason='validated_complete_arm_receipt_unavailable')
        evidence[arm] = dict(status='missing', reason='artifact_missing')
        if directory.is_dir():
            evidence[arm] = dict(status='invalid', reason='unverified_arm')
            observed = {key: {'status': 'invalid'} for key in cases}
            try:
                verify_manifest(directory)
                report = received(directory, arm, ctx, rows)
                tokens = cpu.read_json(directory / 'tokenization.json')['records']
                for row, record, tok in zip(rows, report['records'], tokens, strict=True):
                    raw = decode_object((directory / record['response_file']).read_bytes(),
                                        cpu.BUDGETS['max_response_bytes'])
                    normalized = cpu.normalize_native_response(row['request'], raw, tok)
                    observed[row['case_id']] = dict(status='validated',
                                                    probabilities=normalized['answers']['category']['probabilities'])
                supervision = cpu.read_json(directory / 'supervision.json')
                resources[arm].update(input_tokens=sum(tok['complete_input_tokens'] for tok in tokens),
                                      output_tokens=0,
                                      request_latency_seconds=[record['elapsed_seconds'] for record in report['records']],
                                      process_cpu_seconds=report.get('process_cpu_seconds'),
                                      peak_cgroup_memory_bytes=supervision.get('observed_cgroup_peak_bytes'),
                                      peak_process_tree_rss_bytes=supervision.get('observed_peak_rss_bytes'),
                                      reason='actual_receipts; monetary_billing_not_observed')
                evidence[arm] = dict(status='validated', receipt_sha256=cpu.sha256(directory / 'receipt.json'),
                                     manifest_sha256=cpu.sha256(directory / 'manifest.json'))
            except (OSError, KeyError, TypeError, ValueError) as error:
                # Preserve every failed arm as 36 invalid planned observations.
                # Its original artifact remains available for failure diagnosis.
                observed = {key: {'status': 'invalid'} for key in cases}
                evidence[arm]['reason'] = type(error).__name__
        metrics[arm] = category_metrics(cases, observed, labels)
    comparisons = {arm: paired_metrics(cases, metrics['p00'], metrics[arm], existing.paired_difference)
                   for arm in ARMS if arm != 'p00'}
    return dict(condition=CONDITION, context=ctx, input_sha256=INPUT_SHA256, reference_sha256=REFERENCE_SHA256,
                metric_implementation_sha256=cpu.sha256(__file__), paired_helper_sha256=cpu.sha256(existing.__file__),
                protocol='category_only_prespecified_development_v1', score_semantics=frozen.SEMANTICS,
                qualification_status='unqualified', metrics=metrics, paired_against_p00=comparisons,
                resources=resources, evidence=evidence, planned_native_calls=144,
                limitations=['18 authored development families; AI-agent references, not human-validated truth',
                             'Incomplete or terminally failed arms remain invalid; raw observations stay in their artifacts',
                             'Observed probability metrics exclude invalid/missing responses and report their denominator',
                             'Family bootstrap intervals are descriptive, complete-pair only and not multiplicity-adjusted',
                             'No calibration, policy, completeness, applicability, ranking or held-out qualification'],
                **AUTHORITY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'worker', 'evaluate', *ARMS))
    parser.add_argument('--work', type=Path)
    args = parser.parse_args()
    if args.action == 'worker':
        require(args.work is not None and args.work.is_absolute(), 'prompt_stage_work_path')
        worker(args.work)
    elif args.action == 'plan':
        checked_sources()
        output = {}
        for arm, rows in plans().items():
            verify_plan(arm, rows)
            output[arm] = dict(planned_calls=len(rows), plan_sha256=PLAN_HASHES[arm])
        print(json.dumps(dict(condition=CONDITION, execution_enabled=EXECUTION_ENABLED, arms=output,
                              input_sha256=INPUT_SHA256, qualification_status='unqualified', **AUTHORITY)))
    elif args.action == 'evaluate':
        require(args.work is not None and args.work.is_absolute(), 'prompt_stage_evidence_path')
        print(json.dumps(evaluate(args.work), sort_keys=True, allow_nan=False))
    else:
        run(args.action)


if __name__ == '__main__':
    main()
