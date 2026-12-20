"""Generate docs/reports/training_evaluation_v3.md from v3 artifacts (no hand-copied numbers)."""
from _bootstrap import ROOT
import json


def load(relative):
    path = ROOT / relative
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None


def pct(x):
    return 'N/A' if x is None else f'{x * 100:.2f}%'


def ci(pair):
    return 'N/A' if not pair else f'{pair[0] * 100:.2f}–{pair[1] * 100:.2f}%'


def main():
    split, holdout = load('artifacts/v3/split_manifest.json'), load('artifacts/v3/holdout_manifest.json')
    summary, state = load('artifacts/v3/experiments/summary.json') or {}, load('artifacts/v3/experiments/state.json') or {}
    rule, policy = load('configs/v3/selection_rule.json'), load('reports/v3/policy_selection.json')
    final, latency, train = load('reports/v3/final_report.json'), load('reports/v3/latency.json'), load('artifacts/ner/training_manifest.json')
    L = ['# Báo cáo huấn luyện và đánh giá v3', '',
         '> Tự sinh bởi `backend/scripts/v3/report_v3.py` từ các file kết quả; không chép số bằng tay.', '']
    L += ['## 1. Giao thức', '',
          f"- Validation v3: {split['splits']['validation']['documents']:,} document (mỗi UID một document), lấy từ official train. "
          f"Train: {split['splits']['train']['documents']:,} document (cả hai biến thể us/intl của mỗi UID).",
          f"- Holdout v3: {holdout['summary']['documents']:,} document từ official test, khóa lúc {holdout['locked_at_utc'][:19]} UTC, trước mọi thí nghiệm; "
          f"{holdout['summary']['primary_entities_total']:,} entity gold (PERSON {holdout['summary']['primary_entities']['PERSON']:,}, "
          f"EMAIL {holdout['summary']['primary_entities']['EMAIL']:,}, PHONE {holdout['summary']['primary_entities']['PHONE']:,}).",
          f"- Quy tắc chọn (`configs/v3/selection_rule.json`): giữ thành phần nếu F1 trung bình qua seed {rule['seeds']} tăng ≥ "
          f"{rule['keep_component_if']['mean_f1_gain_at_least'] * 100:.1f} điểm và Recall giảm ≤ {rule['keep_component_if']['mean_recall_drop_at_most'] * 100:.1f} điểm.",
          ]
    if rule.get('amendment'):
        L.append(f"- Điều chỉnh ngày {rule['amendment']['date']}: {rule['amendment']['reason']}. " + '; '.join(rule['amendment']['changes']) + '.')
    L.append('- Lưu ý phân bố: official test có mật độ PERSON cao hơn official train, nên điểm validation và holdout không so trực tiếp với nhau.')
    L += ['', '## 2. Thí nghiệm trên validation (NER-only, trung bình theo seed)', '',
          '| Thí nghiệm | Seed | Precision | Recall | F1 | ±std |', '|---|---:|---:|---:|---:|---:|']
    for key, s in summary.items():
        L.append(f"| {key} | {len(s['seeds'])} | {pct(s['precision_mean'])} | {pct(s['recall_mean'])} | {pct(s['f1_mean'])} | {s['f1_std'] * 100:.2f} |")
    if state.get('decisions'):
        L += ['', '### Quyết định theo từng thành phần', '', '| Thành phần | ΔF1 | ΔRecall | Kết luận |', '|---|---:|---:|---|']
        for d in state['decisions']:
            L.append(f"| {d['component']} | {d['f1_gain'] * 100:+.2f} | {d['recall_change'] * 100:+.2f} | {'Giữ' if d['kept'] else 'Bỏ'} |")
    if train:
        L += ['', f"Model được đưa vào app: `{train['model_version']}` (run `{train.get('source_run')}`, khởi tạo `{train['initialization']}`, "
              f"không dùng trọng số ngoài). Validation: P {pct(train['validation']['precision'])}, R {pct(train['validation']['recall'])}, "
              f"F1 {pct(train['validation']['f1'])}."]
    if policy:
        L += ['', '## 3. Hậu xử lý (chọn trên validation)', '',
              f"Các bước được chọn: {', '.join(policy['selected_steps']) or 'không'}. NER-only F1 {pct(policy['ner_only']['f1'])} → "
              f"sau hậu xử lý F1 {pct(policy['selected']['micro']['f1'])} "
              f"(ΔF1 {policy['selected_vs_ner_only']['f1']['delta'] * 100:+.2f} điểm, CI 95% {ci(policy['selected_vs_ner_only']['f1']['ci95'])})."]
    if final:
        h = final['holdout']
        L += ['', f"## 4. Holdout v3 ({h['documents']:,} document, chấm một lần sau khi đóng băng)", '',
              '| Engine | Precision | Recall | F1 | CI 95% F1 | F2 |', '|---|---:|---:|---:|---:|---:|']
        for name, e in h['engines'].items():
            L.append(f"| {name} | {pct(e['precision'])} | {pct(e['recall'])} | {pct(e['f1'])} | {ci(e['ci95'].get('f1'))} | {pct(e.get('f2'))} |")
        L += ['', '### So sánh cặp (paired bootstrap, cùng document)', '', '| So sánh | ΔF1 | CI 95% | Có ý nghĩa |', '|---|---:|---:|---|']
        for name, p in h.get('paired', {}).items():
            L.append(f"| {name} | {p['f1']['delta'] * 100:+.2f} | {ci(p['f1']['ci95'])} | {'Có' if p['f1']['significant'] else 'Không'} |")
        L += ['', '### Theo nhãn (hybrid v3)', '', '| Nhãn | Precision | Recall | F1 | TP | FP | FN |', '|---|---:|---:|---:|---:|---:|---:|']
        for label, x in h['per_label']['hybrid_v3'].items():
            L.append(f"| {label} | {pct(x['precision'])} | {pct(x['recall'])} | {pct(x['f1'])} | {x['tp']} | {x['fp']} | {x['fn']} |")
        L += ['', '### Theo lát cắt (hybrid v3, micro F1)', '', '| Lát cắt | F1 | Gold |', '|---|---:|---:|']
        for name, x in sorted(final['slices'].items()):
            L.append(f"| {name} | {pct(x['f1'])} | {x['gold']} |")
    if latency:
        L += ['', '## 5. Độ trễ CPU', '', f"Máy: {latency['machine']['processor'] or latency['machine']['platform']}; {latency['samples_per_cell']} mẫu/ô.", '',
              '| Ký tự | Độ nhạy | p50 | p95 | Ngân sách p95 |', '|---:|---|---:|---:|---:|']
        for r in latency['rows']:
            L.append(f"| {r['characters']} | {r['sensitivity']} | {r['p50_ms']:.1f} ms | {r['p95_ms']:.1f} ms | {r['budget_p95_ms']:.0f} ms |")
    L += ['', '## 6. Giới hạn', '',
          '- Dữ liệu synthetic từ một nguồn; chưa chứng minh khả năng tổng quát sang văn bản thật.',
          '- Chỉ tiếng Anh; ba nhãn PERSON/EMAIL/PHONE được phục vụ.',
          '- Số seed ít (theo điều chỉnh kế hoạch), nên độ lệch chuẩn giữa seed chỉ mang tính tham khảo.',
          '- Confidence theo beam của model train greedy không đáng tin nên không được dùng.']
    out = ROOT / 'docs/reports/training_evaluation_v3.md'
    out.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('wrote', out.relative_to(ROOT).as_posix(), len(L), 'lines')
    if train and final:
        write_model_card(train, final, split, holdout, policy, latency, state)


