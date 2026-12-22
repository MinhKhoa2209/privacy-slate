# Dữ liệu Privacy Slate

| Đường dẫn | Nội dung | Tạo bằng |
|---|---|---|
| `raw/nemotron-pii/` | Parquet gốc + README từ revision cố định | `fetch_dataset.py` |
| `benchmark/v3/` | Train/validation/holdout v3 JSONL và shard spaCy | `v3/reserve_holdout.py`, `v3/prepare_data.py` |
| `eval/` | Tập tiếng Việt, trộn và dev viết tay (nguồn `.src.txt`, JSONL và manifest khóa) | `vi/build_eval_sets.py` |
| `vi/` | Dữ liệu tổng hợp để thử model tiếng Việt (không đưa lên Git) | `vi/generate_training.py` |
| `demo/examples.json` | Ví dụ synthetic tự viết, không phải gold evaluation | Có trong repo |

Raw/processed/benchmark được bỏ khỏi Git. Nguồn, giấy phép, cách xử lý và số lượng thực tế: [dataset card](../reports/dataset_card.md). Checksums và split IDs nằm trong `artifacts/`.

Không đặt văn bản người dùng nhập web vào thư mục này.
