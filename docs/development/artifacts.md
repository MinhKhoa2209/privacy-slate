# Artifact có nguồn gốc rõ ràng

- `dataset_manifest.json`: revision, URL, SHA-256 và dung lượng file gốc đã tải.
- `preprocessing_audit.json`: đếm toàn bộ nguồn, lỗi annotation, duplicate, entity sau mapping.
- `split_manifest.json`: seed, UID từng tập, checksum JSONL/DocBin và manifest nguồn.
- `gpu_environment.json`: kiểm tra môi trường GPU trước đây, không phải kết quả chất lượng.
- `engine_manifest.json`: trạng thái triển khai và đường dẫn checkpoint dự kiến.
- `ner-smoke/`: checkpoint thử pipeline GPU trên 16 mẫu thật; bị API từ chối dùng làm model dự án.
- `ner/`: chỉ xuất hiện sau training chính thức; gồm model-best/model-last, history, training_manifest.
- `metrics.json`: chỉ được tạo sau đánh giá checkpoint chính thức trên test, so sánh regex/NER/hybrid.

Không tạo metric giả hoặc tự đánh dấu model ready khi chưa có checkpoint hợp lệ. Các artifact chứa trọng số lớn được bỏ khỏi Git.
