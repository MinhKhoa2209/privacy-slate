# Backend Privacy Slate

Chạy các lệnh từ **thư mục gốc `privacy-slate`**. Không chạy từ thư mục `backend`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

OpenAPI tương tác: http://127.0.0.1:8000/docs. Kiểm thử: `.\.venv\Scripts\python.exe -m pytest`.

- `app/main.py`: API, lifespan, giới hạn body, xử lý lỗi không phản chiếu input.
- `app/schemas.py`: contract request/response, text tối đa 10.000 code point.
- `app/nlp/`: detector NER/regex, giải quyết overlap, placeholder và render.
- `app/services/model_registry.py`: nạp checkpoint tự train, kiểm tra manifest/checksum, inference CPU.
- `data.py`: đọc spans an toàn, kiểm tra offset và mapping nhãn.
- `evaluation.py`: precision/recall/F1 exact span theo nhãn và micro.
- `scripts/`: download → audit → chuẩn bị split → training → evaluation.
- `tests/`: unit và API integration, không cần network/GPU/checkpoint thật.

API chưa có database, đăng nhập, upload tài liệu hoặc lưu lịch sử. Các request văn bản được xử lý trong bộ nhớ. NER chưa train đầy đủ thì hybrid và health trả 503; chế độ regex phải được chọn rõ ràng.

Chi tiết: [API contract](../api.md), [kiến trúc](../architecture.md), [quy trình huấn luyện v3](../training_v3.md).
