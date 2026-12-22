# Model card — Privacy Slate NER v3

Model `ner-745f3e7a2fae`; checkpoint SHA-256 `745f3e7a2faebcbbcb190ac3460c5178e100ea5e48566573903bc14c92f5bea2`. Khởi tạo: `from_scratch`; không dùng trọng số bên ngoài (`external_weights: false`). Mọi vector và tok2vec pretrain (nếu có) đều tự học trên corpus Nemotron-PII đã loại validation/holdout.

## Kiến trúc và huấn luyện

- spaCy 3.8, tok2vec MultiHashEmbed + MaxoutWindowEncoder (width 96, depth 4), NER transition-based (hidden 64).
- Static vectors tự train: có; tự pretrain tok2vec: không; lịch LR: warmup_linear; augmentation: không; nhãn phụ: primary.
- Dữ liệu: 93,248 document train, 3,000 validation (mỗi UID một document); GPU RTX 3050; inference CPU.
- Thành phần được giữ theo quy tắc khai báo trước: static_vectors, schedule; bị bỏ: aux_labels, pretrain, augmentation.
- Hậu xử lý (chọn trên validation): .

## Kết quả holdout v3 (3,000 document, chấm một lần)

| Engine | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|
| regex_v2 | 99.70% | 37.27% | 54.26% | 52.65–55.62% |
| ner_v3 | 98.75% | 98.53% | 98.64% | 98.31–98.94% |
| hybrid_v3 | 98.75% | 98.53% | 98.64% | 98.31–98.94% |
| hybrid_v3_recall | 96.61% | 99.04% | 97.81% | 97.34–98.21% |
| hybrid_v3_precision | 98.85% | 98.45% | 98.65% | 98.33–98.96% |
| hybrid_v2_shipped | 95.09% | 88.72% | 91.79% | 91.01–92.57% |
| hybrid_e0 | 97.56% | 89.09% | 93.13% | 92.35–93.82% |

So với hệ thống v2 trên cùng holdout: ΔF1 +6.84 điểm (CI 95% 6.14–7.55%).

Độ trễ CPU p95 lớn nhất so với ngân sách: 29.6 ms cho 3000 ký tự (recall), ngân sách 300 ms.

## Giới hạn

- Dữ liệu synthetic một nguồn (NVIDIA Nemotron-PII, CC BY 4.0); chưa đánh giá trên văn bản thật độc lập.
- Chỉ tiếng Anh; phục vụ PERSON/EMAIL/PHONE. Output luôn cần người rà soát.
- Ít seed; validation (official train) và holdout (official test) có phân bố PERSON khác nhau.

Chi tiết: [training_evaluation_v3.md](training_evaluation_v3.md).

## Sử dụng trong engine v4

Model này là lớp tiếng Anh của engine v4 (`privacy-slate-rules-v4`), không thay đổi trọng số hay policy. Trong đoạn được nhận là tiếng Việt, span PERSON của model bị bỏ vì model đọc chữ viết hoa tiếng Việt thành tên; tên người Việt do quy tắc `rules_vi.py` đảm nhận. Kiểm tra hồi quy trên cùng holdout v3: F1 98,61% (Cân bằng), so với 98,64% của v3. Một model PERSON tiếng Việt tự train đã được thử ba lần (lần thứ ba học từ văn bản viết tay, kiểm định chéo) và không được dùng ([kết quả](../../reports/vi/model_experiment.json)).

Từ v4.1 (`privacy-slate-rules-v4.1`), trong đoạn tiếng Việt span PERSON của model được giữ khi tên không có âm tiết tiếng Việt (tên nước ngoài trong tin nhắn trộn). Trọng số và policy tiếng Anh không đổi; holdout v3: F1 98,64%. v4.2 (`privacy-slate-rules-v4.2`) bỏ các từ chỉ vai trò mà model giữ trong tên ("Driver Sang" → "Sang"), và bỏ span PERSON của model ngay sau từ chỉ địa điểm, tòa nhà ("chung cư Sky Garden") trong đoạn tiếng Việt và đoạn trộn.
