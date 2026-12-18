"""Frozen serving policy, shared by HTTP and offline evaluation."""
import hashlib
import json
from pathlib import Path
from .detectors import candidates_from_doc
from .policies import combine, guarded_rules
from . import postprocess

ROOT = Path(__file__).resolve().parents[3]
CONFIG = json.loads((ROOT/'configs/rules.json').read_text(encoding='utf-8'))
VERSION = CONFIG['version']
POLICY = CONFIG.get('selected_policy', 'legacy')
PIPELINE = CONFIG.get('pipeline', 'v2')          # 'v3': guarded NER + regex EMAIL + selected post-processing
STEPS = list(CONFIG.get('postprocess', []))
SENSITIVITY = ('balanced', 'recall', 'precision')
RECALL_EXTRA = ['phone_rules_v3', 'field_cues', 'propagate_names']


def _balanced(text, ner):
    if PIPELINE == 'v3':
        return postprocess.apply(text, combine(text, ner, 'email_guard'), STEPS)
    return combine(text, ner, POLICY)


def prediction_candidates(text, ner, mode='hybrid', sensitivity='balanced'):
    """balanced = the validation-selected policy; recall adds every recall-oriented rule;
    precision keeps guarded NER + regex EMAIL (+ denylist), without rule-only PHONE/PERSON additions."""
    if mode == 'ner':
        return list(ner)
    if mode == 'regex':
        return guarded_rules(text)
    if sensitivity not in SENSITIVITY:
        raise ValueError('Unknown sensitivity.')
    if sensitivity == 'recall':
        base = _balanced(text, ner)
        has_phone_rule = any(step.startswith('phone_rules') for step in STEPS) or PIPELINE != 'v3'
        extra = [step for step in RECALL_EXTRA if step not in STEPS and not (step == 'phone_rules_v3' and has_phone_rule)]
        return postprocess.apply(text, base, extra)
    if sensitivity == 'precision':
        return postprocess.apply(text, combine(text, ner, 'email_guard'), ['denylist'])
    return _balanced(text, ner)


def detect(text, nlp=None, mode='hybrid', sensitivity='balanced'):
    raw = [] if nlp is None else candidates_from_doc(nlp(text))
    return prediction_candidates(text, raw, mode, sensitivity)


def source_hashes():
    return {str(path.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [ROOT/'configs/rules.json', *[Path(__file__).resolve().with_name(name) for name in ['detectors.py', 'policies.py', 'engine.py', 'span_resolver.py', 'postprocess.py']],
                         *([ROOT/'configs/v3/person_denylist.json'] if PIPELINE == 'v3' else [])]}
