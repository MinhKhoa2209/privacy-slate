from collections import Counter

import pytest

from backend.v5.config import to_cfg
from backend.v5.data import clean_primary

SPEC = {'width': 96, 'depth': 4, 'rows': [5000, 1000, 2500, 2500], 'hidden': 64, 'vectors': True, 'factory': 'ner',
        'dropout': 0.2, 'max_steps': 10000, 'eval_frequency': 1000, 'patience': 3000}


def test_cleaning_strips_titles_and_drops_placeholder_values():
    text = 'Dr. Ann Lee, email provided, 12345'
    stats = Counter()
    cleaned = clean_primary(text, [{'start': 0, 'end': 11, 'label': 'PERSON'},
                                   {'start': 13, 'end': 27, 'label': 'EMAIL'},
                                   {'start': 29, 'end': 34, 'label': 'PHONE'}], stats)
    assert cleaned == [{'start': 4, 'end': 11, 'label': 'PERSON'}]
    assert stats == {'clean_strip_title': 1, 'clean_drop_email_without_at': 1, 'clean_drop_phone_under_7_digits': 1}


def test_training_config_is_a_valid_spacy_config(tmp_path):
    pytest.importorskip('spacy')
    from spacy.util import load_config_from_str
    cfg = load_config_from_str(to_cfg(SPEC, 42, tmp_path, tmp_path))
    assert cfg['training']['max_steps'] == 10000 and cfg['training']['max_epochs'] == -1
    assert cfg['components']['ner']['scorer']['@scorers'] == 'privacy_slate.v5_ner_scorer.v1'
