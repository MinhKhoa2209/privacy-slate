# Báo cáo huấn luyện và đánh giá v3

> Báo cáo lịch sử của v3 (ba loại thông tin). Script sinh báo cáo nằm ở tag `v4.2.1-bilingual`. Báo cáo hiện hành: [v5](training_evaluation_v5.md).

## 1. Giao thức

- Validation v3: 3,000 document (mỗi UID một document), lấy từ official train. Train: 93,248 document (cả hai biến thể us/intl của mỗi UID).
- Holdout v3: 3,000 document từ official test, khóa lúc 2026-12-18T09:59:49 UTC, trước mọi thí nghiệm; 5,433 entity gold (PERSON 2,939, EMAIL 1,581, PHONE 913).
- Quy tắc chọn (`configs/v3/selection_rule.json`): giữ thành phần nếu F1 trung bình qua seed [42, 43] tăng ≥ 0.1 điểm và Recall giảm ≤ 0.1 điểm.
- Điều chỉnh ngày 2026-12-19: 2-day deadline and limited GPU hours; decided before any E1+ result existed (only E0 seed 42 was finished). seeds 3 -> 2; plan "minimal": E0, E1 (6k, full), E2 (LOC/ORG only), E3, E4 (3 pretraining epochs), E6, E7; E5 and E8 dropped; full-data runs capped at 10000 steps (eval every 1000, patience 3000).
- Lưu ý phân bố: official test có mật độ PERSON cao hơn official train, nên điểm validation và holdout không so trực tiếp với nhau.

## 2. Thí nghiệm trên validation (NER-only, trung bình theo seed)

| Thí nghiệm | Seed | Precision | Recall | F1 | ±std |
|---|---:|---:|---:|---:|---:|
| E0/v2_recipe_6k | 2 | 96.58% | 92.99% | 94.73% | 0.61 |
| E1/base_6000 | 1 | 96.85% | 92.15% | 94.44% | 0.00 |
| E1/base_full | 2 | 98.19% | 98.08% | 98.13% | 0.04 |
| E2/aux_min | 2 | 98.17% | 97.89% | 98.03% | 0.10 |
| E3/vectors | 2 | 98.25% | 98.44% | 98.35% | 0.09 |
| E4/pretrain | 2 | 97.81% | 98.53% | 98.17% | 0.32 |
| E6/warmup_linear | 2 | 98.59% | 98.53% | 98.56% | 0.02 |
| E7/augment | 2 | 98.36% | 98.76% | 98.56% | 0.05 |

### Quyết định theo từng thành phần

| Thành phần | ΔF1 | ΔRecall | Kết luận |
|---|---:|---:|---|
| aux_labels | -0.10 | -0.19 | Bỏ |
| static_vectors | +0.22 | +0.37 | Giữ |
| pretrain | -0.17 | +0.09 | Bỏ |
| schedule | +0.22 | +0.09 | Giữ |
| augmentation | -0.00 | +0.22 | Bỏ |

Model được đưa vào app: `ner-745f3e7a2fae` (run `artifacts/v3/runs/E6/warmup_linear/seed43`, khởi tạo `from_scratch`, không dùng trọng số ngoài). Validation: P 98.57%, R 98.59%, F1 98.58%.

## 3. Hậu xử lý (chọn trên validation)

Các bước được chọn: không. NER-only F1 98.58% → sau hậu xử lý F1 98.58% (ΔF1 +0.00 điểm, CI 95% 0.00–0.00%).

## 4. Holdout v3 (3,000 document, chấm một lần sau khi đóng băng)

| Engine | Precision | Recall | F1 | CI 95% F1 | F2 |
|---|---:|---:|---:|---:|---:|
| regex_v2 | 99.70% | 37.27% | 54.26% | 52.65–55.62% | 42.61% |
| ner_v3 | 98.75% | 98.53% | 98.64% | 98.31–98.94% | 98.57% |
| hybrid_v3 | 98.75% | 98.53% | 98.64% | 98.31–98.94% | 98.57% |
| hybrid_v3_recall | 96.61% | 99.04% | 97.81% | 97.34–98.21% | 98.55% |
| hybrid_v3_precision | 98.85% | 98.45% | 98.65% | 98.33–98.96% | 98.53% |
| ner_v2_shipped | 94.54% | 87.08% | 90.66% | 89.89–91.45% | 88.48% |
| hybrid_v2_shipped | 95.09% | 88.72% | 91.79% | 91.01–92.57% | 89.92% |
| ner_e0 | 97.56% | 89.09% | 93.13% | 92.35–93.82% | 90.66% |
| hybrid_e0 | 97.56% | 89.09% | 93.13% | 92.35–93.82% | 90.66% |

### So sánh cặp (paired bootstrap, cùng document)

| So sánh | ΔF1 | CI 95% | Có ý nghĩa |
|---|---:|---:|---|
| hybrid_v3_vs_hybrid_v2_shipped | +6.84 | 6.14–7.55% | Có |
| hybrid_v3_vs_hybrid_e0 | +5.51 | 4.81–6.24% | Có |
| hybrid_v3_vs_ner_v3 | +0.00 | 0.00–0.00% | Không |

### Theo nhãn (hybrid v3)

| Nhãn | Precision | Recall | F1 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| PERSON | 97.99% | 97.72% | 97.85% | 2872 | 59 | 67 |
| EMAIL | 99.81% | 99.37% | 99.59% | 1571 | 3 | 10 |
| PHONE | 99.34% | 99.67% | 99.51% | 910 | 6 | 3 |

### Theo lát cắt (hybrid v3, micro F1)

| Lát cắt | F1 | Gold |
|---|---:|---:|
| document_format=structured | 98.28% | 2889 |
| document_format=unstructured | 99.04% | 2544 |
| has_primary_entities=False | 0.00% | 0 |
| has_primary_entities=True | 98.86% | 5433 |
| length=1k-3k | 98.10% | 1922 |
| length=<1k | 99.01% | 3390 |
| length=>=3k | 96.61% | 121 |
| locale=intl | 98.84% | 2831 |
| locale=us | 98.42% | 2602 |

## 5. Độ trễ CPU

Máy: x86_64; 30 mẫu/ô.

| Ký tự | Độ nhạy | p50 | p95 | Ngân sách p95 |
|---:|---|---:|---:|---:|
| 1000 | balanced | 10.3 ms | 13.1 ms | 150 ms |
| 1000 | recall | 10.1 ms | 11.1 ms | 150 ms |
| 1000 | precision | 10.0 ms | 11.3 ms | 150 ms |
| 3000 | balanced | 24.3 ms | 28.1 ms | 300 ms |
| 3000 | recall | 25.6 ms | 29.6 ms | 300 ms |
| 3000 | precision | 23.0 ms | 27.2 ms | 300 ms |

## 6. Giới hạn

- Dữ liệu synthetic từ một nguồn; chưa chứng minh khả năng tổng quát sang văn bản thật.
- Chỉ tiếng Anh; ba nhãn PERSON/EMAIL/PHONE được phục vụ.
- Số seed ít (theo điều chỉnh kế hoạch), nên độ lệch chuẩn giữa seed chỉ mang tính tham khảo.
- Confidence theo beam của model train greedy không đáng tin nên không được dùng.
