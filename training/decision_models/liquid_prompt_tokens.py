"""Source-bound preparation of the frozen, text-only Liquid decision prompts.

This module does not tokenize, load weights, perform inference, or admit a run.
The caller must verify the pinned GGUF bytes before reading its metadata and
must use the pinned runtime's tokenizer before admitting native requests.

Sources at llama.cpp 8642541b255bfb5dc39cd351a178be09013a55d6:
conversion/lfm2.py (D1Model._systemone_template), conversion/lfm3.py,
common/json.h, tools/server/server-decision.cpp, and src/llama-vocab.cpp.

The template and escaping specialization below are adapted from llama.cpp:
Copyright (c) 2023-2026 The ggml authors. MIT License.
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import struct

from models_lang_decisions.contract import digest_request, validate_request

SOURCE_REVISION = '8642541b255bfb5dc39cd351a178be09013a55d6'
TEMPLATE_KEY = 'tokenizer.chat_template.systemone'
MAX_METADATA_BYTES = 32 * 1024 * 1024
MAX_METADATA_KEYS = 4096
MAX_ARRAY_ITEMS = 262144
MAX_STRING_BYTES = 256 * 1024
LETTERS = tuple('ABCDEFGHI')
_PROBE_TEXTS = LETTERS + tuple('01234') + ('yes', 'Yes', 'YES', 'no', 'No', 'NO')
LABEL_PROBES = {
    text: {'content': text, 'add_special': False, 'parse_special': False, 'with_pieces': False}
    for text in _PROBE_TEXTS
}
FULL_PROMPT_TOKENIZE_FLAGS = {'add_special': False, 'parse_special': True, 'with_pieces': False}
_FROZEN_REQUESTS = frozenset({
    'd70445c7f60ce8cd26c2793bc612cb0f9f773c665887079ab814e3b84b31e210',
    '8744543ff965aa6783402abddf958138fb15fb39c71863a3f59325e82620307b',
    'ec05214d6a33e46edf2f4e7d62364541a1a27fcbca4a57eeea63b699090e6135',
    'ea8c6443f2d4718d3178807c77c4fef5483a9419fb6deb334ffc1d16200e0259',
})


def _string_or_json(name):
    return '{{ ' + name + ' if ' + name + ' is string else ' + name + ' | tojson }}'


def _expected_template():
    # Literal construction from the pinned converter, including Jinja spaces.
    description = _string_or_json('o.description')
    choice = (
        "{{ '\\n\\nOptions:\\n' }}"
        '{% for o in options %}{{ o.label }} {% if o.description %}' + description
        + "{% else %}{{ o.key | replace('_', ' ') }}{% endif %}"
        "{% if not loop.last %}{{ '\\n' }}{% endif %}{% endfor %}"
        "{{ '\\n\\nReply with the option code only.' }}"
    )
    noul = (
        '{% set ns = namespace(criteria=false) %}{% for o in options %}'
        '{% if o.description is not none %}{% set ns.criteria = true %}{% endif %}{% endfor %}'
        '{% if ns.criteria %}{% for o in options %}'
        "{{ '\\nYes: ' if o.key == 'true' else '\\nNo: ' }}"
        '{% if o.description is none %}None{% else %}' + description
        + "{% endif %}{% endfor %}{% endif %}{{ '\\n\\nReply with yes or no only.' }}"
    )
    score = (
        "{{ '\\n\\n' }}{% for o in options %}{{ o.key }} " + description
        + "{{ '\\n' }}{% endfor %}{{ '\\nReply with a single digit 0-' }}"
        "{{ options | length - 1 }}{{ ' only.' }}"
    )
    return (
        '<|startoftext|><|im_start|>user\n'
        '{% for image in images %}{{ image }}{% endfor %}'
        '{% if state is not none %}{% if state is string %}{{ state }}'
        '{% else %}{{ state | tojson(indent=2) }}{% endif %}'
        "{{ '\\n\\n\\nQUESTION:\\n' }}{% endif %}" + _string_or_json('instructions')
        + "{% if type == 'choice' %}" + choice + "{% elif type == 'noul' %}"
        + noul + '{% else %}' + score + '{% endif %}'
        "{{ '<|im_end|>\\n<|im_start|>assistant\\n' }}<think></think>"
    )


EXPECTED_SYSTEMONE_TEMPLATE = _expected_template()
EXPECTED_TEMPLATE_SHA256 = hashlib.sha256(EXPECTED_SYSTEMONE_TEMPLATE.encode('utf-8')).hexdigest()


class PromptError(ValueError):
    """The source-bound preparation cannot establish the requested condition."""


def _require(value, code):
    if not value:
        raise PromptError(code)


@dataclass(frozen=True)
class PromptMetadata:
    template: str
    control_spellings: tuple[str, ...]
    tokenizer_vocab_size: int
    metadata_sha256: str
    metadata_bytes: int
    tokenizer_model: str = 'gpt2'

    @property
    def template_sha256(self):
        return hashlib.sha256(self.template.encode('utf-8')).hexdigest()


_SCALAR_FORMATS = {0: 'B', 1: 'b', 2: 'H', 3: 'h', 4: 'I', 5: 'i',
                   6: 'f', 7: 'B', 10: 'Q', 11: 'q', 12: 'd'}
_CAPTURE_TYPES = {
    'general.architecture': 8, 'lfm3.decision.type': 8,
    'lfm3.attention.causal': 7, 'tokenizer.ggml.model': 8,
    'tokenizer.ggml.pre': 8, TEMPLATE_KEY: 8,
    'tokenizer.ggml.tokens': (9, 8), 'tokenizer.ggml.token_type': (9, 5),
}


class _Reader:
    def __init__(self, stream):
        self.stream, self.count, self.digest = stream, 0, hashlib.sha256()
        self.skipped_merge_array = None

    def read(self, size):
        _require(type(size) is int and 0 <= size <= MAX_METADATA_BYTES - self.count,
                 'gguf_metadata_byte_limit')
        data = self.stream.read(size)
        _require(len(data) == size, 'gguf_metadata_truncated')
        self.count += size
        self.digest.update(data)
        return data

    def number(self, code):
        return struct.unpack('<' + code, self.read(struct.calcsize(code)))[0]

    def string(self, *, retain=True):
        size = self.number('Q')
        _require(size <= MAX_STRING_BYTES, 'gguf_string_limit')
        raw = self.read(size)
        if retain:
            try:
                return raw.decode('utf-8')
            except UnicodeError:
                raise PromptError('gguf_invalid_utf8') from None
        return None

    def value(self, kind, *, retain=False, expected=None, skip_merge_strings=False):
        _require(kind in _SCALAR_FORMATS or kind in (8, 9), 'gguf_unknown_value_type')
        _require(not skip_merge_strings or (kind == 9 and not retain), 'gguf_merge_array_type')
        if expected is not None:
            _require(kind == (expected[0] if type(expected) is tuple else expected), 'gguf_metadata_type')
        if kind == 8:
            return self.string(retain=retain)
        if kind == 9:
            element, count = self.number('I'), self.number('Q')
            _require(element in _SCALAR_FORMATS or element == 8, 'gguf_unsupported_array')
            if skip_merge_strings:
                # BPE merge rows need not be bounded by vocabulary size. They
                # are not retained or used by this renderer. Each string needs
                # at least its eight-byte length, and all bytes still pass the
                # unchanged metadata/string ceilings below.
                _require(element == 8, 'gguf_merge_array_type')
                self.skipped_merge_array = {'declared_items': count, 'consumed_items': 0}
                _require(count <= (MAX_METADATA_BYTES - self.count) // 8,
                         'gguf_merge_array_byte_limit')
            else:
                _require(count <= MAX_ARRAY_ITEMS, 'gguf_array_limit')
            if expected is not None:
                _require(type(expected) is tuple and element == expected[1], 'gguf_metadata_array_type')
            if element == 8:
                values = []
                for _ in range(count):
                    item = self.string(retain=retain)
                    if retain:
                        values.append(item)
                    if skip_merge_strings:
                        self.skipped_merge_array['consumed_items'] += 1
                return values if retain else None
            code = _SCALAR_FORMATS[element]
            raw = self.read(count * struct.calcsize(code))
            if retain:
                return [item[0] for item in struct.iter_unpack('<' + code, raw)]
            return None
        value = self.number(_SCALAR_FORMATS[kind])
        if kind == 7:
            _require(value in (0, 1), 'gguf_invalid_boolean')
            value = bool(value)
        return value if retain else None


# Pinned llama-vocab.cpp 3253-3287 promotes these spellings to CONTROL even
# when the stored token type differs. The FLINT-only branch is unsupported.
_EOG_CONTROL = frozenset({
    '<|eot_id|>', '<|eot|>', '<|im_end|>', '<|end|>', '<|return|>', '<|call|>',
    '<|flush|>', '<|calls|>', '<end_of_turn>', '<|endoftext|>', '</s>', '<|eom_id|>',
    '<EOT>', '_<EOT>', '[EOT]', '[EOS]', '<|end_of_text|>', '<end_of_utterance>',
    '<eos>', '<turn|>', '<|tool_response>', '<｜end▁of▁sentence｜>', '[e~[', '<|ifm|im_end|>',
})
# Earlier conditional FIM auto-detection depends on special-token IDs and an
# unordered-map traversal. Reject any missing CONTROL types in this narrow
# profile instead of guessing which untyped synonym that traversal promotes.
_CONDITIONAL_CONTROL = frozenset({
    '<|fim_prefix|>', '<fim-prefix>', '<fim_prefix>', '<｜fim▁begin｜>', '<PRE>', '▁<PRE>',
    '<|code_prefix|>', '<|prefix|>', '<|plamo:fim_prefix|>', '<|fim_suffix|>',
    '<fim-suffix>', '<fim_suffix>', '<｜fim▁hole｜>', '<SUF>', '▁<SUF>', '<|code_suffix|>',
    '<|suffix|>', '<|plamo:fim_suffix|>', '<|fim_middle|>', '<fim-middle>', '<fim_middle>',
    '<｜fim▁end｜>', '<MID>', '▁<MID>', '<|code_middle|>', '<|middle|>', '<|plamo:fim_middle|>',
    '<|fim_pad|>', '<fim-pad>', '<fim_pad>', '<PAD>', '[PAD]', '<|fim_repo|>',
    '<|repo_name|>', '<fim-repo>', '<REPO>', '<reponame>', '<|file_sep|>', '<|plamo:file_separator|>',
})
_USER_DEFINED_OVERRIDE = frozenset({'<|channel|>', '<|message|>', '<|start|>', '<|constrain|>'})


def _controls(tokens, token_types, tokenizer_pre):
    _require(tokenizer_pre != 'flint', 'unsupported_control_overrides')
    _require(0 < len(tokens) <= MAX_ARRAY_ITEMS and len(token_types) == len(tokens), 'gguf_vocab_lengths')
    _require(all(type(t) is int and 0 <= t <= 6 for t in token_types), 'gguf_token_types')
    # Match the native replacement before inspecting spellings and uniqueness.
    tokens = [text if text else f'[EMPTY_{i}]' for i, text in enumerate(tokens)]
    _require(len(set(tokens)) == len(tokens), 'gguf_duplicate_tokens')
    raw_controls = {text for text, kind in zip(tokens, token_types) if kind == 3}
    vocabulary = set(tokens)
    _require(not (vocabulary & _CONDITIONAL_CONTROL) - raw_controls, 'unsupported_control_overrides')
    # This non-Liquid EOS case would need its special-ID interpretation too.
    _require('<|plamo:eos|>' not in vocabulary, 'unsupported_control_overrides')
    controls = (raw_controls | (vocabulary & _EOG_CONTROL)) - _USER_DEFINED_OVERRIDE
    has_call = bool(vocabulary & {'<|call|>', '<|calls|>'})
    if has_call and ('<|return|>' in vocabulary or '<|flush|>' in vocabulary):
        controls.discard('<|end|>')
    if vocabulary & {'<rfl:parameter name="', '<|tool_response>'}:
        controls.discard('</s>')
    # init_quoted_spellings iterates token IDs then stable-sorts by UTF-8 length.
    spellings = [text for text in tokens if text in controls and len(text.encode('utf-8')) >= 2]
    _require(bool(spellings), 'gguf_control_tokens_required')
    _require(all(len(s) > 1 and '\u200b' not in s for s in spellings), 'control_escape_unsupported')
    return tuple(sorted(spellings, key=lambda s: len(s.encode('utf-8')), reverse=True))


def read_metadata(path, *, diagnostic=None):
    """Read a bounded GGUFv3 metadata prefix, never tensor descriptors/weights.

    The returned digest covers the header and all metadata bytes only. It is
    not the model-asset digest and grants no loaded-model identity or admission.
    Only the named decision template is accepted; the default chat template is
    not a fallback. Unknown scalar metadata is consumed without retaining it.
    Optional diagnostics retain bounded metadata observations on failure; they
    never substitute for a successful return or confer runtime admission.
    """
    captured, seen = {}, set()
    complete, current_key, reader = False, None, None
    try:
        with Path(path).open('rb') as stream:
            reader = _Reader(stream)
            _require(reader.read(4) == b'GGUF' and reader.number('I') == 3, 'gguf_version_required')
            tensor_count, metadata_count = reader.number('Q'), reader.number('Q')
            _require(0 < tensor_count <= 100000 and 0 < metadata_count <= MAX_METADATA_KEYS, 'gguf_header_limits')
            for _ in range(metadata_count):
                key = reader.string()
                _require(bool(key) and len(key.encode('utf-8')) <= 1024 and key not in seen,
                         'gguf_metadata_key')
                current_key = key
                seen.add(key)
                kind = reader.number('I')
                retain = key in _CAPTURE_TYPES
                value = reader.value(kind, retain=retain, expected=_CAPTURE_TYPES.get(key),
                                     skip_merge_strings=key == 'tokenizer.ggml.merges')
                if retain:
                    captured[key] = value
            metadata_sha256, metadata_bytes = reader.digest.hexdigest(), reader.count
            complete = True
    finally:
        if diagnostic is not None:
            # No vocabulary, tensor descriptors or weights are copied. Exact
            # short scalar/template values help distinguish a pin mismatch from
            # a parser assumption without weakening the subsequent checks.
            fields = {}
            for key, value in captured.items():
                if isinstance(value, list):
                    fields[key] = {'items': len(value)}
                elif isinstance(value, str):
                    raw = value.encode('utf-8')
                    fields[key] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                    if len(raw) <= 8192:
                        fields[key]['value'] = value
                else:
                    fields[key] = {'value': value}
            diagnostic.update(
                metadata_read_complete=complete, last_metadata_key=current_key,
                observed_key_count=len(seen), observed_keys=sorted(seen)[:128],
                observed_keys_truncated=len(seen) > 128,
                uncaptured_required_keys=sorted(set(_CAPTURE_TYPES) - set(captured)),
                captured_fields=fields, metadata_prefix_bytes=reader.count if reader else 0,
                metadata_prefix_sha256=reader.digest.hexdigest() if reader else None,
                skipped_merge_array=reader.skipped_merge_array if reader else None,
            )
    _require(set(_CAPTURE_TYPES) <= set(captured), 'gguf_required_metadata_missing')
    _require(captured['general.architecture'] == 'lfm3'
             and captured['lfm3.decision.type'] == 'lfm3-d1'
             and captured['lfm3.attention.causal'] is False, 'gguf_decision_profile')
    _require(captured['tokenizer.ggml.model'] == 'gpt2', 'gguf_tokenizer_profile')
    _require(captured[TEMPLATE_KEY] == EXPECTED_SYSTEMONE_TEMPLATE, 'systemone_template_mismatch')
    tokens, types = captured['tokenizer.ggml.tokens'], captured['tokenizer.ggml.token_type']
    spellings = _controls(tokens, types, captured['tokenizer.ggml.pre'])
    return PromptMetadata(captured[TEMPLATE_KEY], spellings, len(tokens),
                          metadata_sha256, metadata_bytes, captured['tokenizer.ggml.model'])


def validate_label_tokens(responses, metadata):
    """Validate actual /tokenize results; do not synthesize fallback labels.

    Label probes use add_special=false, parse_special=false. Full prompts use
    parse_special=true instead. The frozen score has five levels, and each noul
    answer requires at least one single-token yes/no spelling, as upstream does.
    """
    _validate_metadata(metadata)
    _require(type(responses) is dict and set(responses) == set(_PROBE_TEXTS), 'label_probe_set')
    parsed = {}
    for text in _PROBE_TEXTS:
        response = responses[text]
        _require(type(response) is dict and set(response) == {'tokens'}, 'label_probe_response')
        tokens = response['tokens']
        _require(type(tokens) is list and 0 < len(tokens) <= 16, 'label_probe_tokens')
        _require(all(type(t) is int and 0 <= t < metadata.tokenizer_vocab_size for t in tokens),
                 'label_probe_token_id')
        parsed[text] = tokens
    _require(all(len(parsed[t]) == 1 for t in LETTERS + tuple('01234')), 'single_token_label_required')
    labels = {text: parsed[text][0] for text in LETTERS}
    _require(len(set(labels.values())) == len(LETTERS), 'distinct_choice_labels_required')
    for forms in (('yes', 'Yes', 'YES'), ('no', 'No', 'NO')):
        _require(any(len(parsed[text]) == 1 for text in forms), 'noul_label_required')
    return labels


def _break_special(text, spellings):
    """Specialize d1_break for valid UTF-8 CONTROL spellings without U+200B."""
    _require(all(len(s) > 1 and '\u200b' not in s for s in spellings), 'control_escape_unsupported')
    current = text
    # Inserting U+200B removes an original adjacency; it cannot create a spelling
    # that contains no U+200B. Repetition handles overlapping original matches.
    for _ in range(len(text) + 1):
        out, changed, index = [], False, 0
        while index < len(current):
            hit = next((s for s in spellings if current.startswith(s, index)), None)
            if hit is None:
                out.append(current[index])
                index += 1
            else:
                out.append(hit[0] + '\u200b' + hit[1:])
                index += len(hit)
                changed = True
        current = ''.join(out)
        if not changed:
            return current
    raise PromptError('control_escape_did_not_converge')


def _validate_metadata(metadata):
    _require(isinstance(metadata, PromptMetadata)
             and metadata.template == EXPECTED_SYSTEMONE_TEMPLATE, 'systemone_template_mismatch')
    _require(type(metadata.tokenizer_vocab_size) is int
             and 0 < metadata.tokenizer_vocab_size <= MAX_ARRAY_ITEMS, 'gguf_vocab_lengths')
    spellings = metadata.control_spellings
    _require(type(spellings) is tuple and spellings
             and all(type(s) is str and s for s in spellings), 'control_spellings_required')
    _require(spellings == tuple(sorted(spellings, key=lambda s: len(s.encode('utf-8')), reverse=True)),
             'control_spelling_order')
    # Native decision_escape also visits object keys and the type value. If a
    # tokenizer treats schema text as CONTROL, this specialization is ineligible.
    for text in ('id', 'type', 'instructions', 'state', 'options', 'key',
                 'description', 'label', 'choice', 'noul', 'score'):
        _require(_break_special(text, spellings) == text, 'control_schema_collision')


_D03_FROZEN_REQUESTS = frozenset({
    'da7d57b6250142029b68443692979baf860e61f6f805cabfc65488dbb7b2237b',
    '15b2842aeece83ac810f3a78eb56621065e12265ae277081b8ef6f57ccfb91b1',
    'cfce901bdc75c0bf9509dca0746b4c500f2ca1e66ace7fdb07fffeddd3d7dd24',
    '3e5b9a4bb450265d3e55a4931bef37275c07853ccf647b527bb300d2aea99c09',
    '649812d96247ec837af2dd209e864bf98ce7cc851f2333e0a90edbd25f24f7b0',
    '439b71f2d398f695f23c33a5b77762f8a305737d10bf71cba1ed58d22848cee4',
    '7b873198f5a08086974f7dd57823a13b812a25101c2eb9270329e6f8fb0bfda1',
    'f1095cc5d3b72be0d777b9138ea08b8138538d69c4194fb72a0ce4e9b70a5c38',
    'a23f330c9391af6123e19ba315f0541de55ddf150f1597962c00b6000374c499',
    '8d48c041e84827f9f1e8e286dd818b13df74abff6b3664dd834882181b2e47f5',
})


def render_request(request, metadata, *, label_tokens):
    """Render only the four historical frozen request wires."""
    return _render_request(request, metadata, label_tokens=label_tokens, allowed=_FROZEN_REQUESTS)


def render_d03_request(request, metadata, *, label_tokens):
    """Render only the ten exact frozen D03 request wires."""
    return _render_request(request, metadata, label_tokens=label_tokens, allowed=_D03_FROZEN_REQUESTS)


def _render_request(request, metadata, *, label_tokens, allowed):
    """Return ordered {question_id,text,utf8_sha256} records for frozen inputs.

    The input state is already a JSON-encoded *string* in the frozen request.
    It is preserved verbatim, not decoded and reserialized. This intentionally
    refuses every request outside the selected fixed, order-sensitive hashes.
    """
    _validate_metadata(metadata)
    _require(type(label_tokens) is dict and set(label_tokens) == set(LETTERS)
             and all(type(t) is int and 0 <= t < metadata.tokenizer_vocab_size for t in label_tokens.values())
             and len(set(label_tokens.values())) == len(LETTERS), 'verified_labels_required')
    request = validate_request(request)
    _require(digest_request(request) in allowed, 'frozen_request_required')
    _require(type(request['state']) is str, 'string_state_required')
    escape = lambda text: _break_special(text, metadata.control_spellings)
    state = escape(request['state'])
    records = []
    for question_id, question in request['questions'].items():
        _require(type(question['instructions']) is str, 'string_instructions_required')
        text = '<|startoftext|><|im_start|>user\n' + state + '\n\n\nQUESTION:\n'
        text += escape(question['instructions'])
        if question['type'] == 'choice':
            criteria = question['criteria']
            _require(type(criteria) is dict and 1 <= len(criteria) <= len(LETTERS)
                     and all(type(v) is str and v for v in criteria.values()), 'frozen_choice_shape')
            _require(not all(len(k) == 1 and k.isascii() and k.isalpha() for k in criteria),
                     'unreviewed_letter_keys')
            text += '\n\nOptions:\n' + '\n'.join(
                LETTERS[i] + ' ' + escape(description)
                for i, description in enumerate(criteria.values()))
            text += '\n\nReply with the option code only.'
        elif question['type'] == 'noul':
            _require('criteria' not in question, 'frozen_noul_shape')
            text += '\n\nReply with yes or no only.'
        elif question['type'] == 'score':
            levels = question['criteria']
            _require(type(levels) is list and len(levels) == 5
                     and all(type(v) is str for v in levels), 'frozen_score_shape')
            text += '\n\n' + ''.join(f'{i} {escape(value)}\n' for i, value in enumerate(levels))
            text += '\nReply with a single digit 0-4 only.'
        else:
            raise PromptError('unsupported_question_type')
        text += '<|im_end|>\n<|im_start|>assistant\n<think></think>'
        records.append({'question_id': question_id, 'text': text,
                        'utf8_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest()})
    return records