def write_model_card(train, final, split, holdout, policy, latency, state):
    spec, h = train['spec'], final['holdout']
    hy, v2 = h['engines']['hybrid_v3'], h['engines'].get('hybrid_v2_shipped')
    kept = [d['component'] for d in state.get('decisions', []) if d['kept']]
    dropped = [d['component'] for d in state.get('decisions', []) if not d['kept']]
    M = ['# Model card — Privacy Slate NER v3', '',
         f"Model `{train['model_version']}`; checkpoint SHA-256 `{train['checkpoint_sha256']}`. Khởi tạo: `{train['initialization']}`; "
         'không dùng trọng số bên ngoài (`external_weights: false`). Mọi vector và tok2vec pretrain (nếu có) đều tự học trên corpus Nemotron-PII đã loại validation/holdout.', '',
         '## Kiến trúc và huấn luyện', '',
         f"- spaCy 3.8, tok2vec MultiHashEmbed + MaxoutWindowEncoder (width {spec.get('width', 96)}, depth {spec.get('depth', 4)}), NER transition-based (hidden {spec.get('hidden', 64)}).",
         f"- Static vectors tự train: {'có' if spec.get('vectors') else 'không'}; tự pretrain tok2vec: {'có' if spec.get('pretrain') else 'không'}; "
         f"lịch LR: {spec.get('schedule')}; augmentation: {'có' if spec.get('augment') else 'không'}; nhãn phụ: {spec.get('mode')}.",
         f"- Dữ liệu: {split['splits']['train']['documents']:,} document train, {split['splits']['validation']['documents']:,} validation (mỗi UID một document); GPU RTX 3050; inference CPU.",
         f"- Thành phần được giữ theo quy tắc khai báo trước: {', '.join(kept) or 'không'}; bị bỏ: {', '.join(dropped) or 'không'}.",
         f"- Hậu xử lý (chọn trên validation): {', '.join(policy['selected_steps']) if policy else 'N/A'}.", '',
         f"## Kết quả holdout v3 ({h['documents']:,} document, chấm một lần)", '',
         '| Engine | Precision | Recall | F1 | CI 95% F1 |', '|---|---:|---:|---:|---:|']
    for name in ['regex_v2', 'ner_v3', 'hybrid_v3', 'hybrid_v3_recall', 'hybrid_v3_precision', 'hybrid_v2_shipped', 'hybrid_e0']:
        if name in h['engines']:
            e = h['engines'][name]
            M.append(f"| {name} | {pct(e['precision'])} | {pct(e['recall'])} | {pct(e['f1'])} | {ci(e['ci95'].get('f1'))} |")
    if v2:
        p = h['paired'].get('hybrid_v3_vs_hybrid_v2_shipped')
        M += ['', f"So với hệ thống v2 trên cùng holdout: ΔF1 {p['f1']['delta'] * 100:+.2f} điểm (CI 95% {ci(p['f1']['ci95'])})." if p else '']
    if latency:
        worst = max(latency['rows'], key=lambda r: r['p95_ms'] / r['budget_p95_ms'])
        M += ['', f"Độ trễ CPU p95 lớn nhất so với ngân sách: {worst['p95_ms']:.1f} ms cho {worst['characters']} ký tự ({worst['sensitivity']}), ngân sách {worst['budget_p95_ms']:.0f} ms."]
    M += ['', '## Giới hạn', '',
          '- Dữ liệu synthetic một nguồn (NVIDIA Nemotron-PII, CC BY 4.0); chưa đánh giá trên văn bản thật độc lập.',
          '- Chỉ tiếng Anh; phục vụ PERSON/EMAIL/PHONE. Output luôn cần người rà soát.',
          '- Ít seed; validation (official train) và holdout (official test) có phân bố PERSON khác nhau.', '',
          'Chi tiết: [training_evaluation_v3.md](training_evaluation_v3.md). Bản v2: [training_evaluation.md](training_evaluation.md).']
    (ROOT / 'docs/reports/model_card.md').write_text('\n'.join(x for x in M if x is not None) + '\n', encoding='utf-8')
    print('wrote docs/reports/model_card.md')


if __name__ == '__main__':
    main()
