# Cấu hình

- `entity_mapping.json`: nhãn nguồn → PERSON/EMAIL/PHONE dùng khi audit dataset.
- `rules.json`: pipeline đang phục vụ (base, bước hậu xử lý, mô tả các mức độ nhạy); do `promote_model.py` ghi.
- `v3/label_policy.json`: quy ước nhãn v3 (fax → PHONE, danh xưng không thuộc PERSON).
- `v3/aux_mapping.json`: nhãn phụ dùng trong thí nghiệm E2.
- `v3/selection_rule.json`: quy tắc chọn thành phần trên validation, khai báo trước thí nghiệm.
- `v3/person_denylist.json`: từ viết hoa không phải tên, rút từ tập train.

Config spaCy của checkpoint nằm tại `artifacts/ner/model-best/config.cfg`.
