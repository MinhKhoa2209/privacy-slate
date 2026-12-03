# Model card — Privacy Slate NER

Ngày cập nhật: 03/12/2026. **Đã train từ đầu và đánh giá test**. Model `ner-6e39eb3b0f24`.

Kiến trúc spaCy blank English NER, ba nhãn PERSON/EMAIL/PHONE, không dùng pretrained weights. Train 6,000 / validation 1,000 / test 1,000; seed 42. Train GPU RTX 3050, backend cupy; inference CPU.

Đã chạy 12 epoch, chọn epoch 7 bằng validation exact micro F1 93.97%. Vòng training/validation/checkpoint mất 17.36 phút.

| Engine test | Precision | Recall | F1 | TP | FP | FN |
| --- | --- | --- | --- | --- | --- | --- |
| REGEX | 99.03% | 34.36% | 51.02% | 612 | 6 | 1169 |
| NER | 96.16% | 91.30% | 93.66% | 1626 | 65 | 155 |
| HYBRID | 96.46% | 91.80% | 94.07% | 1635 | 60 | 146 |

Chi tiết theo nhãn, lỗi và masking: [training_evaluation.md](training_evaluation.md). Các metric phản ánh benchmark synthetic ba nhãn; không bảo đảm loại bỏ mọi dữ liệu cá nhân. Người dùng cần rà soát output.

Engine có exact F1 cao nhất: **HYBRID**. Hybrid có chênh lệch +9 TP và -5 FP so với NER. Regex PHONE có 6 FP theo gold. Recall NER/hybrid là 91.30%/91.80%; Precision tương ứng 96.16%/96.46%. Backend vẫn giữ contract hybrid đã thiết kế; việc thêm regex không tự đảm bảo chất lượng tốt hơn. Các quy tắc được giữ nguyên trong lần đánh giá này; cần dùng validation để quyết định cải tiến tiếp theo và test mới nếu đã tối ưu theo các lỗi test hiện tại.

Checkpoint `artifacts/ner/model-best`; SHA-256 `6e39eb3b0f2448eef34c83f8cce3a9f581cc9115e6fe25b1792fca689a53970d`; split SHA-256 `b5a2f114e13f37fef0954e5a2ea78783feaef80e75bde6661f4b66b94240fbb2`. API kiểm tra manifest/checksum và chạy hybrid bằng checkpoint này.

Nguồn: [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), CC BY 4.0. Mapping, audit, subset và giới hạn nguồn: [dataset_card.md](dataset_card.md). Chưa đánh giá trên nguồn thực tế độc lập hoặc nhiều seed; dedup hiện tại không loại mọi template/persona gần trùng.
