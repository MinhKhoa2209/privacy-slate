"""Frozen serving policy, shared by HTTP and offline evaluation."""
import hashlib
import json
from pathlib import Path
from .detectors import candidates_from_doc
from .policies import combine, guarded_rules

ROOT = Path(__file__).resolve().parents[3]
CONFIG = json.loads((ROOT/'configs/rules.json').read_text(encoding='utf-8'))
VERSION = CONFIG['version']
POLICY = CONFIG.get('selected_policy', 'legacy')


def prediction_candidates(text, ner, mode='hybrid'):
    if mode == 'ner':
        return list(ner)
    if mode == 'regex':
        return guarded_rules(text)
    return combine(text, ner, POLICY)


def detect(text, nlp=None, mode='hybrid'):
    raw = [] if nlp is None else candidates_from_doc(nlp(text))
    return prediction_candidates(text, raw, mode)


def source_hashes():
    return {str(path.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [ROOT/'configs/rules.json', *[Path(__file__).resolve().with_name(name) for name in ['detectors.py', 'policies.py', 'engine.py', 'span_resolver.py']]]}
