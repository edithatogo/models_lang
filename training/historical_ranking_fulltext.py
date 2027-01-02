"""Additive Actions-only historical ranking diagnostic; no inference or admission."""
from __future__ import annotations

import argparse
from decimal import Decimal
from fractions import Fraction
import importlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from models_lang_decisions.contract import digest_request, require
from training import prompt_ranking_stage as ranking
from training.decision_models import d03_wave_replay as replay

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'd03-wave-52557266059-v1'
VERSION = '1.0.0'
PANELS = ('R00', 'R01', 'R02', 'R03')
METRICS = ('rank_one', *ranking.METRICS)
EVIDENCE = 'conductor/tracks/qualification-system_20261229/evidence/prompt-receiving-20261230/run-52572931483/'
DATASET = 'catalog/datasets/d03-multicandidate-development-20261229/source/'
BINDINGS = {
    'inputs': (DATASET + 'inputs.json', 16873, 'a19ea31ecf8e5569cefbe341c5fc819030db4e23f75cc6b26c0db24c8b0d4eb2'),
    'reference': (DATASET + 'draft-reference.json', 5058, '3f5203fe7192b018d65df56a54a0ed3127f9fab707c17a112a356114215f1728'),
    'wave': (EVIDENCE + 'saved-wave.json', 551974, '000507b518b8eabf64fcc937add57ef626dfbebde482daf4bc58cd99fc4e35a5'),
    'historical_report': (EVIDENCE + 'raw-evaluation.json', 302372, 'c4a3f9ab7f2f07441c66f2fa72f206c1dc2ca258e77183a9b832e23aba759aca'),
    'analysis_manifest': (EVIDENCE + 'analysis-manifest.json', 6000, 'd26b149193b6c7882aa3a3ed31f196814dd11d87fb88bfdf73e0fc20f1d08058'),
    'evaluator_identity': (EVIDENCE + 'evaluator-identity.json', 202, 'a4306736319ac3811b6210af9a5c25162f157acfc3291af5168b75319540f8c7'),
}
DENOMINATORS = dict(planned_families=16, planned_candidates=64, planned_panels=4, planned_native_scores=256)
FALSE_CLAIMS = dict.fromkeys(('model_executed_here', 'inference_authorized', 'qualification_admitted',
                              'write_authorized', 'promotion_authorized', 'threshold_change_authorized',
                              'independently_adjudicated', 'held_out', 'retrieval_recall_measured',
                              'conditional_cascade_benefit_evaluated', 'confirmatory_analysis',
                              'multiplicity_adjusted', 'provenance_authenticated_here'), False)


def read_bound(path, binding):
    require(type(binding['bytes']) is int and 0 < binding['bytes'] <= replay.MAX_MEMBER_BYTES
            and path.is_file() and not path.is_symlink() and path.stat().st_size == binding['bytes'],
            'historical_input_identity')
    with path.open('rb') as stream:
        raw = stream.read(binding['bytes'] + 1)
    require(len(raw) == binding['bytes'] and replay.digest(raw) == binding['sha256'], 'historical_input_identity')
    return raw


def consumer_helpers(consumer):
    consumer = consumer.resolve()
    require(not consumer.is_relative_to(ROOT), 'historical_consumer_location')
    replay.verify_evaluator(consumer)
    scripts = consumer / 'scripts'
    sys.path.insert(0, str(scripts))
    evaluation = importlib.import_module('issue_prompt_panel_evaluation')
    for name in ('issue_prompt_panel_evaluation', 'merge_conflict_models', *evaluation.COMPONENT_SHA256):
        module = sys.modules.get(name)
        if module is not None:
            require(Path(module.__file__).resolve() == scripts / (name + '.py'), 'historical_helper_location')
    return {'evaluation': evaluation}


def native_scores(families, records):
    expected = [(candidate['candidate_id'], panel,
                 digest_request({'query': family['query'], 'document': {key: candidate[key] for key in ('title', 'body')}}))
                for family in families for candidate in family['candidates'] for panel in PANELS]
    require(type(records) is list and len(records) == len(expected), 'historical_native_denominator')
    scores = {panel: {} for panel in PANELS}
    for row, (candidate, panel, pair_digest) in zip(records, expected, strict=True):
        require(type(row) is dict and row['id'] == candidate and row['panel'] == panel
                and row['pair_sha256'] == pair_digest and row['status'] == 'validated'
                and replay.number(row['elapsed_seconds'], upper=60), 'historical_native_binding')
        ranking.verify_native_logits(row)
        scores[panel][candidate] = Decimal(row['score'])
    return scores


