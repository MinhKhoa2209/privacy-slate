# Demo backend với model tự train

Web app đã có giao diện: chạy `python backend/scripts/run_app.py --production --open` bằng Python `.venv`, mở Workspace. Chọn ví dụ, bấm Phát hiện, mở một nhóm có 2 occurrence và bỏ chọn một vị trí. Giải thích cảnh báo giữ lại, copy/TXT, rồi chuyển Evaluation để xem so sánh thật. Bản làm việc vẫn giữ trong memory khi chuyển trang; Reset xóa trạng thái của app. Kịch bản nói 7–8 phút: `presentation_script.md`; các bước API bên dưới dùng khi muốn giải thích kỹ thuật.

1. Chạy backend theo README, mở `/docs`, gọi `/api/v1/health`: HTTP 200, `ready: true`, model `ner-6e39eb3b0f24`.
2. Gọi `/examples`, chọn câu có email/phone.
3. Gọi `/analyze` mặc định hybrid để dùng NER tự train + regex. So sánh với `mode: regex`, vốn không phát hiện PERSON.
4. Chỉ ra offsets và placeholders trong response; confidence để null.
5. Gửi các span refs và selected IDs đến `/render`: chỉ các occurrence được chọn được thay; các ký tự khác được giữ.
6. Thử bỏ chọn một occurrence hoặc sửa text mà giữ hash cũ: xem cảnh báo retained hoặc lỗi 409.
7. Mở `/evaluation`: status `evaluated`, metrics thật trên 1.000 mẫu test. NER F1 93,66%; hybrid 94,07%; regex 51,02%. Giải thích v2 được chọn trên validation; so v1/v2 trên cùng holdout mới: F1 87,26% → 94,07%, Precision tăng và Recall giảm nhẹ.

8. Mở `reports/training_evaluation.md`: 12 epoch GPU, chọn epoch 7 bằng validation F1 93,97%. Cho xem biểu đồ loss và validation để giải thích chọn model-best thay vì model-last.

9. Dùng ví dụ lỗi synthetic trong report: IPv4 bị regex nhận PHONE, tên hiếm bị bỏ sót, `Dr. Smith` lệch boundary. Phân biệt lỗi model, policy và giới hạn annotation; không sửa gold/test để tăng metric.

API đã được kiểm tra qua HTTP thật với checkpoint này: hybrid phát hiện PERSON/EMAIL/PHONE trong ví dụ synthetic, render giữ emoji/CRLF và trả no-store. Kết quả kiểm chứng nằm trong `reports/backend_verification.json`. Nếu checkpoint bị thiếu hoặc không hợp lệ, health/hybrid trả 503; đây là trạng thái lỗi cần hiển thị rõ trên frontend sau này.
