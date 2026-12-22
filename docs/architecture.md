# Kiến trúc

**Huấn luyện (offline):** tiếng Anh như v3: Parquet Nemotron-PII đã pin → kiểm tra SHA-256 → map 3 nhãn → chia theo UID, loại gần trùng bằng MinHash LSH → FastText và spaCy NER tự train trên GPU → chọn trên validation → chấm holdout một lần. Tiếng Việt: quy tắc phát triển trên tập dev viết tay; model tiếng Việt thử nghiệm (`backend/scripts/vi/`) không được dùng.

**Phục vụ (CPU, cục bộ):**

1. `/extract` (nếu là tệp): nhận dạng định dạng bằng magic bytes, đọc trong RAM bằng python-docx hoặc pypdf, trả văn bản và segment (trang, đoạn, bảng). Không ghi tệp tạm, không log tên tệp hay nội dung.
2. `/analyze`: chuẩn hóa NFC trên bản sao kèm bảng ánh xạ offset → chia đoạn và nhận diện ngôn ngữ → lớp tiếng Anh (spaCy NER theo khối ≤ 10.000 ký tự, policy v3) → lớp tiếng Việt (`rules_vi.py`) → sửa ranh giới → ánh xạ offset về văn bản gốc → giải quyết chồng lấn (EMAIL > định danh có nhãn > PHONE > PERSON; cùng loại ưu tiên span dài).
3. Trong đoạn tiếng Việt, span PERSON của model tiếng Anh bị bỏ (model đọc chữ viết hoa tiếng Việt thành tên); trong đoạn trộn chỉ giữ tên không có chữ cái tiếng Việt.
4. `/annotate`, `/render`: cấp ID theo hash văn bản + offset + nhãn, placeholder theo giá trị chuẩn hóa; render chỉ thay vùng được chọn trên văn bản gốc.

`ModelRegistry` nạp model tiếng Anh (bắt buộc) và model tiếng Việt (tùy chọn, `artifacts/ner-vi/`) một lần, kiểm tra nhãn, `from_scratch`, `external_weights: false` và checksum. Thiếu model tiếng Anh thì `/analyze` trả 503, không tự chuyển sang regex.

Offset là Unicode code point, `[start, end)`. Văn bản gốc không bị strip, lowercase hay chuẩn hóa. Giới hạn: 200.000 ký tự, 5.000 vùng, body 4 MiB, tệp 10 MB / 50 trang. Response có `Cache-Control: no-store`; lỗi không lặp lại nội dung; Uvicorn chạy `--no-access-log` và chỉ bind loopback.

**Báo cáo:** `backend/scripts/evaluate_current.py` chấm engine đang chạy trên holdout tiếng Anh, tập tiếng Việt và tập trộn, ghi `reports/current/evaluation.json` kèm hash mã nguồn engine, phiên bản model, phiên bản quy tắc và hash manifest. `/evaluation` chỉ trả số liệu khi mọi giá trị này khớp. CI (`check_quality_gate.py`) kiểm tra điều đó và chặn khi F1 holdout tiếng Anh giảm quá 0,5 điểm so với v3.