def reference_targets(families, reference):
    require(reference['label_origin'] == 'author_proposed_not_independently_adjudicated'
            and reference['independently_adjudicated'] is False and reference['held_out'] is False,
            'historical_reference_boundary')
    family_ids = [row['family_id'] for row in families]
    require(len(set(family_ids)) == len(families) and set(family_ids) == set(reference['families']),
            'historical_reference_inventory')
    targets = {}
    for family in families:
        ids = [row['candidate_id'] for row in family['candidates']]
        declared = reference['families'][family['family_id']]
        require(len(ids) == len(set(ids)) == 4 and not set(ids) & targets.keys()
                and set(declared['relations']) == set(ids)
                and declared['review_status'] == 'pending_independent_adjudication'
                and all(value in ('same_outcome_same_scope', 'related_distinct', 'broader_or_narrower', 'unrelated')
                        for value in declared['relations'].values()), 'historical_reference_relations')
        targets.update({key: int(declared['relations'][key] == 'same_outcome_same_scope') for key in ids})
    return targets


def title_scores(families, terms):
    scores = {}
    for family in families:
        query = terms(' '.join(family['query']['title'].casefold().split()))
        for candidate in family['candidates']:
            document = terms(' '.join(candidate['title'].casefold().split()))
            union = query | document
            scores[candidate['candidate_id']] = Fraction(len(query & document), len(union)) if union else Fraction(0)
    return scores


def analyse(families, targets, native, terms, paired):
    require(set(native) == set(PANELS), 'historical_panel_inventory')
    scores = {'title_lexical': title_scores(families, terms),
              'fulltext_lexical': ranking.lexical_scores(families, terms), **native}
    systems = {name: ranking.rank_summary(families, values, targets) for name, values in scores.items()}
    for result in systems.values():
        for row in result['families'].values():
            row['rank_one'] = float(targets[row['ranking'][0]]) if row['complete'] and row['has_reference_match'] else None
        values = [row['rank_one'] for row in result['families'].values() if row['has_reference_match']]
        observed = [value for value in values if value is not None]
        total, planned = math.fsum(observed), len(values)
        result['metrics']['rank_one'] = dict(planned=planned, observed=len(observed), missing=planned - len(observed),
            observed_mean=total / len(observed) if observed else None,
            all_planned_failure_zero_mean=total / planned if planned else None,
            frozen_mean_bounds=[total / planned, (total + planned - len(observed)) / planned] if planned else None)
    groups = {key: key for key, row in systems['title_lexical']['families'].items() if row['has_reference_match']}
    comparisons = {}
    for old, new in [('title_lexical', 'fulltext_lexical'),
                     *((baseline, panel) for panel in PANELS for baseline in ('title_lexical', 'fulltext_lexical'))]:
        comparisons[new + '_vs_' + old] = {}
        for metric in METRICS:
            prior = {key: systems[old]['families'][key][metric] for key in groups}
            current = {key: systems[new]['families'][key][metric] for key in groups}
            result = paired(prior, current, groups) if groups else None
            if result is not None:
                complete = [key for key in groups if prior[key] is not None and current[key] is not None]
                result.update(improvements=sum(current[key] > prior[key] for key in complete),
                              regressions=sum(current[key] < prior[key] for key in complete),
                              unchanged=sum(current[key] == prior[key] for key in complete),
                              family_differences={key: dict(baseline=prior[key], challenger=current[key],
                                  difference=current[key] - prior[key] if key in complete else None) for key in groups})
            comparisons[new + '_vs_' + old][metric] = result
    return dict(systems=systems, comparisons=comparisons)


def verify_historical_parity(systems, original):
    fields = ('complete', 'planned_candidates', 'observed_candidates', 'has_reference_match',
              'ranking', 'tie_groups', 'top_tied', 'unique_winner', 'rank_one', 'mrr')
    require(set(original) == {'lexical', *PANELS}, 'historical_comparator_inventory')
    for name in ('title_lexical', *PANELS):
        prior, current = original['lexical' if name == 'title_lexical' else name], systems[name]
        require(set(prior['families']) == set(current['families']), 'historical_family_parity')
        for key, row in current['families'].items():
            old = prior['families'][key]
            require(all(old[field] == row[field] for field in fields) and old['ndcg'] == row['ndcg_at_4'],
                    'historical_family_parity')
        for old, new in (('rank_one', 'rank_one'), ('mrr', 'mrr'), ('ndcg', 'ndcg_at_4')):
            require(all(prior['metrics'][old][field] == current['metrics'][new][field]
                        for field in ('planned', 'observed', 'missing', 'observed_mean', 'frozen_mean_bounds')),
                    'historical_metric_parity')
        require(all(prior['no_match'][key] == current['no_match'][key]
                    for key in ('planned', 'complete', 'ranking_quality_applicable')), 'historical_no_match_parity')


