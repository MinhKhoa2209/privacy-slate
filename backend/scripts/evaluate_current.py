"""Evaluate the engine that the app serves now and write reports/current/evaluation.json.

  python backend/scripts/evaluate_current.py

Datasets (each checked against its locked manifest before scoring):
  en_holdout_v3  English Nemotron holdout v3 (3,000 docs). Scored once for v3 already, so this is a
                 regression check of v4, not an independent estimate. Only PERSON/EMAIL/PHONE are annotated.
  vi_test_v2     Hand-written Vietnamese test set (380 docs, eight labels incl. ADDRESS). Written and locked
                 before the v4.1 tuning, which used only the dev sets; scored once.
  mixed_test_v2  Hand-written Vietnamese-English test set (160 docs), same protocol.
  vi_test_v1, mixed_test_v1  The v4 test sets. Their errors were read after v4, so they are no longer
                 independent; kept as a seen regression check (seven labels, no ADDRESS).
The evaluation page shows this report only while engine sources, rules, models and manifests still match.
"""
from _bootstrap import ROOT
from datetime import datetime, timezone
import hashlib
import json
import sys

from backend.app.nlp import engine
from backend.app.nlp.entities import LABELS
from backend.app.nlp.span_resolver import resolve
from backend.app.services.model_registry import ModelRegistry
from backend.v4_eval import evaluate

EN = ('PERSON', 'EMAIL', 'PHONE')
DATASETS = [
    {'id': 'en_holdout_v3', 'title': 'Tiếng Anh · holdout v3', 'language': 'en', 'labels': EN,
     'jsonl': 'data/benchmark/v3/holdout.jsonl', 'manifest_path': 'artifacts/v3/holdout_manifest.json', 'sha_key': 'sha256_jsonl',
     'independent': False,
     'note': 'Văn bản tổng hợp NVIDIA Nemotron-PII. Holdout này đã được chấm một lần cho v3; lớp tiếng Anh của v4 giữ nguyên '
             'model và policy, các thay đổi khác chỉ phát triển trên validation, nên đây là kiểm tra hồi quy.'},
    {'id': 'vi_test_v2', 'title': 'Tiếng Việt · test v2', 'language': 'vi', 'labels': LABELS,
     'jsonl': 'data/eval/vi_test_v2.jsonl', 'manifest_path': 'data/eval/vi_test_v2_manifest.json', 'sha_key': 'jsonl_sha256',
     'independent': True,
     'note': 'Tập mới do Claude soạn và gán nhãn thủ công (tên, số, địa chỉ đều giả), viết và khóa bằng manifest trước khi chỉnh '
             'v4.1; quy tắc chỉ được chỉnh trên các tập dev, tập này chấm một lần. Cùng một tác giả viết quy tắc và dữ liệu, '
             'nên kết quả có thể lạc quan so với văn bản thật.'},
    {'id': 'mixed_test_v2', 'title': 'Trộn Việt – Anh · test v2', 'language': 'mixed', 'labels': LABELS,
     'jsonl': 'data/eval/mixed_test_v2.jsonl', 'manifest_path': 'data/eval/mixed_test_v2_manifest.json', 'sha_key': 'jsonl_sha256',
     'independent': True,
     'note': 'Tập mới do Claude soạn thủ công: email, chat, ghi chú họp, hồ sơ trộn tiếng Việt và tiếng Anh; cùng quy trình '
             'khóa trước và chấm một lần như test v2 tiếng Việt.'},
    {'id': 'vi_test_v1', 'title': 'Tiếng Việt · test v1 (đã xem)', 'language': 'vi', 'labels': LABELS[:7],
     'jsonl': 'data/eval/vi_test_v1.jsonl', 'manifest_path': 'data/eval/vi_test_v1_manifest.json', 'sha_key': 'jsonl_sha256',
     'independent': False,
     'note': 'Tập test của v4. Lỗi trên tập này đã được đọc sau khi chấm v4, nên nay chỉ là kiểm tra hồi quy. Không gán nhãn địa chỉ.'},
    {'id': 'mixed_test_v1', 'title': 'Trộn · test v1 (đã xem)', 'language': 'mixed', 'labels': LABELS[:7],
     'jsonl': 'data/eval/mixed_test_v1.jsonl', 'manifest_path': 'data/eval/mixed_test_v1_manifest.json', 'sha_key': 'jsonl_sha256',
     'independent': False,
     'note': 'Tập test trộn của v4, nay đã xem; giữ làm kiểm tra hồi quy. Không gán nhãn địa chỉ.'},
]


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    registry = ModelRegistry()
    registry.load()
    if not registry.ready:
        print('English model not ready:', registry.failure)
        return 1
    report = {'evaluated_at_utc': datetime.now(timezone.utc).isoformat(),
              'engine': {'rules_version': engine.VERSION, 'source_hashes': engine.source_hashes(),
                         'en_model_version': registry.version, 'vi_model_version': registry.vi_version},
              'datasets': [], 'examples': []}
    for d in DATASETS:
        manifest = json.loads((ROOT / d['manifest_path']).read_text(encoding='utf-8'))
        if sha(d['jsonl']) != manifest[d['sha_key']]:
            print('dataset does not match its locked manifest:', d['id'])
            return 1
        records = [json.loads(line) for line in (ROOT / d['jsonl']).read_text(encoding='utf-8').splitlines()]
        cache = {}

        def predict(text, mode, vi=True):
            k = (text, mode, vi)
            if k not in cache:
                cache[k] = engine.analyze(text, registry.nlp, registry.vi_nlp if vi else None, mode)[0]
            return cache[k]
        modes = {m: evaluate(records, lambda t, m=m: predict(t, m), d['labels']) for m in engine.SENSITIVITY}
        entry = {k: d[k] for k in ('id', 'title', 'language', 'independent', 'note')}
        entry.update({'labels': list(d['labels']), 'documents': len(records), 'manifest_path': d['manifest_path'],
                      'manifest_sha256': sha(d['manifest_path']), 'modes': modes})
        if d['language'] != 'en' and registry.vi_nlp is not None:
            entry['ablation'] = {'Quy tắc + model tiếng Việt': modes['balanced'],
                                 'Chỉ quy tắc': evaluate(records, lambda t: predict(t, 'balanced', False), d['labels'], 0)}
        report['datasets'].append(entry)
        if d['language'] != 'en':
            for r in records:
                spans, _ = resolve(r['text'], predict(r['text'], 'balanced'))
                pred = {(s.start, s.end, s.label) for s in spans}
                gold = {(e['start'], e['end'], e['label']) for e in r['entities']}
                for kind, items in (('missed', gold - pred), ('false_alarm', pred - gold)):
                    for a, b, label in sorted(items):
                        report['examples'].append({'dataset': d['id'], 'kind': kind, 'label': label, 'value': r['text'][a:b],
                                                   'context': r['text'][max(0, a - 40):b + 40].replace('\n', ' ')})
        print(d['id'], {m: round(v['micro']['f1'] or 0, 4) for m, v in modes.items()})
    out = ROOT / 'reports/current/evaluation.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('wrote', out.relative_to(ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
