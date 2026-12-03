# Kết quả training và đánh giá Privacy Slate

Ngày cập nhật: 03/12/2026. Model `ner-6e39eb3b0f24`. Đây là kết quả thực đo của một lần chạy seed 42.

Engine `privacy-slate-rules-v2`; cohort **fresh_holdout_v2**. V2 chọn policy trên validation rồi đánh giá holdout mới, loại mọi UID/group của train/validation/test v1. Không so trực tiếp hai F1 ở hai test khác nhau để tuyên bố cải thiện.

## 1. Training từ đầu

spaCy `blank('en')` + NER PERSON/EMAIL/PHONE, không dùng pretrained weights. Train 6,000 document; validation 1,000; test 1,000 document giữ riêng. GPU backend `cupy`; inference đánh giá chạy CPU.

Input là text gốc; target là các spans `(start, end, label)` đã strict-align với tokenizer. Embedding/tok2vec và NER đều học từ train. Kiến trúc lưu tại `artifacts/ner/model-best/config.cfg`: HashEmbedCNN tok2vec + transition-based NER. Các trường training trong config.cfg là default của spaCy CLI, không điều khiển custom loop này; hyperparameter thực dùng nằm trong `training_manifest.json` và history. Mỗi epoch chỉ dùng validation để chọn checkpoint, chưa đọc test.

| Thông số | Giá trị |
| --- | --- |
| GPU | NVIDIA GeForce RTX 3050 Laptop, 4 GB |
| Epoch đã chạy | 12 |
| Checkpoint được chọn | epoch 7 |
| Validation exact micro F1 tốt nhất | 93.97% |
| Thời gian vòng train/validation/checkpoint | 17.36 phút |
| Batch token budget | 4000 |
| Learning rate / dropout | 0.001 / 0.2 |
| Patience / min delta | 5 / 0.001 |

![Training loss và validation F1](../../reports/figures/training_curves.png)

Loss là tổng loss NER trong epoch, không phải accuracy. Checkpoint chọn bằng validation; test không dùng để chọn epoch hoặc sửa rule trong lần chạy này. Thời gian trên không gồm download/audit và thời gian đánh giá test. Seed và artifact được lưu, nhưng chưa chạy nhiều seed để ước lượng độ biến thiên.

Trước run hoàn chỉnh, đã dừng một run batch 1.000 token để tối ưu thời gian; artifact giữ riêng ở `artifacts/ner-initial-b1000/`. Đo trên 192 mẫu train cho thấy batch 4.000 nhanh hơn khoảng 3,3 lần trong phép thử nhỏ chạy đồng thời với run ban đầu (`reports/training_throughput.json`). Run hoàn chỉnh khởi tạo lại từ đầu với batch 4.000; không dùng checkpoint hoặc kết quả test để chọn batch. Không coi phép thử này là benchmark tăng tốc tổng quát.

## 2. So sánh trên test cố định

| Engine | Precision | Recall | F1 | TP | FP | FN |
| --- | --- | --- | --- | --- | --- | --- |
| REGEX | 99.03% | 34.36% | 51.02% | 612 | 6 | 1169 |
| NER | 96.16% | 91.30% | 93.66% | 1626 | 65 | 155 |
| HYBRID | 96.46% | 91.80% | 94.07% | 1635 | 60 | 146 |

Exact match yêu cầu đúng cả start, end và label. Sai boundary tạo một FP và một FN. Regex không phát hiện PERSON; vẫn giữ PERSON trong mẫu số tổng để so sánh công bằng. N/A là mẫu số bằng 0, không thay bằng thành tích 100%.

![So sánh F1 trên test](../../reports/figures/test_f1_comparison.png)

| Engine | Nhãn | Gold | Dự đoán | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- | --- |
| REGEX | PERSON | 1054 | 0 | N/A | 0.00% | 0.00% |
| REGEX | EMAIL | 471 | 468 | 100.00% | 99.36% | 99.68% |
| REGEX | PHONE | 256 | 150 | 96.00% | 56.25% | 70.94% |
| NER | PERSON | 1054 | 978 | 95.40% | 88.52% | 91.83% |
| NER | EMAIL | 471 | 472 | 98.94% | 99.15% | 99.05% |
| NER | PHONE | 256 | 241 | 93.78% | 88.28% | 90.95% |
| HYBRID | PERSON | 1054 | 978 | 95.40% | 88.52% | 91.83% |
| HYBRID | EMAIL | 471 | 468 | 100.00% | 99.36% | 99.68% |
| HYBRID | PHONE | 256 | 249 | 93.98% | 91.41% | 92.67% |