def load_inputs(consumer):
    evaluation = consumer_helpers(consumer)['evaluation']
    values, bindings = {}, {}
    for key, (name, size, digest) in BINDINGS.items():
        bindings[key] = dict(path=name, bytes=size, sha256=digest)
        try:
            values[key] = json.loads(read_bound(ROOT / name, bindings[key]))
        except (ValueError, OSError):
            raise ValueError('historical_input_identity_' + key) from None
    require(values['evaluator_identity'] == replay.evaluator_pin(), 'historical_evaluator_identity')
    manifest = values['analysis_manifest']
    require(manifest['profile'] == PROFILE and manifest['analysis_run_id'] == '52572931483'
            and manifest['analysis_run_attempt'] == 1 and manifest['new_model_calls'] == 0,
            'historical_analysis_identity')
    for key in ('wave', 'historical_report', 'evaluator_identity'):
        binding = bindings[key]
        require(manifest['files'][binding['path'][len(EVIDENCE):]] ==
                {field: binding[field] for field in ('bytes', 'sha256')}, 'historical_analysis_binding')
    families, reference = evaluation._references()
    require(values['inputs'] == dict(schema_version=1, scope='authored_synthetic_benign_development_only',
                                    execution_enabled=False, families=families)
            and values['reference'] == reference and len(families) == 16, 'historical_population')
    targets = reference_targets(families, reference)
    envelope = values['wave']
    evaluation._validate(envelope)
    profile = replay.PROFILES[PROFILE]
    require(envelope['source'] == dict(repository='edithatogo/models_lang', revision=profile['source'],
                run_id=profile['run_id'], attempt=profile['attempt'], consumer_revision=replay.wave.REVISION)
            and envelope['imports']['profile'] == PROFILE, 'historical_native_source')
    binding = profile['archives']['pairs']
    require(envelope['imports']['archives']['pairs']['expected'] == binding
            and envelope['imports']['archives']['pairs']['status'] == 'verified'
            and manifest['files']['archives/pairs.zip'] == {key: binding[key] for key in ('bytes', 'sha256')},
            'historical_archive_binding')
    archive = ROOT / EVIDENCE / 'archives/pairs.zip'
    files = replay.verified_archive(archive, binding)
    prefix = 'd03-wave-rank-' + profile['run_id'] + '/'
    rank_files = {name[len(prefix):]: raw for name, raw in files.items() if name.startswith(prefix)}
    replay.verify_manifest(rank_files)
    receipt, supervision = (json.loads(rank_files[name]) for name in ('receipt.json', 'supervision.json'))
    part = envelope['parts']['rank']
    require(part['status'] == 'passed' and part['execution_verified'] is True
            and part['receipt_sha256'] == replay.digest(rank_files['receipt.json'])
            and receipt['status'] == 'completed' and supervision['status'] == 'passed'
            and supervision['cleanup_confirmed'] is True, 'historical_native_not_verified')
    plans = [{key: row[key] for key in evaluation.PLAN_FIELDS['rank']} for row in part['records']]
    require(replay.saved_rows('rank', plans, receipt['records']) == part['records'], 'historical_original_scores')
    bindings['original_archive'] = dict(path=archive.relative_to(ROOT).as_posix(),
                                        **{key: binding[key] for key in ('bytes', 'sha256', 'artifact_id')})
    return families, targets, native_scores(families, part['records']), values['historical_report'], evaluation, bindings, envelope


def context(event, environment, source):
    repository = event['repository']
    require(environment.get('GITHUB_ACTIONS') == 'true'
            and environment.get('GITHUB_REPOSITORY') == 'edithatogo/models_lang'
            and environment.get('GITHUB_REPOSITORY_ID') == '1255096671'
            and repository['id'] == 1255096671 and repository['full_name'] == 'edithatogo/models_lang'
            and repository['visibility'] == 'public' and repository['private'] is False
            and repository['fork'] is False and environment.get('RUNNER_ENVIRONMENT') == 'github-hosted'
            and environment.get('RUNNER_OS') == 'Linux'
            and environment.get('GITHUB_EVENT_NAME') in ('pull_request', 'push', 'workflow_dispatch')
            and environment.get('GITHUB_WORKFLOW') == 'Offline validation', 'historical_actions_context')
    require(re.fullmatch('[a-f0-9]{40}', source) and source == environment['GITHUB_SHA']
            and re.fullmatch('[1-9][0-9]*', environment['GITHUB_RUN_ID'])
            and re.fullmatch('[1-9][0-9]*', environment['GITHUB_RUN_ATTEMPT'])
            and environment['GITHUB_WORKFLOW_REF'].startswith(
                'edithatogo/models_lang/.github/workflows/offline-tests.yml@refs/'), 'historical_actions_identity')
    return dict(source_revision=source, run_id=environment['GITHUB_RUN_ID'],
                run_attempt=int(environment['GITHUB_RUN_ATTEMPT']), event=environment['GITHUB_EVENT_NAME'],
                ref=environment['GITHUB_REF'], workflow_ref=environment['GITHUB_WORKFLOW_REF'])


