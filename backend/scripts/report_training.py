"""Build figures and Vietnamese model/evaluation reports from measured artifacts."""
from _bootstrap import ROOT
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


def percent(value):
    return 'N/A' if value is None else f'{value*100:.2f}%'


def table(headers, rows):
    return '\n'.join(['| '+' | '.join(headers)+' |', '| '+' | '.join(['---']*len(headers))+' |']
                     + ['| '+' | '.join(map(str, row))+' |' for row in rows])


def main():
    training = read('artifacts/ner/training_manifest.json')
    history = read('artifacts/ner/training_history.json')
    metrics = read('artifacts/metrics.json')
    errors = read('artifacts/error_examples.json')
    if metrics['model_version'] != training['model_version']:
        raise ValueError('Report artifacts refer to different checkpoints.')
    date = datetime.now(ZoneInfo('Asia/Saigon')).strftime('%d/%m/%Y')
    figures = ROOT/'reports/figures'
    figures.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False})
    epochs = [row['epoch'] for row in history]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    axes[0].plot(epochs, [row['train_loss'] for row in history], color='#087f8c', marker='o', ms=4)
    axes[0].set_yscale('log')
    axes[0].set(xlabel='Epoch', ylabel='Summed NER loss (log scale)', title='Training loss')
    validation_f1 = [100*row['validation']['micro']['f1'] for row in history]
    axes[1].plot(epochs, validation_f1, color='#7557a8', marker='o', ms=4)
    axes[1].axvline(training['best_epoch'], color='#a04828', linestyle='--', label=f'Best epoch: {training["best_epoch"]}')
    lower = max(0, 5*math.floor(min(validation_f1)/5)-5)
    upper = min(100, 5*math.ceil(max(validation_f1)/5)+5)
    axes[1].set(xlabel='Epoch', ylabel='Exact-span micro F1 (%)', title='Validation model selection', ylim=(lower, upper))
    axes[1].legend()
    for axis in axes:
        axis.grid(alpha=0.2)
    fig.savefig(figures/'training_curves.png', dpi=180)
    fig.savefig(figures/'training_curves.svg')
    plt.close(fig)

    labels = ['PERSON', 'EMAIL', 'PHONE', 'micro']
    modes = ['regex', 'ner', 'hybrid']
    colors = ['#8296a4', '#087f8c', '#7557a8']
    fig, axis = plt.subplots(figsize=(10, 5))
    fig.subplots_adjust(left=0.09, right=0.98, bottom=0.22, top=0.87)
    positions, width = np.arange(len(labels)), 0.25
    for index, (mode, color) in enumerate(zip(modes, colors, strict=True)):
        values = [100*(metrics['results'][mode][label]['f1'] or 0) for label in labels]
        bars = axis.bar(positions+(index-1)*width, values, width, label=mode.upper(), color=color)
        axis.bar_label(bars, labels=[f'{value:.1f}' for value in values], fontsize=9, padding=3)
    axis.set(xticks=positions, xticklabels=labels, ylabel='Exact-span F1 (%)', ylim=(0, 110),
             title=f'Test comparison: {metrics["results"]["hybrid"]["documents"]:,} frozen documents')
    axis.set_yticks([0, 20, 40, 60, 80, 100])
    axis.grid(axis='y', alpha=0.2)
    axis.set_axisbelow(True)
    axis.legend(loc='upper center', bbox_to_anchor=(0.5, -0.10), ncols=3, frameon=False)
    fig.savefig(figures/'test_f1_comparison.png', dpi=180, bbox_inches='tight', pad_inches=0.15)
    fig.savefig(figures/'test_f1_comparison.svg', bbox_inches='tight', pad_inches=0.15)
    plt.close(fig)

    micro_rows = []
    entity_rows = []
    mask_rows = []
    for mode in modes:
        result = metrics['results'][mode]
        micro = result['micro']
        micro_rows.append([mode.upper(), percent(micro['precision']), percent(micro['recall']), percent(micro['f1']),
                           micro['tp'], micro['fp'], micro['fn']])
        for label in labels[:-1]:
            row = result[label]
            entity_rows.append([mode.upper(), label, row['gold'], row['predicted'], percent(row['precision']),
                                percent(row['recall']), percent(row['f1'])])
        mask = result['masking']
        mask_rows.append([mode.upper(), mask['gold_entities_not_fully_masked'],
                          percent(mask['gold_entities_not_fully_masked_rate']),
                          mask['documents_with_remaining_gold'],
                          percent(mask['documents_with_remaining_gold_rate_all_documents']),
                          mask['non_gold_characters_selected']])
    hybrid = metrics['results']['hybrid']
    ner_metrics = metrics['results']['ner']['micro']
    delta = hybrid['micro']['f1']-ner_metrics['f1']
    best_mode = max(modes, key=lambda mode: metrics['results'][mode]['micro']['f1'] or 0)
    comparison = (
        f"Engine có exact F1 cao nhất: **{best_mode.upper()}**. Hybrid có chênh lệch "
        f"{hybrid['micro']['tp']-ner_metrics['tp']:+d} TP và {hybrid['micro']['fp']-ner_metrics['fp']:+d} FP so với NER. "
        f"Regex PHONE có {metrics['results']['regex']['PHONE']['fp']} FP theo gold. "
        f"Recall NER/hybrid là {percent(ner_metrics['recall'])}/{percent(hybrid['micro']['recall'])}; "
        f"Precision tương ứng {percent(ner_metrics['precision'])}/{percent(hybrid['micro']['precision'])}. "
        'Backend vẫn giữ contract hybrid đã thiết kế; việc thêm regex không tự đảm bảo chất lượng tốt hơn.'
    )
    current_observations = (
        'Các ca dễ giải thích khi demo: bỏ sót tên hiếm `Keyth`; nhầm địa danh `Jefferson Parish` thành PERSON; dự đoán `Dr. Smith` trong khi gold chỉ là `Smith`; nhầm URL `ftp://files.marketo.com` thành EMAIL. Có trường hợp số điện thoại bị NER gán EMAIL, rồi policy ưu tiên EMAIL giữ nhãn sai dù regex tìm được PHONE. Regex còn nhầm IP `192.168.1.10` thành PHONE. Đây là quan sát trên checkpoint đã cố định, chưa áp dụng sửa rule từ test.'
        if training['model_version'] == 'ner-6e39eb3b0f24' and metrics.get('rules_version') == 'privacy-slate-rules-v1'
        else 'Xem các ví dụ định tính dưới đây để phân biệt bỏ sót, sai boundary và sai nhãn; không dùng test để tối ưu rồi coi đó là đánh giá độc lập.'
    )
    error_rows = [[label, *(hybrid['errors'][label][key] for key in [
        'missed_entity', 'boundary_error', 'wrong_label', 'false_positive'])] for label in labels[:-1]]
    sections = [
        '# Kết quả training và đánh giá Privacy Slate',
        f'Ngày cập nhật: {date}. Model `{training["model_version"]}`. Đây là kết quả thực đo của một lần chạy seed {training["seed"]}.',
        f"Engine `{metrics['rules_version']}`; cohort **{metrics['split']}**. V2 chọn policy trên validation rồi đánh giá holdout mới, loại mọi UID/group của train/validation/test v1. Không so trực tiếp hai F1 ở hai test khác nhau để tuyên bố cải thiện.",
        '## 1. Training từ đầu',
        f"spaCy `blank('en')` + NER PERSON/EMAIL/PHONE, không dùng pretrained weights. Train {training['train_documents']:,} document; validation {training['validation_documents']:,}; test {hybrid['documents']:,} document giữ riêng. GPU backend `{training['backend']}`; inference đánh giá chạy CPU.",
        'Input là text gốc; target là các spans `(start, end, label)` đã strict-align với tokenizer. Embedding/tok2vec và NER đều học từ train. Kiến trúc lưu tại `artifacts/ner/model-best/config.cfg`: HashEmbedCNN tok2vec + transition-based NER. Các trường training trong config.cfg là default của spaCy CLI, không điều khiển custom loop này; hyperparameter thực dùng nằm trong `training_manifest.json` và history. Mỗi epoch chỉ dùng validation để chọn checkpoint, chưa đọc test.',
        table(['Thông số', 'Giá trị'], [
            ['GPU', 'NVIDIA GeForce RTX 3050 Laptop, 4 GB'], ['Epoch đã chạy', len(history)],
            ['Checkpoint được chọn', f"epoch {training['best_epoch']}"],
            ['Validation exact micro F1 tốt nhất', percent(training['validation_best_f1'])],
            ['Thời gian vòng train/validation/checkpoint', f"{training['elapsed_seconds']/60:.2f} phút"],
            ['Batch token budget', training['config']['batch_tokens']],
            ['Learning rate / dropout', f"{training['config']['learning_rate']} / {training['config']['dropout']}"],
            ['Patience / min delta', f"{training['config']['patience']} / {training['config']['min_delta']}"],
        ]),
        '![Training loss và validation F1](../../reports/figures/training_curves.png)',
        'Loss là tổng loss NER trong epoch, không phải accuracy. Checkpoint chọn bằng validation; test không dùng để chọn epoch hoặc sửa rule trong lần chạy này. Thời gian trên không gồm download/audit và thời gian đánh giá test. Seed và artifact được lưu, nhưng chưa chạy nhiều seed để ước lượng độ biến thiên.',
        'Trước run hoàn chỉnh, đã dừng một run batch 1.000 token để tối ưu thời gian; artifact giữ riêng ở `artifacts/history/initial-b1000/`. Đo trên 192 mẫu train cho thấy batch 4.000 nhanh hơn khoảng 3,3 lần trong phép thử nhỏ chạy đồng thời với run ban đầu (`reports/training_throughput.json`). Run hoàn chỉnh khởi tạo lại từ đầu với batch 4.000; không dùng checkpoint hoặc kết quả test để chọn batch. Không coi phép thử này là benchmark tăng tốc tổng quát.',
        '## 2. So sánh trên test cố định',
        table(['Engine', 'Precision', 'Recall', 'F1', 'TP', 'FP', 'FN'], micro_rows),
        'Exact match yêu cầu đúng cả start, end và label. Sai boundary tạo một FP và một FN. Regex không phát hiện PERSON; vẫn giữ PERSON trong mẫu số tổng để so sánh công bằng. N/A là mẫu số bằng 0, không thay bằng thành tích 100%.',
        '![So sánh F1 trên test](../../reports/figures/test_f1_comparison.png)',
        table(['Engine', 'Nhãn', 'Gold', 'Dự đoán', 'Precision', 'Recall', 'F1'], entity_rows),
        f'Chênh lệch micro F1 hybrid so với NER: **{delta*100:+.2f} điểm phần trăm**. Hybrid ưu tiên EMAIL > PHONE > PERSON khi overlap; bổ sung regex có thể vừa sửa bỏ sót vừa tạo false positive. Các kết quả này là đo trên test; không dùng chúng để sửa rule rồi vẫn gọi cùng tập này là test độc lập.',
        comparison,
        '## 3. Khi che toàn bộ spans engine phát hiện',
        table(['Engine', 'Gold chưa che hết', 'Tỷ lệ trên gold', 'Document còn gold', 'Tỷ lệ trên mọi document', 'Ký tự ngoài gold bị chọn'], mask_rows),
        'Đo trên vị trí ký tự gốc, không tìm chuỗi raw trong output. Gold bị che một phần vẫn tính chưa che hết, kể cả chỉ còn whitespace trong span; đây là quy ước coverage nghiêm ngặt, không tự chứng minh giá trị còn khôi phục được. Nhãn dự đoán sai nhưng che đủ vùng có thể đạt coverage, dù exact F1 vẫn sai. Ký tự ngoài gold bị chọn là overmasking theo annotation, không chứng minh chúng không nhạy cảm trong thực tế. Chỉ xét PERSON/EMAIL/PHONE, không phải tỷ lệ bảo mật.',
        f'Render đã kiểm chứng đầu ra tái tạo từ original slices trên {hybrid["renderer_documents_verified"]:,} document cho mỗi engine. Unit tests riêng kiểm tra bỏ chọn, occurrence lặp, placeholder collision, emoji và CRLF.',
        '## 4. Phân tích lỗi hybrid',
        table(['Nhãn', 'Bỏ sót hoàn toàn', 'Sai boundary', 'Đúng boundary/sai nhãn', 'False positive'], error_rows),
        'Ba cột lỗi gold đầu chia các FN thành nhóm loại trừ nhau. FP là đếm riêng; một trường hợp boundary có thể xuất hiện ở cả FN và FP, nên không cộng các cột thành số document lỗi.',
        current_observations,
    ]
    selected, seen = [], set()
    for item in errors['examples']:
        key = (item['label'], item['category'])
        if item['mode'] == 'hybrid' and key not in seen:
            selected.append(item)
            seen.add(key)
        if len(selected) == 8:
            break
    for item in selected:
        snippet = json.dumps({key: item[key] for key in ['category', 'label', 'uid', 'context_start', 'context', 'start', 'end', 'value', 'related']}, ensure_ascii=False, indent=2)
        sections.append('```json\n'+snippet.replace('`', '\\u0060')+'\n```')
    sections.extend([
        'Các ví dụ trên là dữ liệu synthetic từ nguồn NVIDIA, không phải văn bản người dùng. Chọn tối đa 4 ví dụ đầu mỗi mode/category/label; đây là minh họa định tính, không phải mẫu ngẫu nhiên. Danh sách đầy đủ: `artifacts/error_examples.json`.',
        '## 5. Giới hạn và cách trình bày',
        '- Dataset synthetic, chỉ ba nhãn P0; kết quả không đại diện mọi văn bản thực tế hoặc toàn bộ dữ liệu cá nhân.\n'
        '- Kiểm tra offset không phát hiện mọi lỗi ngữ nghĩa của annotation. Ví dụ test có gold EMAIL là chuỗi `email provided`; vẫn giữ nguyên gold khi tính metric, không loại sau khi xem dự đoán. Chuỗi đúng định dạng phone nhưng không được annotate cũng có thể bị tính FP, nên FP không đồng nghĩa chắc chắn không nhạy cảm.\n'
        '- Mapping ghép first/last name liền nhau bằng whitespace; gold/annotation nguồn vẫn có giới hạn.\n'
        '- Đã dedup UID và văn bản casefold/whitespace, chưa loại near-duplicate theo template/persona.\n'
        '- Bộ lấy mẫu không stratify; phân bố gold giữa train/validation/test khác nhau.\n'
        f'- Có {metrics["test_documents_over_api_text_limit"]} document test dài hơn giới hạn API 10.000 code point; benchmark chạy trên toàn bộ tập, không âm thầm lọc theo API.\n'
        '- Chưa đo generalization trên một nguồn độc lập hay nhiều seed. Cần người dùng rà soát trước khi chia sẻ.\n'
        '- Các thay đổi cải thiện tiếp theo phải quyết định từ development/validation; cần test mới nếu đã dùng test hiện tại để định hướng tối ưu.',
        '## 6. Artifact và tái lập',
        f"Checkpoint: `artifacts/ner/model-best/`; SHA-256 `{training['checkpoint_sha256']}`. Split manifest SHA-256 `{training['split_manifest_sha256']}`.",
        '`artifacts/ner/training_history.json`, `artifacts/ner/training_manifest.json`, `artifacts/metrics.json`, `artifacts/error_examples.json`. Chạy lại báo cáo/biểu đồ mà không đánh giá lại test: `python backend/scripts/report_training.py` trong môi trường dự án.',
    ])
    (ROOT/'docs/reports/training_evaluation.md').write_text('\n\n'.join(sections)+'\n', encoding='utf-8')
    card = [
        '# Model card — Privacy Slate NER',
        f'Ngày cập nhật: {date}. **Đã train từ đầu và đánh giá test**. Model `{training["model_version"]}`.',
        f"Kiến trúc spaCy blank English NER, ba nhãn PERSON/EMAIL/PHONE, không dùng pretrained weights. Train {training['train_documents']:,} / validation {training['validation_documents']:,} / test {hybrid['documents']:,}; seed {training['seed']}. Train GPU RTX 3050, backend {training['backend']}; inference CPU.",
        f"Đã chạy {len(history)} epoch, chọn epoch {training['best_epoch']} bằng validation exact micro F1 {percent(training['validation_best_f1'])}. Vòng training/validation/checkpoint mất {training['elapsed_seconds']/60:.2f} phút.",
        table(['Engine test', 'Precision', 'Recall', 'F1', 'TP', 'FP', 'FN'], micro_rows),
        'Chi tiết theo nhãn, lỗi và masking: [training_evaluation.md](training_evaluation.md). Các metric phản ánh benchmark synthetic ba nhãn; không bảo đảm loại bỏ mọi dữ liệu cá nhân. Người dùng cần rà soát output.',
        comparison+' Các quy tắc được giữ nguyên trong lần đánh giá này; cần dùng validation để quyết định cải tiến tiếp theo và test mới nếu đã tối ưu theo các lỗi test hiện tại.',
        f"Checkpoint `artifacts/ner/model-best`; SHA-256 `{training['checkpoint_sha256']}`; split SHA-256 `{training['split_manifest_sha256']}`. API kiểm tra manifest/checksum và chạy hybrid bằng checkpoint này.",
        'Nguồn: [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), CC BY 4.0. Mapping, audit, subset và giới hạn nguồn: [dataset_card.md](dataset_card.md). Chưa đánh giá trên nguồn thực tế độc lập hoặc nhiều seed; dedup hiện tại không loại mọi template/persona gần trùng.',
    ]
    (ROOT/'docs/reports/model_card.md').write_text('\n\n'.join(card)+'\n', encoding='utf-8')
    engine = read('artifacts/engine_manifest.json')
    engine.update({'status': 'project_ner_trained_and_evaluated', 'ner_status': 'trained',
                   'model_version': training['model_version'], 'checkpoint_sha256': training['checkpoint_sha256'],
                   'metrics_status': 'evaluated', 'regex_version': metrics['rules_version'], 'evaluation_split': metrics['split'], 'split_manifest_sha256': training['split_manifest_sha256']})
    (ROOT/'artifacts/engine_manifest.json').write_text(json.dumps(engine, indent=2), encoding='utf-8')
    print('Generated docs/reports/training_evaluation.md, model_card.md, figures and engine manifest.')


if __name__ == '__main__':
    main()
