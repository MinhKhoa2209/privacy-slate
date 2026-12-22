# API (engine v4.2)

Base URL: `http://127.0.0.1:8000/api/v1`. Schema đầy đủ tại `/docs` hoặc [`openapi.json`](openapi.json). Mọi response có `Cache-Control: no-store`; server không lưu và không log nội dung.

| Method/path | Mục đích |
|---|---|
| `GET /health` | 200 khi model tiếng Anh hợp lệ, 503 kèm `reason` khi chưa sẵn sàng. Trả phiên bản model, quy tắc, loại hỗ trợ và giới hạn. |
| `POST /extract` | Thân request là **byte thô** của tệp (TXT, DOCX, PDF; PDF scan qua OCR nếu có Tesseract). Trả văn bản trích xuất và các segment. |
| `POST /analyze` | Phát hiện vùng trên văn bản (`text`, `sensitivity`). |
| `POST /annotate` | Cấp ID, nhóm và placeholder cho danh sách vùng đã rà soát (thêm, xóa thủ công). |
| `POST /render` | Thay các vùng được chọn, theo `style`. |
| `POST /export` | Trả bản sao đã che của tệp gốc: DOCX giữ định dạng hoặc PDF dạng ảnh. |
| `GET /evaluation` | Báo cáo hiện hành nếu khớp engine đang chạy, cộng lịch sử v2/v3. |
| `GET /examples` | Ví dụ tự viết để điền vào giao diện. |

**Loại thông tin (`label`):** `PERSON`, `EMAIL`, `PHONE`, `ADDRESS`, `NATIONAL_ID`, `TAX_ID`, `PASSPORT`, `BANK_ACCOUNT`.

**Giới hạn:** văn bản 200.000 Unicode code point; 5.000 vùng; body JSON 4 MiB; tệp 10 MB, 50 trang; OCR tối đa 20 trang.

## `/extract`

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/extract -Method Post -ContentType application/octet-stream -InFile hop-dong.docx
```

Kết quả: `{kind, text, characters, pages, segments: [{start, end, kind, label}], warnings}`. `kind` của segment là `page`, `paragraph`, `table`, `header` hoặc `footer`; `label` là chữ hiển thị ("Trang 3", "Bảng 1"). Cảnh báo: `EMPTY_PAGES:3,7`, `DIACRITICS_DETACHED`, `GARBLED_TEXT`, `TEXT_BOXES_SKIPPED`, `OCR_USED`, `OCR_NO_VIETNAMESE`.

Lỗi (422 hoặc 413): `EMPTY_FILE`, `FILE_TOO_LARGE`, `TOO_MANY_PAGES`, `TOO_MANY_CHARACTERS`, `PASSWORD_PROTECTED`, `NO_TEXT_LAYER`, `CORRUPTED`, `LEGACY_DOC`, `UNSUPPORTED_TYPE`, `UNSUPPORTED_ENCODING`. Định dạng nhận diện bằng magic bytes, không theo đuôi tệp. Kết quả là văn bản trích xuất; tệp gốc không bị sửa.

## `/analyze`

Body: `{"text": "...", "sensitivity": "balanced" | "recall" | "precision"}` (`mode: "regex"` chỉ để chẩn đoán, không có PERSON).

Response: `document_hash`, `engine_version`, `language` (`vi`, `en`, `mixed`), `segments` (đoạn và ngôn ngữ), `offset_unit: "unicode_code_point"`, `spans`, `warnings`. Mỗi span có `id`, `start`, `end`, `label`, `detectors`, `group_id`, `placeholder`, `confidence` (`null`: engine không cung cấp xác suất đã hiệu chỉnh).

`detectors` cho biết nguồn: `ner:self-trained` (model tiếng Anh), `rule:name-vi`, `rule:name-field-vi`, `rule:name-title-vi`, `rule:name-given-vi`, `rule:name-list`, `rule:name-repeat`, `rule:name-cue-vi`, `rule:name-vocative-vi`, `rule:phone-vn`, `rule:phone-vn-cue`, `rule:phone-hotline`, `rule:national-id-cue`…, `rule:address`, `regex:*`, `postprocess:*`, `manual`.

| `sensitivity` | Hành vi |
|---|---|
| `balanced` (mặc định) | NER tiếng Anh theo policy chọn trên validation v3 + quy tắc tiếng Việt |
| `recall` | Thêm luật tiếng Anh (cue số điện thoại, nhãn `Name:`, lan truyền tên) và lặp lại tên riêng tiếng Việt đã thấy |
| `precision` | NER đã lọc + denylist; bỏ số điện thoại chỉ dựa vào từ gợi ý và tên tiếng Việt không dấu |

## `/render`

Body: `text`, `document_hash`, **toàn bộ** `spans` (chỉ `id/start/end/label`) và `selected_ids`; `style` là `placeholder` (mặc định), `partial` hoặc `surrogate`. Giá trị giả nhất quán theo placeholder: email `userN@example.com`, điện thoại `555-01xx` hoặc đầu số không cấp phát `0100 000 xxx`, tên Việt "Nguyễn Văn A"…, định danh toàn chữ số 0.

## `/export`

Thân request gồm ba phần liền nhau: 4 byte độ dài (big-endian) của phần JSON, phần JSON giống body của `/render` (`text`, `document_hash`, `spans`, `selected_ids`, `style`), rồi byte thô của tệp gốc. Server trích xuất lại tệp và chỉ xuất khi văn bản trích xuất trùng `text` (nếu không: 409 `FILE_DOES_NOT_MATCH_TEXT`).

- DOCX: thay mọi lần xuất hiện của từng giá trị đã chọn trong `w:t` của document, header, footer, foot/endnote và text box (kể cả khi giá trị bị chia qua nhiều run); xóa metadata trong `docProps`. Từ chối `TRACKED_CHANGES`, `HAS_COMMENTS`.
- PDF: tìm vị trí giá trị qua lớp chữ PDFium, vẽ trang thành ảnh 150 DPI, tô đen, ghép thành PDF chỉ có ảnh.
- Sau khi tạo, nếu còn sót giá trị (DOCX) hoặc có giá trị không tìm thấy (PDF): 422 `EXPORT_INCOMPLETE`, không trả tệp.
- Lỗi khác: `EXPORT_NEEDS_DOCX_OR_PDF`, `EXPORT_NEEDS_TEXT_LAYER` (bản đọc bằng OCR), `NOTHING_SELECTED`, `INVALID_EXPORT_BODY`.

Response là byte của tệp (`application/vnd.openxmlformats-officedocument.wordprocessingml.document` hoặc `application/pdf`), header `X-Replaced-Occurrences` là số chỗ đã thay hoặc số ô đã tô.

## `/evaluation`

`status` là `current` (báo cáo khớp phiên bản quy tắc, mã nguồn engine, model và manifest các tập), `stale` (không khớp; `checks` cho biết phần nào; `report` là `null`) hoặc `missing`. Kèm `history` (v2 và v3 trên holdout tiếng Anh), `training`, `experiments`, `dataset_manifest`.

## Lỗi

Dạng `{"error": {"code": "..."}}`; lỗi validation có vị trí field đã làm sạch, không lặp lại nội dung.

| HTTP | Ý nghĩa |
|---|---|
| 409 | `DOCUMENT_CHANGED`: văn bản khác với `document_hash` |
| 413 | Body hoặc tệp vượt giới hạn |
| 422 | Input, offset, lựa chọn không hợp lệ; tệp không đọc được |
| 503 | Model chưa sẵn sàng; không tự chuyển sang regex |
| 500 | Lỗi nội bộ đã làm sạch |