def run(consumer, output):
    require(os.environ.get('GITHUB_ACTIONS') == 'true', 'historical_actions_only')
    require(not subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=all']),
            'historical_source_dirty')
    source = replay.wave.checkout(ROOT, 'HEAD')
    ctx = context(json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_bytes()), os.environ, source)
    output = output.resolve()
    require(output.is_relative_to(Path(os.environ['RUNNER_TEMP']).resolve()) and not output.is_relative_to(ROOT),
            'historical_output_location')
    output.mkdir(mode=0o700, exist_ok=False)
    report = dict(schema_version=1, protocol_id='historical-ranking-fulltext', protocol_version=VERSION,
                  status='held', context=ctx, denominators=dict(DENOMINATORS), analysis=None,
                  expected_input_bindings={**{key: dict(path=name, bytes=size, sha256=digest)
                      for key, (name, size, digest) in BINDINGS.items()},
                      'original_archive': dict(path=EVIDENCE + 'archives/pairs.zip',
                          **{key: replay.PROFILES[PROFILE]['archives']['pairs'][key] for key in ('bytes', 'sha256')})},
                  historical_parity_verified=False, new_model_calls=0, usable_native_scores=0,
                  qualification_status='unqualified', scope='authored_synthetic_development_only',
                  label_origin='author_proposed_not_independently_adjudicated',
                  analysis_timing='development_analysis_specified_after_collection',
                  score_semantics='qwen_float32_final_token_yes_minus_no_logits; not_probabilities',
                  diagnostic_source_sha256=replay.cpu.sha256(__file__),
                  helper_sha256={name: replay.cpu.sha256(module.__file__) for name, module in
                                 (('ranking', ranking), ('saved_wave_replay', replay))}, **FALSE_CLAIMS)
    started_wall, started_cpu = time.perf_counter(), time.process_time()
    try:
        families, targets, scores, original, evaluation, bindings, envelope = load_inputs(consumer)
        analysis = analyse(families, targets, scores, evaluation._terms, evaluation.paired_difference)
        verify_historical_parity(analysis['systems'], original['pilot']['ranking'])
        report.update(status='completed', analysis=analysis, historical_parity_verified=True, usable_native_scores=256,
                      input_bindings=bindings, evaluator=replay.evaluator_pin(), historical_native_source=envelope['source'],
                      historical_native_status={key: envelope['parts']['rank'][key] for key in
                                                ('status', 'execution_verified', 'receipt_sha256')},
                      native_model_identity=envelope['parts']['rank']['resources']['model'],
                      native_runtime_identity=envelope['parts']['rank']['resources']['runtime_condition'])
    except (ValueError, TypeError, KeyError, OSError, OverflowError, ImportError, subprocess.SubprocessError) as error:
        report['failure'] = dict(type=type(error).__name__, reason=str(error)
                                 if re.fullmatch('[a-z_]{1,100}', str(error)) else type(error).__name__)
    resources = dict(wall_seconds=time.perf_counter() - started_wall,
                     process_cpu_seconds=time.process_time() - started_cpu, process_peak_rss_bytes=None,
                     timing_scope='input_verification_and_comparison', process_cpu_includes_children=False,
                     peak_memory_scope='whole_diagnostic_process_lifetime', peak_memory_method=None,
                     model_token_usage=None, monetary_cost_usd=None)
    try:
        import resource
        if sys.platform == 'linux':
            resources.update(process_peak_rss_bytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024,
                             peak_memory_method='linux_resource_ru_maxrss_kib_to_bytes')
    except ImportError:
        pass
    report['analysis_resources'] = resources
    replay._write(output, 'report.json', replay.encode(report))
    replay._write(output, 'manifest.json', replay.encode(dict(protocol_id=report['protocol_id'], protocol_version=VERSION,
        context=ctx, files={'report.json': {'sha256': replay.cpu.sha256(output / 'report.json'),
                                         'bytes': (output / 'report.json').stat().st_size}}, **FALSE_CLAIMS)))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--consumer', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    return 0 if run(args.consumer, args.output)['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
