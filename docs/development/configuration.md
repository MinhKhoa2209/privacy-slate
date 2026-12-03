# Cấu hình

- `entity_mapping.json`: nhãn nguồn → PERSON/EMAIL/PHONE; policy ghép phần tên.
- `ner_training.json`: giá trị mặc định được training script đọc thực sự; CLI cho phép đổi device/seed/epochs/patience/batch.
- `rules.json`: mô tả policy regex; implementation được version hóa trong `detectors.py`.
- `evaluation_profile.json`: định nghĩa metric/offset của benchmark.

Khi thay mapping, chạy lại audit, prepare và training. Khi thay split, không dùng kết quả evaluation cũ. Config spaCy nội bộ của mỗi model được spaCy ghi tại `model-best/config.cfg` và `model-last/config.cfg`.
