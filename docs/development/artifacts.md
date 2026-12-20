# Artifact có nguồn gốc rõ ràng

- `dataset_manifest.json`: revision, URL, SHA-256 và dung lượng file Parquet gốc.
- `preprocessing_audit.json`: thống kê kiểm tra dataset gốc (lỗi annotation, duplicate, entity sau mapping); trang Đánh giá hiển thị.
- `split_manifest.json`, `evaluation_manifest.json`: UID của các tập v1/v2 cũ; test holdout v3 dùng để chứng minh tách biệt.
- `metrics.json`, `error_examples.json`: kết quả holdout v3 của checkpoint đang dùng, hiển thị trên trang Đánh giá.
- `ner/`: checkpoint đang phục vụ (`model-best`) và `training_manifest.json`.
- `history/v2/`: checkpoint v2, baseline so sánh trên holdout v3.
- `v3/`: manifest holdout/split/vectors, freeze manifest và kết quả từng thí nghiệm (`experiments/`, `runs/`).

Không tạo metric giả hoặc tự đánh dấu model ready khi chưa có checkpoint hợp lệ. Trọng số của các run thí nghiệm không đưa lên Git.
