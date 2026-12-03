# Kiến trúc backend

Offline: Hugging Face Parquet đã pin revision → kiểm tra SHA-256 → parse/validate mọi annotation → map 3 nhãn → dedup UID và văn bản → chọn mẫu có strict token alignment → DocBin train/validation/test → spaCy NER từ đầu trên GPU → chọn model-best bằng validation F1 → đánh giá test trên CPU.

Online: original text → regex + checkpoint NER trên CPU → loại overlap → metadata spans/placeholder → người dùng chọn occurrence → render trên original text. API không dùng tập train/test để trả lời request.

`ModelRegistry` load một lần trong lifespan, kiểm tra đủ nhãn, mục đích `project_training`, khởi tạo `from_scratch` và checksum checkpoint. Không có checkpoint hợp lệ thì hybrid trả 503. Chế độ regex là diagnostic có cảnh báo, không phát hiện PERSON. Inference NER dùng lock trong một process.

Spans dùng Unicode code point, `[start,end)`. Văn bản không strip/lowercase/lemmatize; mọi thay thế chỉ dùng offset gốc. Resolver ưu tiên EMAIL > PHONE > PERSON; cùng loại ưu tiên span dài hơn, gom detector nếu cùng boundary/label.

Placeholder cố định theo thứ tự xuất hiện của **toàn bộ** spans đã resolve, trước khi người dùng chọn. Tên chuẩn hóa case/whitespace; email chỉ lower domain; phone dùng digits. Cùng chuỗi có cùng placeholder trong một tài liệu, không xác nhận đó là cùng người. Các placeholder sẵn có được dành số trước.

Render là thao tác thay các spans được client gửi và chọn, không phải bằng chứng chúng đã được model xác nhận. Backend kiểm tra hash văn bản, IDs xác định từ hash/offset/label, boundary, nhãn, overlap và tập selected IDs. Không lưu session hoặc original text trên đĩa; không gọi dịch vụ AI ngoài.

Request giới hạn 256 KiB, text 10.000 code point, tối đa 500 spans. Response đặt `Cache-Control: no-store`. Lỗi validation không echo input hoặc field name không nhận diện. Dùng Uvicorn `--no-access-log`; không triển khai payload analytics. Mặc định chỉ bind loopback. Đây là nền tảng demo local, chưa có cơ chế vận hành cho public multi-user hosting.