Chênh lệch micro F1 hybrid so với NER: **+0.41 điểm phần trăm**. Hybrid ưu tiên EMAIL > PHONE > PERSON khi overlap; bổ sung regex có thể vừa sửa bỏ sót vừa tạo false positive. Các kết quả này là đo trên test; không dùng chúng để sửa rule rồi vẫn gọi cùng tập này là test độc lập.

Engine có exact F1 cao nhất: **HYBRID**. Hybrid có chênh lệch +9 TP và -5 FP so với NER. Regex PHONE có 6 FP theo gold. Recall NER/hybrid là 91.30%/91.80%; Precision tương ứng 96.16%/96.46%. Backend vẫn giữ contract hybrid đã thiết kế; việc thêm regex không tự đảm bảo chất lượng tốt hơn.

## 3. Khi che toàn bộ spans engine phát hiện

| Engine | Gold chưa che hết | Tỷ lệ trên gold | Document còn gold | Tỷ lệ trên mọi document | Ký tự ngoài gold bị chọn |
| --- | --- | --- | --- | --- | --- |
| REGEX | 1169 | 65.64% | 551 | 55.10% | 72 |
| NER | 146 | 8.20% | 95 | 9.50% | 733 |
| HYBRID | 137 | 7.69% | 91 | 9.10% | 610 |

Đo trên vị trí ký tự gốc, không tìm chuỗi raw trong output. Gold bị che một phần vẫn tính chưa che hết, kể cả chỉ còn whitespace trong span; đây là quy ước coverage nghiêm ngặt, không tự chứng minh giá trị còn khôi phục được. Nhãn dự đoán sai nhưng che đủ vùng có thể đạt coverage, dù exact F1 vẫn sai. Ký tự ngoài gold bị chọn là overmasking theo annotation, không chứng minh chúng không nhạy cảm trong thực tế. Chỉ xét PERSON/EMAIL/PHONE, không phải tỷ lệ bảo mật.

Render đã kiểm chứng đầu ra tái tạo từ original slices trên 1,000 document cho mỗi engine. Unit tests riêng kiểm tra bỏ chọn, occurrence lặp, placeholder collision, emoji và CRLF.

## 4. Phân tích lỗi hybrid

| Nhãn | Bỏ sót hoàn toàn | Sai boundary | Đúng boundary/sai nhãn | False positive |
| --- | --- | --- | --- | --- |
| PERSON | 112 | 9 | 0 | 45 |
| EMAIL | 3 | 0 | 0 | 0 |
| PHONE | 22 | 0 | 0 | 15 |

Ba cột lỗi gold đầu chia các FN thành nhóm loại trừ nhau. FP là đếm riêng; một trường hợp boundary có thể xuất hiện ở cả FN và FP, nên không cộng các cột thành số document lỗi.

Xem các ví dụ định tính dưới đây để phân biệt bỏ sót, sai boundary và sai nhãn; không dùng test để tối ưu rồi coi đó là đánh giá độc lập.

```json
{
  "category": "false_positive",
  "label": "PHONE",
  "uid": "2b19840ce3c64ce0bb7ee24169a1aeca",
  "context_start": 1570,
  "context": "                       |                  | Yes      |\n| Fax Number           | 321-747-5796                                   |                  |           |",
  "start": 1650,
  "end": 1662,
  "value": "321-747-5796",
  "related": []
}
```

```json
{
  "category": "missed_entity",
  "label": "PERSON",
  "uid": "cb4a6ef39627444d94dcfcdcb51161e6",
  "context_start": 371,
  "context": "ount: $100\n\n**Signature**\n\nSignature:_____________________________\n\nPrint Name: Simone Ellerman\n\nDate:______________________",
  "start": 451,
  "end": 466,
  "value": "Simone Ellerman",
  "related": []
}
```

