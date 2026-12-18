from collections import Counter
import json
import numpy as np
import pytest
from backend.v3.metrics import evaluate, paired_bootstrap, prf
from backend.v3.prepare import aux_entities, clean_primary
from backend.v3.augment import _phone, _rewrite


def test_prf_and_f2():
    p, r, f1 = prf(8, 2, 2)
    assert (p, r, f1) == (0.8, 0.8, 0.8)
    assert prf(1, 0, 3, beta=2.0)[2] == pytest.approx(5 / (5 + 12))


def test_evaluate_exact_overlap_and_ci():
    records = [{'uid': str(i), 'text': 'Ann Lee 555-123-4567', 'locale': 'us', 'document_format': 'structured',
                'entities': [{'start': 0, 'end': 7, 'label': 'PERSON'}, {'start': 8, 'end': 20, 'label': 'PHONE'}]}
               for i in range(20)]
    predictions = [[(0, 3, 'PERSON'), (8, 20, 'PHONE')] for _ in range(20)]
    result, counts = evaluate(records, predictions, bootstrap_n=50)
    assert result['PHONE']['f1'] == 1.0 and result['PERSON']['tp'] == 0
    assert result['PERSON']['overlap_recall'] == 1.0
    assert counts.shape == (20, 4, 6)
    assert result['ci95']['micro']['f1'][0] <= result['micro']['f1'] <= result['ci95']['micro']['f1'][1]


def test_paired_bootstrap_detects_improvement():
    rng = np.random.default_rng(0)
    a = np.zeros((300, 4, 6), dtype=np.int64)
    a[:, -1, :3] = np.stack([rng.integers(5, 8, 300), rng.integers(1, 3, 300), rng.integers(1, 3, 300)], axis=1)
    b = a.copy()
    b[:, -1, 1] = 0  # remove every false positive
    out = paired_bootstrap(a, b, n=200)
    assert out['f1']['delta'] > 0 and out['f1']['significant'] and out['recall']['delta'] == 0


def test_cleaning_and_aux_rules():
    text = 'Dr. Ann Lee, email provided, 12345'
    stats = Counter()
    cleaned = clean_primary(text, [{'start': 0, 'end': 11, 'label': 'PERSON'},
                                   {'start': 13, 'end': 27, 'label': 'EMAIL'},
                                   {'start': 29, 'end': 34, 'label': 'PHONE'}], stats)
    assert cleaned == [{'start': 4, 'end': 11, 'label': 'PERSON'}]
    record = {'entities': cleaned, 'source_spans': [{'start': 4, 'end': 7, 'label': 'city'},
                                                     {'start': 29, 'end': 34, 'label': 'city'}]}
    assert aux_entities(record, stats) == [{'start': 29, 'end': 34, 'label': 'LOC'}]
    assert stats['aux_dropped_overlap_primary'] == 1


def test_augmentation_rewrite_shifts_offsets():
    record = {'text': 'Ann met Bob in Paris', 'entities': [{'start': 0, 'end': 3, 'label': 'PERSON'},
                                                           {'start': 8, 'end': 11, 'label': 'PERSON'}],
              'aux_entities': [{'start': 15, 'end': 20, 'label': 'LOC'}]}
    new = _rewrite(record, {(0, 3): 'Annabelle', (8, 11): 'Bo'})
    assert [new['text'][e['start']:e['end']] for e in new['entities'] + new['aux_entities']] == ['Annabelle', 'Bo', 'Paris']
    import random
    assert ''.join(c for c in _phone('555-123-4567', random.Random(1)) if c.isdigit()).endswith('5551234567')


def test_runner_config_is_valid_spacy_config(tmp_path):
    spacy = pytest.importorskip('spacy')
    from spacy.util import load_config_from_str
    import importlib.util, sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / 'backend/scripts/v3'))
    spec = importlib.util.spec_from_file_location('runner', root / 'backend/scripts/v3/run_experiments.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    for extra in [{}, {'arch': 'v2_internal'}, {'schedule': 'warmup_linear', 'factory': 'beam_ner', 'vectors': True}]:
        cfg = load_config_from_str(runner.to_cfg({**runner.BASE, **extra}, 42, tmp_path, tmp_path))
        assert cfg['training']['max_epochs'] == -1
        assert cfg['components']['ner']['scorer']['@scorers'] == 'privacy_slate.primary_ner_scorer.v1'
