"""Prepare the exact received D03 run for the existing consumer, without inference.

This is a receipt bridge for one immutable public synthetic run. It does not
implement an evaluator, authorize a model call or qualify a task.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

RUN_ID = '52467004338'
SOURCE = '5283a57a15b4ccd49cf71257a57f9d15f67b8011'
CONSUMER = 'f295b29315cc1763f73ed2d7b05212f6ed9cc52d'
ARCHIVE_SHA256 = '29e79cb1cb99262d1ac451c381d2b415d8b0d2c08fe29f70d15d306b51820372'
ARCHIVE_BYTES = 87356
COLLECTION_SHA256 = 'd88f232170440f806bc0b6c00912aba92a6a6ae61a450ccd580d35c776856d6f'
BUNDLE_FILE_SHA256 = '7e573e3fd0bc7152b6b7533cadbad60b4d0eaa3b6ff4f8dc80d82712e122fc5f'
MEMBERS = frozenset(('assets.json', 'bundle.json', 'input-bundle.json',
                     'input-collection.json', 'input-manifest.json', 'input-preflight.json',
                     'input-protocol.json', 'metadata.json', 'native-run.json', 'receipt.json',
                     'server.log', 'summary.json', 'supervision.json', 'tokenization.json',
                     'worker.log', 'manifest.json'))


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value, *, sort=True):
    return json.dumps(value, sort_keys=sort, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')


def verified_archive(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size == ARCHIVE_BYTES,
         'archive_identity')
    with path.open('rb') as stream:
        raw = stream.read(ARCHIVE_BYTES + 1)
    need(digest(raw) == ARCHIVE_SHA256, 'archive_identity')
    # Read rather than extract: flat, fixed names only; cap expansion before read.
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        need(len(infos) == len(MEMBERS) and {x.filename for x in infos} == MEMBERS,
             'archive_inventory')
        need(all(0 <= x.file_size <= 1048576 for x in infos), 'archive_member_size')
        files = {name: archive.read(name) for name in sorted(MEMBERS)}
    manifest = json.loads(files['manifest.json'])
    need(set(manifest['files']) == MEMBERS - {'manifest.json'}, 'manifest_inventory')
    for name, binding in manifest['files'].items():
        need(binding == {'bytes': len(files[name]), 'sha256': digest(files[name])}, 'member_identity')
    return files


def prepare(path, output):
    files = verified_archive(path)

    def load(name):
        return json.loads(files[name])

    collection = load('input-collection.json')
    bundle = load('bundle.json')
    run, receipt, summary = (load(name) for name in ('native-run.json', 'receipt.json', 'summary.json'))
    supervision, tokenization = load('supervision.json'), load('tokenization.json')
    identity = collection['native_identity']
    need(collection['collection_sha256'] == COLLECTION_SHA256 and
         digest(encode({k: v for k, v in collection.items() if k != 'collection_sha256'})) == COLLECTION_SHA256 and
         collection['source_revision'] == CONSUMER and
         collection['counts'] == {'cases': 14, 'requests': 10, 'questions': 111,
                                  'controls': 4, 'candidate_pairs': 1}, 'collection_identity')
    need(files['bundle.json'] == files['input-bundle.json'] and
         digest(files['bundle.json']) == BUNDLE_FILE_SHA256, 'bundle_identity')
    need(summary['status'] == supervision['status'] == 'passed' and
         summary['source_sha'] == SOURCE and receipt['status'] == 'completed' and
         receipt['phase'] == 'worker_complete' and run['execution_mode'] == 'live' and
         run['inference_executed'] is True and run['attempted_requests'] == run['valid_responses'] == 10,
         'native_completion')
    context = run['provenance']['runner_context']
    need(context == receipt['runner_context'] and context['run_id'] == RUN_ID and
         context['checked_out_source_sha'] == context['reviewed_source_sha'] == SOURCE and
         run['admission'] == receipt['admission'] and
         run['admission']['tokenization'] == tokenization and
         run['runtime']['reference_sha256'] == identity['runtime_sha256'], 'native_binding')
    need(supervision['cleanup_confirmed'] is True and supervision['terminal_memory']['verified'] is True and
         supervision['before_stop_properties']['ExecMainStatus'] == '0' and
         supervision['before_stop_properties']['ExecMainCode'] == '1' and
         supervision['before_stop_properties']['Result'] == 'success' and
         receipt['server_cleanup']['status'] == 'passed', 'terminal_evidence')
    peak = supervision['terminal_memory']['memory_peak_bytes']
    need(0 < peak <= receipt['budgets']['resident_limit_bytes'] == 6 * 1024**3 and
         all(supervision['terminal_memory']['memory_events'][k] == 0 for k in ('oom', 'oom_kill')),
         'resource_evidence')
    rows, answer_count, input_tokens = {}, 0, 0
    output_files = {'native-run.json': files['native-run.json'], 'collection.json': files['input-collection.json']}
    for source, observed, durable, tokens in zip(bundle['requests'], run['records'], receipt['records'],
                                                tokenization['records'], strict=True):
        case = source['case_id']
        need(re.fullmatch(r'[a-z0-9_]{1,80}', case) and case not in rows and case in collection['requests'],
             'case_identity')
        expected = collection['requests'][case]
        request = encode(source['request'], sort=False)
        request_hash = digest(request)
        need(request == expected['request_utf8'].encode() and request_hash == expected['request_sha256'] and
             all(row['case_id'] == case and row['request_sha256'] == request_hash
                 for row in (source, observed, durable, tokens)), 'request_binding')
        response = observed['raw_response']
        need(observed['status'] == durable['status'] == 'response' and
             observed['response'] == response == durable['raw_response'] and
             observed['normalized'] == durable['normalized'] and response['model'] == identity['model_alias'],
             'response_binding')
        questions = list(source['request']['questions'])
        need(list(observed['normalized']['answers']) == questions and
             set(response['answers']) == set(questions) and
             [q['name'] for q in tokens['questions']] == questions and
             sum(q['token_count'] for q in tokens['questions']) == tokens['complete_input_tokens'] ==
             response['usage']['input_tokens'] <= 8192 and response['usage']['output_tokens'] == 0,
             'answer_token_binding')
        answer_count += len(questions)
        input_tokens += response['usage']['input_tokens']
        envelope = {'schema_version': 2, 'evidence_kind': 'native_issue_triage_response', 'identity': identity,
                    'request_sha256': request_hash, 'snapshot_sha256': expected['snapshot_sha256'],
                    'policy_sha256': expected['policy_sha256'], 'response': response}
        raw = encode(envelope) + b'\n'
        filename = case + '-decision.json'
        output_files[filename] = raw
        rows[case] = {'status': 'response', 'request_sha256': request_hash,
                      'artifact': {'path': filename, 'bytes': len(raw), 'sha256': digest(raw)}}
    need(len(rows) == 10 and set(rows) == set(collection['requests']) and answer_count == 111,
         'denominator')
    index = {'schema_version': 1, 'evidence_kind': 'd03_saved_record_index',
             'collection_sha256': COLLECTION_SHA256, 'stage': 'decision',
             'record_origin': 'claimed_native_execution',
             'execution_receipt': {'path': 'native-run.json', 'bytes': len(files['native-run.json']),
                                   'sha256': digest(files['native-run.json'])}, 'records': rows}
    report = {'source_run_id': RUN_ID, 'producer_source': SOURCE, 'consumer_source': CONSUMER,
              'original_archive_sha256': ARCHIVE_SHA256, 'members_verified': len(MEMBERS) - 1,
              'valid_responses': len(rows), 'validated_answers': answer_count, 'input_tokens': input_tokens,
              'peak_kernel_memory_bytes': peak, 'new_model_calls': 0,
              'qualification_status': 'unqualified', 'independent_labels_verified': False}
    output_files['decision-index.json'] = encode(index) + b'\n'
    output_files['producer-binding.json'] = encode(report) + b'\n'
    output = Path(output)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    for filename, raw in output_files.items():
        with (output / filename).open('xb') as stream:
            stream.write(raw)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.archive, args.output), sort_keys=True))


if __name__ == '__main__':
    main()
