# Artifact có nguồn gốc rõ ràng

- `dataset_manifest.json`: revision, URL, SHA-256 và dung lượng file Parquet gốc.
- `split_manifest.json`, `evaluation_manifest.json`: UID của các tập v1/v2 cũ; test holdout v3 dùng để chứng minh tách biệt.
- `metrics.json`, `error_examples.json`: kết quả holdout v3 lúc đóng băng v3 (lịch sử). Trang Đánh giá đọc `reports/current/evaluation.json` do `backend/scripts/evaluate_current.py` tạo.
- `ner/`: checkpoint đang phục vụ (`model-best`) và `training_manifest.json`.
- `history/v2/`: checkpoint v2, baseline so sánh trên holdout v3.
- `v3/`: manifest holdout/split/vectors, freeze manifest và kết quả từng thí nghiệm (`experiments/`, `runs/`; chỉ run được chọn còn giữ dự đoán validation, vì `policy_selection.json` dùng nó).
- `ner-vi/` (không có trong repo): model tiếng Việt thử nghiệm; tạo lại bằng `backend/scripts/vi/train_vi.py`. Kết quả thử nghiệm nằm ở `reports/vi/model_experiment.json`.

Không tạo metric giả hoặc tự đánh dấu model ready khi chưa có checkpoint hợp lệ. Trọng số của các run thí nghiệm không đưa lên Git.
