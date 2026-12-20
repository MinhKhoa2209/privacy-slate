# API contract v0.1

Base URL: `http://127.0.0.1:8000/api/v1`. Schema đầy đủ tại `/docs` hoặc `/openapi.json` khi server chạy.

| Method/path | Mục đích |
|---|---|
| `GET /health` | 200 khi checkpoint hợp lệ; 503 với reason khi chưa sẵn sàng |
| `POST /analyze` | Hybrid mặc định; `mode: "regex"` để thử riêng regex |
| `POST /render` | Thay các occurrence được chọn, trả text và counts |
| `GET /evaluation` | Audit dataset và metrics thật nếu đã đánh giá |
| `GET /examples` | Ví dụ synthetic để điền vào UI |
| `GET /evaluation/figures/{name}` | PNG theo whitelist `training_curves.png` / `test_f1_comparison.png`; không cho đọc đường dẫn tùy ý |

Ví dụ input analyze:

```json
{"text":"Contact alice@example.com or call +1 202-555-0147.","mode":"regex"}
```

Output có `document_hash`, `engine_version`, `offset_unit: "unicode_code_point"`, `mode`, `spans`, `warnings`. Mỗi span có `id/start/end/label`, `detectors`, `group_id`, `placeholder`, `confidence: null`. `start/end` là code point nửa mở; frontend phải chuyển sang UTF-16 khi dùng JS string slicing.

Render nhận `text`, `document_hash`, `spans` chỉ gồm `id/start/end/label` và `selected_ids`. Phải gửi **toàn bộ spans** từ analyze để giữ numbering ổn định; selected IDs quyết định occurrence nào được che. Không gửi metadata khác của analyze vào schema span render.

Ví dụ chạy end-to-end trong PowerShell, không cần viết ID thủ công:

```powershell
$apiBase = 'http://127.0.0.1:8000/api/v1'
$sampleText = 'Contact alice@example.com or call +1 202-555-0147.'
$payload = @{ text = $sampleText; mode = 'regex' } | ConvertTo-Json
$analysisResult = Invoke-RestMethod "$apiBase/analyze" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($payload))
$spanRefs = @($analysisResult.spans | ForEach-Object { @{ id = $_.id; start = $_.start; end = $_.end; label = $_.label } })
$renderPayload = @{ text = $sampleText; document_hash = $analysisResult.document_hash; spans = $spanRefs; selected_ids = @($analysisResult.spans.id) } | ConvertTo-Json -Depth 6
Invoke-RestMethod "$apiBase/render" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($renderPayload))
```

Output text: `Contact [EMAIL_1] or call [PHONE_1].`

Lỗi có dạng `{"error":{"code":"..."}}`; validation thêm vị trí field đã sanitize.

| HTTP | Ý nghĩa |
|---|---|
| 409 | Document hash thay đổi; analyze lại |
| 413 | Body quá 256 KiB |
| 422 | Input/schema/offset/selection không hợp lệ hoặc quá nhiều entities |
| 503 | NER checkpoint chưa sẵn sàng, không fallback âm thầm |
| 500 | Lỗi nội bộ đã sanitize |

`evaluation.status` là `not_evaluated` khi chưa có metrics; `evaluated` khi model version, rule version và checksum split manifest khớp engine hiện tại; `stale_checkpoint` khi không khớp hoặc model chưa sẵn sàng. Không dùng raw span weight làm confidence. Regex có thể nhầm mã số có định dạng điện thoại và bỏ sót email/phone ngoài pattern; output vẫn cần được xem lại.

Evaluation còn trả `training` (manifest/history khớp model hiện tại), `dataset_manifest`, `dataset_audit`, `error_examples` từ dataset synthetic. `null` nếu artifact chưa có hoặc không khớp phiên bản thích hợp. Frontend không tự tạo metric thay thế khi các field thiếu. Response ảnh cũng có `Cache-Control: no-store`.

## Bổ sung v3

**`POST /api/v1/analyze`** nhận thêm `sensitivity`:

| Giá trị | Hành vi |
|---|---|
| `balanced` (mặc định) | Policy được chọn trên validation v3 (`configs/rules.json` → `postprocess`) |
| `recall` | Thêm mọi rule thiên về recall: PHONE v3 (có cue fax/quốc tế), nhãn trường `Name:`, lan truyền tên trong tài liệu |
| `precision` | Chỉ giữ NER đã lọc + regex EMAIL + danh sách chặn; bỏ các span chỉ do rule thêm |

Response có thêm `sensitivity`. `confidence` là số trong `[0, 1]` khi engine cung cấp được, ngược lại là `null`. Không dùng điểm beam của model train greedy làm confidence, vì đã kiểm chứng là sai lệch.

**`POST /api/v1/annotate`**: cấp ID, group và placeholder cho một danh sách span đã rà soát, ví dụ sau khi người dùng tự đánh dấu hoặc xóa span. Body: `{text, document_hash, spans: [{start, end, label, detectors?}]}`. `detectors` mặc định là `["manual"]`. Span chồng nhau hoặc chỉ gồm khoảng trắng sẽ bị từ chối (422), không tự giải quyết. Server không lưu text.

**`POST /api/v1/render`** nhận thêm `style`:

| `style` | Ví dụ | Cảnh báo |
|---|---|---|
| `placeholder` (mặc định) | `[EMAIL_1]` | — |
| `partial` | `j***@gmail.com`, `***-***-4567`, `A. L.` | `PARTIAL_MASK_KEEPS_FRAGMENTS` |
| `surrogate` | `user1@example.com`, `555-0101`, `Alex Morgan` | `SURROGATES_ARE_FAKE_VALUES` |

Giá trị giả nhất quán theo placeholder trong một tài liệu. Email dùng domain `example.com`, điện thoại dùng dải `555-01xx`.

**`GET /api/v1/evaluation/v3`**: trả `status` (`not_available` | `validation_only` | `final`), bảng thí nghiệm E0–E8 (trung bình và độ lệch chuẩn theo seed, trên validation), các quyết định giữ/bỏ từng thành phần, learning curve, policy đã chọn và kết quả holdout v3 (kèm CI 95%) sau khi đã khóa và chấm.

`GET /api/v1/health` có thêm `pipeline`, `postprocess` và `sensitivity_modes`.
