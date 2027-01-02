"""Held Qwen development ranking diagnostic; no decision eligibility or admission."""
from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

from models_lang_decisions.contract import digest_request, require
from training import prompt_qualification_stage as category
from training.decision_models import d03_wave as wave
from training.decision_models import liquid_cpu_canary as cpu
from training.decision_models import liquid_cpu_isolation as isolation

ROOT = Path(__file__).resolve().parents[1]
CONSUMER = ROOT.parent / 'consumer'
REVISION = '61739374c9e1ff8c5493fb5f4c3e940d99a755e8'
TREE = '9ac7e1a36d879abbcfadfaf0abfc1ad584210d43'
CONDITION = 'maintenance-prompt-ranking-stage-cpu-v1'
EXECUTION_ENABLED = False
ARMS = {'r00': 'R00', 'r02': 'R02'}
PLAN_HASHES = {
    'r00': 'd34f9a5a807d5e47217cbcad3bfeea61403a64e852590b5776fecac782f81636',
    'r02': '6a994c9ebba5a94305034e9799e76a690f6d67b620fe3f7a026c76cc66ac5796',
}
EXPECTED = {**wave.EXPECTED, 'GITHUB_WORKFLOW_REF':
            'edithatogo/models_lang/.github/workflows/prompt-ranking-stage.yml@refs/heads/main'}
AUTHORITY = {**category.AUTHORITY, 'relevance_calibrated': False, 'duplicate_suggestions_authorized': False}
LIMITS = dict(aggregate_seconds=480, per_call_seconds=60, load_seconds=120, memory_bytes=6 * 1024**3,
              cpu_threads=3, max_tokens=2048, planned_calls=32)
METRICS = ('mrr', 'ndcg_at_4', 'recall_at_1', 'recall_at_2', 'recall_at_4')


def checked_sources():
    for root in (ROOT, CONSUMER):
        require(not subprocess.check_output(['git', '-C', str(root), 'status', '--porcelain',
                                             '--untracked-files=all']), 'ranking_stage_dirty_checkout')
    require(wave.checkout(CONSUMER, 'HEAD') == REVISION and wave.checkout(CONSUMER, 'HEAD^{tree}') == TREE,
            'ranking_stage_consumer_revision')
    return wave.checkout(ROOT, 'HEAD')


def context(event, environment, source):
    require(all(environment.get(key) == value for key, value in EXPECTED.items()), 'ranking_stage_manual_context')
    repo = event['repository']
    require(repo['id'] == 1255096671 and repo['full_name'] == EXPECTED['GITHUB_REPOSITORY']
            and repo['default_branch'] == 'main' and repo['visibility'] == 'public'
            and all(repo[key] is False for key in ('private', 'fork', 'archived')), 'ranking_stage_repository')
    require(event.get('inputs') in ({'execute_development': 'true'}, {'execute_development': True})
            and type(event['inputs']['execute_development']) in (str, bool), 'ranking_stage_dispatch')
    run = environment['GITHUB_RUN_ID']
    require(re.fullmatch('[1-9][0-9]*', run) and re.fullmatch('[a-f0-9]{40}', source)
            and source == environment['GITHUB_SHA'], 'ranking_stage_source')
    return dict(run_id=run, source=source, consumer=REVISION, consumer_tree=TREE, attempt=1,
                maximum_spend_usd=0, workflow=EXPECTED['GITHUB_WORKFLOW_REF'])


def development_families(inputs):
    families, ids, candidates = [], set(), set()
    for row in inputs['families']:
        require(row['partition'] in ('development', 'calibration', 'holdout'), 'ranking_stage_partition')
        if row['partition'] != 'development' or not row['candidates']:
            continue
        require(row['family_id'] not in ids and len(row['candidates']) == 4, 'ranking_stage_family')
        ids.add(row['family_id'])
        query = row['issues'][0]
        require(set(query) == {'case_id', 'title', 'body'}, 'ranking_stage_query')
        for item in row['candidates']:
            require(set(item) == {'candidate_id', 'title', 'body'} and item['candidate_id'] not in candidates,
                    'ranking_stage_candidate')
            candidates.add(item['candidate_id'])
        families.append(dict(family_id=row['family_id'], query={key: query[key] for key in ('title', 'body')},
                             candidates=row['candidates']))
    require(families, 'ranking_stage_empty')
    return families