```json
{
  "category": "false_positive",
  "label": "PERSON",
  "uid": "a93f583c2133451499e56bd3c50b634b",
  "context_start": 551,
  "context": " card 5478 3612 9034 5672 is not being used for any unauthorized transactions.\n\nTomorrow will focus on upper body. I'll need to make a call to the fax number 986-498-16",
  "start": 631,
  "end": 639,
  "value": "Tomorrow",
  "related": []
}
```

```json
{
  "category": "missed_entity",
  "label": "EMAIL",
  "uid": "41888eef11bf4a20b7ea748de099506a",
  "context_start": 560,
  "context": "on is projected to be within six months, with regular progress updates provided via email to romeowong24@icloud.com. Deliverables will include a detailed report, system ",
  "start": 640,
  "end": 649,
  "value": "via email",
  "related": []
}
```

```json
{
  "category": "boundary_error",
  "label": "PERSON",
  "uid": "0021d143dc324f9a81d6b619fd900198",
  "context_start": 4,
  "context": "tle Page**\n\n**Report Name:** Global Finance Sector Market Analysis\n\n**Author:** Rene J\n\n**Date:** 2023-07-15\n\n**Contact:** renej21@icloud.com\n\n**Table of Contents**",
  "start": 84,
  "end": 88,
  "value": "Rene",
  "related": [
    {
      "start": 84,
      "end": 90,
      "label": "PERSON",
      "value": "Rene J"
    }
  ]
}
```

```json
{
  "category": "missed_entity",
  "label": "PHONE",
  "uid": "9d83a7531a4646a3a950f70a2a65d9ca",
  "context_start": 46,
  "context": "zewski, am writing to cancel my service with your company. My account number is 619-792-6826, and my contact information is as follows: email kimberly.rydzewski@protonmail.",
  "start": 126,
  "end": 138,
  "value": "619-792-6826",
  "related": []
}
```

Các ví dụ trên là dữ liệu synthetic từ nguồn NVIDIA, không phải văn bản người dùng. Chọn tối đa 4 ví dụ đầu mỗi mode/category/label; đây là minh họa định tính, không phải mẫu ngẫu nhiên. Danh sách đầy đủ: `artifacts/error_examples.json`.

## 5. Giới hạn và cách trình bày

- Dataset synthetic, chỉ ba nhãn P0; kết quả không đại diện mọi văn bản thực tế hoặc toàn bộ dữ liệu cá nhân.
- Kiểm tra offset không phát hiện mọi lỗi ngữ nghĩa của annotation. Ví dụ test có gold EMAIL là chuỗi `email provided`; vẫn giữ nguyên gold khi tính metric, không loại sau khi xem dự đoán. Chuỗi đúng định dạng phone nhưng không được annotate cũng có thể bị tính FP, nên FP không đồng nghĩa chắc chắn không nhạy cảm.
- Mapping ghép first/last name liền nhau bằng whitespace; gold/annotation nguồn vẫn có giới hạn.
- Đã dedup UID và văn bản casefold/whitespace, chưa loại near-duplicate theo template/persona.
- Bộ lấy mẫu không stratify; phân bố gold giữa train/validation/test khác nhau.
- Có 0 document test dài hơn giới hạn API 10.000 code point; benchmark chạy trên toàn bộ tập, không âm thầm lọc theo API.
- Chưa đo generalization trên một nguồn độc lập hay nhiều seed. Cần người dùng rà soát trước khi chia sẻ.
- Các thay đổi cải thiện tiếp theo phải quyết định từ development/validation; cần test mới nếu đã dùng test hiện tại để định hướng tối ưu.

## 6. Artifact và tái lập

Checkpoint: `artifacts/ner/model-best/`; SHA-256 `6e39eb3b0f2448eef34c83f8cce3a9f581cc9115e6fe25b1792fca689a53970d`. Split manifest SHA-256 `b5a2f114e13f37fef0954e5a2ea78783feaef80e75bde6661f4b66b94240fbb2`.

`artifacts/ner/training_history.json`, `artifacts/ner/training_manifest.json`, `artifacts/metrics.json`, `artifacts/error_examples.json`. Chạy lại báo cáo/biểu đồ mà không đánh giá lại test: `python backend/scripts/report_training.py` trong môi trường dự án.
