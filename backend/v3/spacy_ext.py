"""spaCy registrations for v3 training; loaded with `spacy train --code backend/v3/spacy_ext.py`.
Self-contained (no project imports) so spaCy can import it as a standalone module."""
from pathlib import Path
import random

from spacy.scorer import get_ner_prf
from spacy.tokens import DocBin
from spacy.training import Example
from spacy.util import registry

PRIMARY = ('PERSON', 'EMAIL', 'PHONE')


def _restrict(examples, labels):
    restricted = []
    for eg in examples:
        pred, ref = eg.predicted.copy(), eg.reference.copy()
        pred.ents = [e for e in pred.ents if e.label_ in labels]
        ref.ents = [e for e in ref.ents if e.label_ in labels]
        restricted.append(Example(pred, ref))
    return restricted


@registry.scorers('privacy_slate.primary_ner_scorer.v1')
def make_primary_ner_scorer():
    """ents_p/r/f over PERSON/EMAIL/PHONE only (model selection never rewards auxiliary labels);
    aux_ents_f reports the auxiliary labels for information."""
    def score(examples, **kwargs):
        primary = get_ner_prf(_restrict(examples, PRIMARY), **kwargs)
        everything = get_ner_prf(examples, **kwargs)
        primary['aux_ents_f'] = everything['ents_f']
        return primary
    return score


V5_LABELS = ('PERSON', 'EMAIL', 'PHONE', 'ADDRESS', 'DATE_OF_BIRTH', 'GOV_ID', 'CREDIT_CARD', 'BANK_ACCOUNT', 'IP_ADDRESS')


@registry.scorers('privacy_slate.v5_ner_scorer.v1')
def make_v5_ner_scorer():
    """ents_p/r/f over the nine served labels; contrast labels (DATE, OTHER_ID) are never rewarded."""
    def score(examples, **kwargs):
        return get_ner_prf(_restrict(examples, V5_LABELS), **kwargs)
    return score


@registry.readers('privacy_slate.ShuffledShards.v1')
def create_shuffled_shards(path: str, seed: int = 0, limit: int = 0):
    """Stream DocBin shards in a new random order every epoch (use with max_epochs = -1).
    Holds one shard in memory at a time, unlike spaCy's default whole-corpus shuffle."""
    shards = sorted(Path(path).glob('shard-*.spacy'))
    if not shards:
        raise ValueError(f'No shards in {path}')
    state = {'epoch': 0}

    def reader(nlp):
        rng = random.Random(seed * 1000003 + state['epoch'])
        state['epoch'] += 1
        order = shards[:]
        rng.shuffle(order)
        yielded = 0
        for shard in order:
            docs = list(DocBin().from_disk(shard).get_docs(nlp.vocab))
            rng.shuffle(docs)
            for doc in docs:
                yield Example(nlp.make_doc(doc.text), doc)
                yielded += 1
                if limit and yielded >= limit:
                    return
    return reader


@registry.readers('privacy_slate.Shards.v1')
def create_shards(path: str):
    """Deterministic, unshuffled reader for the dev corpus."""
    shards = sorted(Path(path).glob('shard-*.spacy'))

    def reader(nlp):
        for shard in shards:
            for doc in DocBin().from_disk(shard).get_docs(nlp.vocab):
                yield Example(nlp.make_doc(doc.text), doc)
    return reader