def consumer_modules():
    sys.path.insert(0, str(CONSUMER / 'scripts'))
    import issue_prompt_registry as registry
    import issue_reranker_canary as canary
    import issue_reranker_native as native
    for module in (registry, canary, native):
        require(Path(module.__file__).resolve().parent == (CONSUMER / 'scripts').resolve(),
                'ranking_stage_module_location')
    return registry, canary, native


def plans():
    require(cpu.sha256(category.INPUTS) == category.INPUT_SHA256, 'ranking_stage_input_bytes')
    registry, canary, native = consumer_modules()
    condition, inputs, _ = canary.load_inputs()
    registered = registry.load_registry()
    variant, wording = registered['variants']['P08'], registered['wording']['reranker']
    require(wording['body_format'] == inputs['asset_manifest']['prompt']['body_format'], 'ranking_stage_body_format')
    result = {arm: [] for arm in ARMS}
    for family in development_families(cpu.read_json(category.INPUTS)):
        query = family['query']
        for item in family['candidates']:
            document = {key: item[key] for key in ('title', 'body')}
            pair_sha256 = digest_request(dict(query=query, document=document))
            for arm, panel in ARMS.items():
                body = wording['body_format'].format(instruction=wording['instructions'][panel],
                                                      query=native.render_issue(query, body_limit=16384),
                                                      document=native.render_issue(document, body_limit=4096))
                result[arm].append(dict(arm=arm, panel=panel, family_id=family['family_id'],
                                       candidate_id=item['candidate_id'], partition='development',
                                       pair_sha256=pair_sha256, variant_id=variant['id'],
                                       variant_version=variant['version'], variant_sha256=variant['sha256'],
                                       body=body, body_sha256=hashlib.sha256(body.encode()).hexdigest()))
    return result, condition, inputs


def verify_plan(arm, rows):
    require(arm in PLAN_HASHES and digest_request({'rows': rows}) == PLAN_HASHES[arm], 'ranking_stage_plan')
    require(len(rows) == 32 and len({row['family_id'] for row in rows}) == 8
            and len({row['candidate_id'] for row in rows}) == 32, 'ranking_stage_denominator')
    for row in rows:
        require(row['arm'] == arm and row['partition'] == 'development' and row['panel'] == ARMS[arm]
                and 0 < len(row['body'].encode()) <= 65536
                and hashlib.sha256(row['body'].encode()).hexdigest() == row['body_sha256'], 'ranking_stage_body')


def worker(work):
    require(EXECUTION_ENABLED, 'ranking_stage_execution_held')
    import resource
    report = cpu.read_json(work / 'receipt.json')
    arm = report['arm']
    require(arm in ARMS and report['condition'] == CONDITION and report['phase'] == 'preparing'
            and work.name == 'ranking-stage-' + arm + '-' + report['context']['run_id']
            and report['plan_sha256'] == PLAN_HASHES[arm] and report['limits'] == LIMITS
            and all(report[key] is False for key in AUTHORITY), 'ranking_stage_reservation')
    require(checked_sources() == report['context']['source'], 'ranking_stage_worker_source')
    inventory, _, _ = plans()
    rows = inventory[arm]
    verify_plan(arm, rows)
    require(cpu.read_json(work / 'plan.json') == {'rows': rows} and report['records'] == wave.pending(rows),
            'ranking_stage_reserved_plan')
    start = time.monotonic()
    report.update(phase='loading', runtime=dict(worker_started_monotonic=start, load_started_monotonic=start))
    cpu.checkpoint(work / 'receipt.json', report)
    try:
        report['initial_memory'] = wave.memory(work, report)
        wave.rankings(work, report, rows)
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


