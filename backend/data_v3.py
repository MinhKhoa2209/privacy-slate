"""v3 record normalisation and near-duplicate utilities.

Kept separate from backend/data.py so v1/v2 provenance hashes and behaviour stay untouched.
Everything here is deterministic across platforms and Python processes (no built-in hash()).
"""
import ast
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / 'configs/v3/label_policy.json'
POLICY = json.loads(POLICY_PATH.read_text(encoding='utf-8'))
PRIMARY = POLICY['primary_mapping']


class InvalidRecord(ValueError):
    """The record must be excluded as a whole; str(exc) is the audit reason."""


def parse_spans(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            try:
                value = ast.literal_eval(value)  # Pinned source stores Python literals; never eval().
            except (ValueError, SyntaxError) as exc:
                raise InvalidRecord('malformed_spans') from exc
    if not isinstance(value, list) or not all(isinstance(s, dict) for s in value):
        raise InvalidRecord('malformed_spans')
    return value


def group_id(text: str) -> str:
    return hashlib.sha256(' '.join(text.casefold().split()).encode()).hexdigest()


def normalize_record_v2(row: dict) -> dict:
    """Validate one source row under label policy v3.

    Invalid primary spans or overlapping primary spans exclude the record; invalid non-primary
    spans are dropped and counted. Returns primary `entities` plus every valid `source_spans`.
    """
    text = row.get('text')
    if not isinstance(text, str) or not text.strip():
        raise InvalidRecord('missing_text')
    valid, dropped = [], 0
    for span in parse_spans(row.get('spans')):
        a, b, label = span.get('start'), span.get('end'), span.get('label')
        primary = label in PRIMARY
        ok = (type(a) is int and type(b) is int and isinstance(label, str) and 0 <= a < b <= len(text)
              and ('text' not in span or span['text'] == text[a:b]))
        if not ok:
            if primary or not isinstance(label, str):
                raise InvalidRecord('invalid_primary_span' if primary else 'malformed_spans')
            dropped += 1
            continue
        valid.append({'start': a, 'end': b, 'label': label})
    valid = [dict(start=a, end=b, label=l) for a, b, l in sorted({(s['start'], s['end'], s['label']) for s in valid})]
    canonical = sorted({(s['start'], s['end'], PRIMARY[s['label']]) for s in valid if s['label'] in PRIMARY})
    merged = []
    for a, b, label in canonical:
        if merged and a < merged[-1]['end']:
            raise InvalidRecord('overlapping_primary_spans')
        if (merged and label == merged[-1]['label'] == 'PERSON'
                and POLICY['merge_adjacent_person_parts'] and text[merged[-1]['end']:a].isspace()):
            merged[-1]['end'] = b
        else:
            merged.append({'start': a, 'end': b, 'label': label})
    return {'uid': row['uid'], 'group_id': group_id(text), 'text': text, 'entities': merged,
            'source_spans': valid, 'dropped_source_spans': dropped,
            'domain': row.get('domain'), 'locale': row.get('locale'),
            'document_type': row.get('document_type'), 'document_format': row.get('document_format')}


# ---------------------------------------------------------------- near-duplicate detection
MERSENNE_31 = (1 << 31) - 1


def _coefficients(num_perm: int):
    # Derived from SHA-256 rather than an RNG so values never depend on library versions.
    a = [int(hashlib.sha256(f'minhash-a:{i}'.encode()).hexdigest(), 16) % (MERSENNE_31 - 1) + 1 for i in range(num_perm)]
    b = [int(hashlib.sha256(f'minhash-b:{i}'.encode()).hexdigest(), 16) % MERSENNE_31 for i in range(num_perm)]
    return np.array(a, dtype=np.uint64), np.array(b, dtype=np.uint64)


class NearDuplicateIndex:
    """MinHash-LSH over word n-gram shingles, verified with exact Jaccard on shingle sets."""

    def __init__(self, shingle_words=5, num_perm=128, bands=32, threshold=0.8):
        if num_perm % bands:
            raise ValueError('num_perm must be divisible by bands')
        self.n, self.num_perm, self.bands, self.threshold = shingle_words, num_perm, bands, threshold
        self.rows = num_perm // bands
        self.a, self.b = _coefficients(num_perm)
        self.buckets: dict[bytes, list[int]] = {}
        self.sets: list[np.ndarray] = []
        self.labels: list[str] = []

    def params(self):
        return {'shingle': f'{self.n}-word, casefolded, whitespace-tokenised', 'num_perm': self.num_perm,
                'bands': self.bands, 'rows_per_band': self.rows, 'jaccard_threshold': self.threshold,
                'hash': 'blake2b-32 per shingle; universal hashing mod 2^31-1; verified by exact Jaccard'}

    def shingles(self, text: str) -> np.ndarray:
        tokens = text.casefold().split()
        if not tokens:
            return np.zeros(0, dtype=np.uint64)
        grams = (['\x1f'.join(tokens)] if len(tokens) < self.n
                 else ['\x1f'.join(tokens[i:i+self.n]) for i in range(len(tokens)-self.n+1)])
        values = {int.from_bytes(hashlib.blake2b(g.encode(), digest_size=4).digest(), 'little') % MERSENNE_31
                  for g in grams}
        return np.array(sorted(values), dtype=np.uint64)

    def _bands(self, values: np.ndarray):
        if values.size == 0:
            return []
        signature = ((values[:, None] * self.a[None, :] + self.b[None, :]) % MERSENNE_31).min(axis=0)
        signature = signature.astype('<u4')  # explicit little-endian bytes for band keys
        return [bytes([i]) + signature[i*self.rows:(i+1)*self.rows].tobytes() for i in range(self.bands)]

    def add(self, text: str, label: str):
        values = self.shingles(text)
        index = len(self.sets)
        self.sets.append(values.astype(np.uint32))
        self.labels.append(label)
        for key in self._bands(values):
            self.buckets.setdefault(key, []).append(index)

    def best_match(self, text: str):
        """Return (jaccard, label) of the most similar indexed document at/above threshold, else None."""
        values = self.shingles(text)
        candidates = {i for key in self._bands(values) for i in self.buckets.get(key, ())}
        values = values.astype(np.uint32)
        best = None
        for i in sorted(candidates):
            other = self.sets[i]
            inter = np.intersect1d(values, other, assume_unique=True).size
            union = values.size + other.size - inter
            score = inter / union if union else 1.0
            if score >= self.threshold and (best is None or score > best[0]):
                best = (score, self.labels[i])
        return best
