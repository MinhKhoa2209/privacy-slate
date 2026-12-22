"""Build the hand-written Vietnamese and mixed evaluation sets and lock their manifests.

  python backend/scripts/vi/build_eval_sets.py [--check]

Sources: data/eval/{vi,mixed}_test_v1.src.txt, one document per "###" block, entities marked inline
as [P:…] PERSON, [E:…] EMAIL, [T:…] PHONE, [I:…] NATIONAL_ID, [X:…] TAX_ID, [H:…] PASSPORT, [B:…] BANK_ACCOUNT, [A:…] ADDRESS (v2 and later sets).
Output: data/eval/<name>.jsonl and data/eval/<name>_manifest.json (SHA-256 of both files).
The sets were written before the Vietnamese model was trained and must not be used to tune it.
"""
from _bootstrap import ROOT
import argparse
import hashlib
import json
import re
import sys

TAGS = {'P': 'PERSON', 'E': 'EMAIL', 'T': 'PHONE', 'I': 'NATIONAL_ID', 'X': 'TAX_ID', 'H': 'PASSPORT', 'B': 'BANK_ACCOUNT', 'A': 'ADDRESS'}
MARK = re.compile(r'\[([PETIXHBA]):([^\[\]]+)\]')
SETS = {'vi_test_v1': 'Tiếng Việt', 'mixed_test_v1': 'Trộn Việt–Anh', 'vi_dev_v1': 'Tiếng Việt (dev, chỉ để chọn cấu hình)',
        'vi_dev_v2': 'Tiếng Việt có địa chỉ (dev)', 'mixed_dev_v1': 'Trộn Việt–Anh (dev)',
        'vi_test_v2': 'Tiếng Việt v2 (test, có địa chỉ)', 'mixed_test_v2': 'Trộn Việt–Anh v2 (test, có địa chỉ)',
        'vi_test_v3': 'Tiếng Việt v3 (test, thể loại mới)', 'mixed_test_v3': 'Trộn Việt–Anh v3 (test, thể loại mới)'}


def parse(source):
    docs = []
    blocks = [b.strip('\n') for b in source.split('###')]
    for block in blocks:
        lines = [line for line in block.split('\n') if not line.startswith('#')]
        raw = '\n'.join(lines).strip('\n')
        if not raw.strip():
            continue
        text, entities, pos = [], [], 0
        for m in MARK.finditer(raw):
            text.append(raw[pos:m.start()])
            start = sum(len(t) for t in text)
            text.append(m.group(2))
            entities.append({'start': start, 'end': start + len(m.group(2)), 'label': TAGS[m.group(1)]})
            pos = m.end()
        text.append(raw[pos:])
        text = ''.join(text)
        if '[' in text and MARK.search(text):
            raise ValueError('Nested or broken mark-up')
        docs.append({'uid': hashlib.sha256(text.encode()).hexdigest()[:16], 'text': text, 'entities': entities})
    return docs


def build(name):
    src = ROOT / f'data/eval/{name}.src.txt'
    docs = parse(src.read_text(encoding='utf-8'))
    out = ROOT / f'data/eval/{name}.jsonl'
    body = ''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in docs)
    counts = {}
    for d in docs:
        for e in d['entities']:
            counts[e['label']] = counts.get(e['label'], 0) + 1
    manifest = {'name': name, 'language': SETS[name], 'documents': len(docs), 'entities': counts,
                'documents_without_entities': sum(1 for d in docs if not d['entities']),
                'source': f'data/eval/{name}.src.txt', 'source_sha256': hashlib.sha256(src.read_bytes()).hexdigest(),
                'jsonl': f'data/eval/{name}.jsonl', 'jsonl_sha256': hashlib.sha256(body.encode('utf-8')).hexdigest(),
                'author': 'hand-written by Claude (AI) for this project; all names and numbers are invented',
                'locked_before': 'training of the Vietnamese model (ner-vi) and any tuning on these sets',
                'label_policy': 'titles excluded from PERSON; street/school/company names are not PERSON; '
                                'every phone number (personal, office, hotline) is PHONE; codes, OTPs, order ids are not labelled'}
    return out, body, ROOT / f'data/eval/{name}_manifest.json', manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='verify the locked files instead of writing them')
    args = parser.parse_args()
    bad = False
    for name in SETS:
        out, body, mpath, manifest = build(name)
        if args.check:
            locked = json.loads(mpath.read_text(encoding='utf-8'))
            ok = locked['jsonl_sha256'] == manifest['jsonl_sha256'] == hashlib.sha256(out.read_bytes()).hexdigest()
            print(name, 'OK' if ok else 'CHANGED')
            bad |= not ok
            continue
        out.write_text(body, encoding='utf-8', newline='\n')
        mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
        print(name, manifest['documents'], 'documents', manifest['entities'])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