def verify_native_logits(record):
    """Accept only unchanged numeric strings emitted by the native float32 scorer."""
    try:
        wave.verify_logits(record)
        for field in ('yes_logit', 'no_logit', 'score'):
            native = struct.unpack('!f', struct.pack('!f', float(record[field])))[0]
            require(record[field] == repr(native), 'ranking_stage_native_float32')
    except (OverflowError, struct.error):
        require(False, 'ranking_stage_native_float32')


def received(work, arm, ctx, rows, condition, inputs):
    verify_plan(arm, rows)
    report, supervision = cpu.read_json(work / 'receipt.json'), cpu.read_json(work / 'supervision.json')
    runtime = condition['runtime_condition']
    runtime_digest = hashlib.sha256(json.dumps(runtime, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()
    require(report['context'] == ctx and report['arm'] == arm and report['condition'] == CONDITION
            and report['plan_sha256'] == PLAN_HASHES[arm] and report['input_sha256'] == category.INPUT_SHA256
            and report['status'] == 'completed' and report['limits'] == LIMITS
            and report['source_sha256'] == cpu.sha256(__file__) and all(report[key] is False for key in AUTHORITY)
            and report['service_unit'] == 'liquid-ranking-stage-' + arm + '-' + ctx['run_id'] + '.service'
            and supervision['unit'] == report['service_unit'] and supervision['status'] == 'passed'
            and supervision['cleanup_confirmed'] is True, 'ranking_stage_incomplete')
    require(cpu.read_json(work / 'plan.json') == {'rows': rows}, 'ranking_stage_saved_plan')
    require(report['runtime_condition'] == {**runtime, 'observed_packages': runtime['packages'],
                                           'condition_digest': runtime_digest, 'lock_bytes_verified_here': False}
            and report['install']['verified'] is True and report['install']['packages'] == runtime['packages']
            and report['install']['lock_sha256'] == runtime['lock_sha256']
            and report['install']['python_version'] == runtime['python_version']
            and report['install']['bootstrap_excluded'] == ['pip'], 'ranking_stage_runtime')
    manifest = inputs['asset_manifest']
    manifest_digest = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()
    require(report['model'] == {key: manifest[key] for key in ('model_id', 'revision')}
            and report['asset_verification']['model_bytes_verified'] is True
            and report['asset_verification']['metadata_bytes_verified'] is True
            and report['asset_verification']['manifest_sha256'] == manifest_digest
            and report['asset_verification']['verified_assets'] == {
                name: {key: asset[key] for key in ('bytes', 'sha256')} for name, asset in manifest['assets'].items()},
            'ranking_stage_assets')
    expected, records = wave.pending(rows), report['records']
    require(len(records) == len(expected) and all(record['status'] == 'validated'
            and all(record[key] == value for key, value in original.items() if key != 'status')
            for record, original in zip(records, expected, strict=True)), 'ranking_stage_records')
    clock = report['runtime']
    require(0 < clock['inference_completed_monotonic'] - clock['inference_started_monotonic'] <= 480,
            'ranking_stage_aggregate_time')
    tokens = cpu.read_json(work / 'tokenization.json')['records']
    require(len(tokens) == len(rows), 'ranking_stage_missing_tokens')
    token_counts = ('number', 'input_tokens', 'prefix_tokens', 'body_tokens', 'suffix_tokens')
    for i, (row, record, tok) in enumerate(zip(rows, records, tokens, strict=True)):
        verify_native_logits(record)
        text = manifest['prompt']['prefix'] + row['body'] + manifest['prompt']['suffix']
        require(type(tok) is dict and set(tok) == {*token_counts, 'encoding_digest', 'prompt_digest'}
                and all(type(tok[key]) is int and tok[key] > 0 for key in token_counts)
                and 0 < record['elapsed_seconds'] <= 60 and tok['number'] == i + 1
                and tok['input_tokens'] <= 2048
                and sum(tok[key] for key in ('prefix_tokens', 'body_tokens', 'suffix_tokens')) == tok['input_tokens']
                and type(tok['encoding_digest']) is str and re.fullmatch('[a-f0-9]{64}', tok['encoding_digest'])
                and tok['prompt_digest'] == hashlib.sha256(text.encode()).hexdigest(), 'ranking_stage_tokens')
    return report


def run(arm):
    require(EXECUTION_ENABLED, 'ranking_stage_execution_held')
    require(arm in ARMS, 'ranking_stage_arm')
    ctx = context(cpu.read_json(Path(os.environ['GITHUB_EVENT_PATH'])), os.environ, checked_sources())
    inventory, condition, inputs = plans()
    rows = inventory[arm]
    verify_plan(arm, rows)
    _, canary, _ = consumer_modules()
    temp = Path(os.environ['RUNNER_TEMP']).resolve()
    work = temp / ('ranking-stage-' + arm + '-' + ctx['run_id'])
    work.mkdir(mode=0o700, exist_ok=False)
    hardware = isolation.hardware_preflight(temp)
    report = dict(condition=CONDITION, arm=arm, plan_sha256=PLAN_HASHES[arm], input_sha256=category.INPUT_SHA256,
                  context=ctx, purpose='synthetic_ranking_development', source_sha256=cpu.sha256(__file__),
                  limits=LIMITS, service_unit='liquid-ranking-stage-' + arm + '-' + ctx['run_id'] + '.service',
                  parent_netns=hardware['parent_netns'], hardware=hardware, runtime={}, phase='preparing',
                  status='reserved', records=wave.pending(rows), qualification_status='unqualified', **AUTHORITY)
    cpu.checkpoint(work / 'plan.json', {'rows': rows}, exclusive=True)
    cpu.checkpoint(work / 'receipt.json', report, exclusive=True)
    try:
        require(hardware['passed'] and hardware['disk_free_bytes'] >= 6 * 1024**3, 'ranking_stage_headroom')
        canary.copy_bound_file(temp / 'ranking-install.json', work / 'install-report.json')
        report['install'] = canary.verify_install(inputs['runtime_lock'], cpu.read_json(work / 'install-report.json'),
                                                  condition['runtime_condition'])
        acquired = canary.acquire_assets(inputs['asset_manifest'], work / 'assets', receipt_path=work / 'assets.json')
        require(acquired['verified'] and isolation.hardware_preflight(work)['passed'], 'ranking_stage_acquisition')
        cpu.checkpoint(work / 'receipt.json', report)
        try:
            subprocess.run(isolation.service_command(report['service_unit'], work, ROOT, Path(sys.executable), os.getuid()),
                           capture_output=True, timeout=20, check=True)
        finally:
            supervision = isolation.monitor_service(report['service_unit'], work)
            require(supervision['status'] == 'passed', 'ranking_stage_supervision')
        received(work, arm, ctx, rows, condition, inputs)
    except Exception as error:
        current = cpu.read_json(work / 'receipt.json')
        current.update(status='failed', collection_failure=type(error).__name__)
        cpu.checkpoint(work / 'receipt.json', current)
        raise
    finally:
        files = {path.name: cpu.sha256(path) for path in sorted(work.iterdir()) if path.is_file()}
        cpu.checkpoint(work / 'manifest.json', dict(condition=CONDITION, files=files, **AUTHORITY), exclusive=True)


def references(manifest, families):
    expected = {family['family_id'] + '-R': family for family in families}
    require(expected.keys() <= set(manifest['partitions']['development']), 'ranking_stage_reference_partition')
    result, seen = {}, set()
    for case in manifest['cases']:
        if case['case_id'] not in expected:
            continue
        family = expected[case['case_id']]
        query = family['query']
        ids = [row['candidate_id'] for row in family['candidates']]
        require(case['case_id'] not in seen and case['groups']['family'] == family['family_id']
                and case['input'] == query['title'] + '\n\n' + query['body']
                and [row['candidate_id'] for row in case['candidates']] == ids
                and set(case['reference']) == set(ids), 'ranking_stage_reference_binding')
        for original, reference in zip(family['candidates'], case['candidates'], strict=True):
            require(reference['text'] == original['title'] + '\n\n' + original['body'], 'ranking_stage_reference_text')
        require(all(type(value) is int and value in (0, 1) for value in case['reference'].values()),
                'ranking_stage_binary_relevance')
        result.update(case['reference'])
        seen.add(case['case_id'])
    require(seen == expected.keys(), 'ranking_stage_missing_reference')
    return result


def lexical_scores(families, terms):
    result = {}
    for family in families:
        query = terms((family['query']['title'] + '\n' + family['query']['body']).casefold())
        for candidate in family['candidates']:
            document = terms((candidate['title'] + '\n' + candidate['body']).casefold())
            union = query | document
            result[candidate['candidate_id']] = Fraction(len(query & document), len(union)) if union else Fraction(0)
    return result


def rank_family(family, scores, targets):
    ids = [row['candidate_id'] for row in family['candidates']]
    require(len(ids) == len(set(ids)) == 4 and set(ids) <= targets.keys()
            and all(type(targets[key]) is int and targets[key] in (0, 1) for key in ids), 'ranking_stage_pool')
    observed = [key for key in ids if scores.get(key) is not None]
    require(all(type(scores[key]) in (int, float, Fraction, Decimal) and math.isfinite(float(scores[key]))
                for key in observed), 'ranking_stage_score')
    positive = [key for key in ids if targets[key]]
    ranked = sorted(ids, key=lambda key: scores[key], reverse=True) if len(observed) == 4 else None
    tied = {}
    if ranked is not None:
        for key in ids:
            tied.setdefault(scores[key], []).append(key)
    top_tied = len(tied[scores[ranked[0]]]) > 1 if ranked else None
    result = dict(complete=ranked is not None, planned_candidates=4, observed_candidates=len(observed),
                  has_reference_match=bool(positive), relevant_candidates=len(positive), ranking=ranked,
                  tie_groups=[keys for keys in tied.values() if len(keys) > 1], top_tied=top_tied,
                  unique_winner=ranked[0] if ranked and not top_tied else None,
                  **dict.fromkeys(METRICS))
    if ranked is not None and positive:
        result['mrr'] = 1 / min(ranked.index(key) + 1 for key in positive)
        for k in (1, 2, 4):
            result['recall_at_' + str(k)] = sum(targets[key] for key in ranked[:k]) / len(positive)
        dcg = math.fsum(targets[key] / math.log2(i + 2) for i, key in enumerate(ranked))
        ideal = math.fsum(1 / math.log2(i + 2) for i in range(len(positive)))
        result['ndcg_at_4'] = dcg / ideal
    return result


def rank_summary(families, scores, targets):
    all_ids = [row['candidate_id'] for family in families for row in family['candidates']]
    require(len(set(all_ids)) == len(all_ids) and set(scores) <= set(all_ids), 'ranking_stage_score_inventory')
    rows = {family['family_id']: rank_family(family, scores, targets) for family in families}
    positive = [row for row in rows.values() if row['has_reference_match']]
    negative = [row for row in rows.values() if not row['has_reference_match']]
    metrics = {}
    for metric in METRICS:
        values = [row[metric] for row in positive if row[metric] is not None]
        total, count, planned = math.fsum(values), len(values), len(positive)
        metrics[metric] = dict(planned=planned, observed=count, missing=planned - count,
                               observed_mean=total / count if count else None,
                               all_planned_failure_zero_mean=total / planned if planned else None,
                               frozen_mean_bounds=[total / planned, (total + planned - count) / planned] if planned else None)
    return dict(planned_families=len(families), planned_candidates=len(all_ids),
                observed_candidates=sum(row['observed_candidates'] for row in rows.values()),
                positive_pools=len(positive), families=rows, metrics=metrics,
                no_match=dict(planned=len(negative), complete=sum(row['complete'] for row in negative),
                              ranking_quality_applicable=False, threshold_or_abstention_evaluated=False),
                tie_rule='descending_score_then_frozen_input_order; ties_disclosed_no_unique_winner',
                retrieval_recall_measured=False)


def verify_manifest(directory):
    manifest = cpu.read_json(directory / 'manifest.json')
    files = manifest['files']
    require(type(files) is dict and {'receipt.json', 'plan.json', 'supervision.json', 'tokenization.json',
                                    'install-report.json', 'assets.json'} <= set(files)
            and manifest['condition'] == CONDITION
            and all(manifest[key] is False for key in AUTHORITY)
            and all(type(name) is str and re.fullmatch('[A-Za-z0-9_.-]+', name)
                    and type(digest) is str and re.fullmatch('[a-f0-9]{64}', digest)
                    for name, digest in files.items()), 'ranking_stage_manifest')
    for name, digest in files.items():
        path = directory / name
        require(path.is_file() and not path.is_symlink() and cpu.sha256(path) == digest, 'ranking_stage_evidence_digest')
    require({path.name for path in directory.iterdir()} == set(files) | {'manifest.json'}, 'ranking_stage_evidence_inventory')


def evaluate(work):
    ctx = context(cpu.read_json(Path(os.environ['GITHUB_EVENT_PATH'])), os.environ, checked_sources())
    inventory, condition, inputs = plans()
    for arm, rows in inventory.items():
        verify_plan(arm, rows)
    require(cpu.sha256(category.REFERENCES) == category.REFERENCE_SHA256, 'ranking_stage_reference_bytes')
    families = development_families(cpu.read_json(category.INPUTS))
    targets = references(cpu.read_json(category.REFERENCES), families)
    import issue_prompt_panel_evaluation as existing
    import systemone_issue_inventory as lexical
    for module in (existing, lexical):
        require(Path(module.__file__).resolve().parent == (CONSUMER / 'scripts').resolve(), 'ranking_stage_evaluator_location')
    ranking = {'lexical': rank_summary(families, lexical_scores(families, lexical._terms), targets)}
    resources, evidence = {}, {}
    for arm, rows in inventory.items():
        directory = work / ('ranking-stage-' + arm + '-' + ctx['run_id'] + '-1')
        scores = {}
        resources[arm] = dict(input_tokens=None, output_tokens=None, request_latency_seconds=None,
                              process_cpu_seconds=None, peak_cgroup_memory_bytes=None, peak_process_tree_rss_bytes=None,
                              monetary_cost_usd=None, maximum_permitted_spend_usd=0)
        evidence[arm] = dict(status='missing', reason='artifact_missing')
        if directory.is_dir():
            evidence[arm] = dict(status='invalid', reason='unverified_arm')
            try:
                verify_manifest(directory)
                report = received(directory, arm, ctx, rows, condition, inputs)
                scores = {row['candidate_id']: Decimal(row['score']) for row in report['records']}
                tokens = cpu.read_json(directory / 'tokenization.json')['records']
                supervision = cpu.read_json(directory / 'supervision.json')
                resources[arm].update(input_tokens=sum(row['input_tokens'] for row in tokens), output_tokens=0,
                                      request_latency_seconds=[row['elapsed_seconds'] for row in report['records']],
                                      process_cpu_seconds=report.get('process_cpu_seconds'),
                                      peak_cgroup_memory_bytes=supervision.get('observed_cgroup_peak_bytes'),
                                      peak_process_tree_rss_bytes=supervision.get('observed_peak_rss_bytes'))
                evidence[arm] = dict(status='validated', receipt_sha256=cpu.sha256(directory / 'receipt.json'),
                                     manifest_sha256=cpu.sha256(directory / 'manifest.json'))
            except (OSError, KeyError, TypeError, ValueError) as error:
                scores = {}
                evidence[arm]['reason'] = type(error).__name__
        ranking[arm] = rank_summary(families, scores, targets)
        ranking[arm]['counts'] = dict.fromkeys(('validated', 'invalid', 'missing'), 0)
        ranking[arm]['counts'][evidence[arm]['status']] = 32
    groups = {key: key for key, row in ranking['lexical']['families'].items() if row['has_reference_match']}
    comparisons = {}
    for old, new in (('lexical', 'r00'), ('lexical', 'r02'), ('r00', 'r02')):
        comparisons[new + '_vs_' + old] = {}
        for metric in METRICS:
            prior = {key: ranking[old]['families'][key][metric] for key in groups}
            current = {key: ranking[new]['families'][key][metric] for key in groups}
            result = existing.paired_difference(prior, current, groups) if groups else None
            if result is not None:
                result['protocol_timing'] = 'prespecified_before_this_ranking_stage_collection'
                common = [key for key in groups if prior[key] is not None and current[key] is not None]
                result.update(improvements=sum(current[key] > prior[key] for key in common),
                              regressions=sum(current[key] < prior[key] for key in common))
            comparisons[new + '_vs_' + old][metric] = result
    return dict(condition=CONDITION, context=ctx, input_sha256=category.INPUT_SHA256,
                reference_sha256=category.REFERENCE_SHA256, metric_implementation_sha256=cpu.sha256(__file__),
                paired_helper_sha256=cpu.sha256(existing.__file__), lexical_helper_sha256=cpu.sha256(lexical.__file__),
                protocol='development_fixed_pool_ranking_v1', planned_native_scores=64,
                score_semantics='qwen_float32_final_token_yes_minus_no_logits; not_probabilities',
                lexical_baseline='full_title_and_body_casefolded_existing_stopword_token_Jaccard_exact_fraction',
                ranking=ranking, paired=comparisons, resources=resources, evidence=evidence,
                qualification_status='unqualified',
                limitations=['Eight authored development pools; AI-adjudicated labels, no human validity claim',
                             'Fixed pools measure ranking only; candidate retrieval recall is unavailable',
                             'No-match controls do not imply abstention without a separately qualified threshold',
                             'Descriptive complete-pair family bootstrap; no verified independence or multiplicity correction',
                             'No calibration, holdout, operational eligibility, promotion or production admission'], **AUTHORITY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'requirements', 'worker', 'evaluate', *ARMS))
    parser.add_argument('--work', type=Path)
    args = parser.parse_args()
    if args.action == 'worker':
        require(args.work is not None and args.work.is_absolute(), 'ranking_stage_work')
        worker(args.work)
    elif args.action in ('plan', 'requirements'):
        checked_sources()
        inventory, _, inputs = plans()
        for arm, rows in inventory.items():
            verify_plan(arm, rows)
        if args.action == 'requirements':
            print(consumer_modules()[1].requirements(inputs['runtime_lock']), end='')
        else:
            print(json.dumps(dict(condition=CONDITION, execution_enabled=EXECUTION_ENABLED, plan_sha256=PLAN_HASHES,
                                  planned_native_scores=64, input_sha256=category.INPUT_SHA256,
                                  qualification_status='unqualified', **AUTHORITY)))
    elif args.action == 'evaluate':
        require(args.work is not None and args.work.is_absolute(), 'ranking_stage_evidence')
        print(json.dumps(evaluate(args.work), sort_keys=True, allow_nan=False))
    else:
        run(args.action)


if __name__ == '__main__':
    main()
