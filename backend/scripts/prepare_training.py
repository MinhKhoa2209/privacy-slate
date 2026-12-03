"""Create reproducible train/validation/test DocBin using strict span alignment."""
from _bootstrap import ROOT
import argparse
import hashlib
import heapq
import json
import random
import spacy
from spacy.tokens import DocBin


def sample_pool(path, count, seed):
    # Hash-ranked deterministic reservoir: bounded memory, independent of source order.
    heap = []
    with path.open(encoding='utf-8') as f:
        for line in f:
            row = json.loads(line)
            rank = int(hashlib.sha256(f'{seed}:{row["uid"]}'.encode()).hexdigest(), 16)
            entry = (-rank, row['uid'], row)
            if len(heap) < count:
                heapq.heappush(heap, entry)
            elif entry > heap[0]:
                heapq.heapreplace(heap, entry)
    return [x[2] for x in sorted(heap, key=lambda x: -x[0])]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train-size', type=int, default=6000)
    p.add_argument('--validation-size', type=int, default=1000)
    p.add_argument('--test-size', type=int, default=1000)
    p.add_argument('--seed', type=int, default=42)
    args = p.parse_args()
    if min(args.train_size, args.validation_size, args.test_size) < 1:
        raise ValueError('Split sizes must be positive.')
    nlp = spacy.blank('en')
    source = ROOT / 'data/processed/nemotron-pii'
    output = ROOT / 'data/benchmark'
    output.mkdir(parents=True, exist_ok=True)
    manifest = {'seed': args.seed, 'mapping_version': 'pii-mapping-v1', 'offset_unit': 'unicode_code_point',
                'alignment': 'strict; misaligned documents excluded and counted',
                'source_manifest_sha256': hashlib.sha256((ROOT/'artifacts/dataset_manifest.json').read_bytes()).hexdigest(),
                'mapping_sha256': hashlib.sha256((ROOT/'configs/entity_mapping.json').read_bytes()).hexdigest(),
                'splits': {}}

    def aligned_rows(source_split, requested):
        accepted, skipped = [], 0
        for row in sample_pool(source / f'{source_split}.jsonl', requested*3, args.seed):
            doc = nlp.make_doc(row['text'])
            entities = [doc.char_span(e['start'], e['end'], label=e['label'], alignment_mode='strict') for e in row['entities']]
            if any(e is None for e in entities):
                skipped += 1
                continue
            doc.ents = entities
            accepted.append((row, doc))
            if len(accepted) == requested:
                break
        if len(accepted) < requested:
            raise ValueError('Not enough aligned documents; inspect audit or increase sampling pool.')
        return accepted, skipped

    available, train_skipped = aligned_rows('train', args.train_size+args.validation_size)
    random.Random(args.seed).shuffle(available)
    test, test_skipped = aligned_rows('test', args.test_size)
    splits = {'train': available[:args.train_size], 'validation': available[args.train_size:], 'test': test}
    group_sets = []
    for split, pairs in splits.items():
        docbin = DocBin()
        counts = {label: 0 for label in ['PERSON', 'EMAIL', 'PHONE']}
        with (output / f'{split}.jsonl').open('w', encoding='utf-8') as out:
            for row, doc in pairs:
                docbin.add(doc)
                out.write(json.dumps(row, ensure_ascii=False)+'\n')
                for ent in doc.ents:
                    counts[ent.label_] += 1
        docbin.to_disk(output / f'{split}.spacy')
        group_sets.append({row['group_id'] for row, _ in pairs})
        manifest['splits'][split] = {'documents': len(pairs), 'entities': counts,
                                    'uids': [row['uid'] for row, _ in pairs],
                                    'sha256_jsonl': hashlib.sha256((output/f'{split}.jsonl').read_bytes()).hexdigest(),
                                    'sha256_docbin': hashlib.sha256((output/f'{split}.spacy').read_bytes()).hexdigest()}
    assert not (group_sets[0] & group_sets[1] or group_sets[0] & group_sets[2] or group_sets[1] & group_sets[2])
    manifest['strict_alignment_exclusions_in_sampled_prefix'] = {'official_train': train_skipped, 'official_test': test_skipped}
    (ROOT / 'artifacts/split_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print({k: {'documents': v['documents'], 'entities': v['entities']} for k, v in manifest['splits'].items()})


if __name__ == '__main__':
    main()
