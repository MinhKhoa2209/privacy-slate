# Hướng dẫn sử dụng

## Khởi chạy bản demo đã build

Tại `D:\Documents\NLP\privacy-slate`:

```powershell
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

App ở `http://127.0.0.1:8000/workspace`. Chế độ này chỉ cần Python runtime, model và `frontend/dist`; không chạy Node/Vite. Ctrl+C trong terminal dừng server do helper tạo. Sau khi cài dependency và chuẩn bị các file local, có thể demo mà không cần Internet.

Chế độ phát triển vẫn dùng `run_app.py --open`, với frontend ở cổng 5173. Không chạy hai chế độ cùng lúc vì cả hai dùng backend cổng 8000.

## Rà soát một đoạn văn

1. Dán văn bản tiếng Anh hoặc chọn một ví dụ. Giới hạn 10.000 Unicode code point; app không tự cắt phần vượt giới hạn.
2. Bấm **Phát hiện thông tin**. Chờ kết quả và bản xem trước.
3. Rà các vùng highlight, nguồn phát hiện và danh sách bên dưới.
4. Bỏ chọn cả nhóm hoặc mở nhóm để chọn riêng từng lần xuất hiện. Bản xem trước được cập nhật từ lựa chọn mới.
5. Đọc bản xem trước và số vị trí đang được giữ lại. Chọn **Sao chép bản đã che** hoặc **Tải TXT**.
6. Bấm **Xóa** khi kết thúc. Nút này xóa trạng thái app, không xóa clipboard của hệ điều hành.

Chỉnh sửa input làm kết quả cũ hết hiệu lực. Nội dung vẫn giữ trong memory khi chuyển giữa Workspace và Evaluation, nhưng mất khi reload/đóng trang. App không lưu lịch sử.

## Đọc trang Evaluation

Trang hiển thị số liệu từ backend: nguồn/revision dataset, training, NER-only/regex/hybrid, kết quả theo nhãn và lỗi synthetic. F1 là chất lượng phát hiện trên benchmark, không phải phần trăm văn bản đã an toàn. Hybrid là chế độ Cân bằng mà Workspace dùng mặc định; số liệu đo trên holdout v3.

Khi thiếu report, trang báo chưa đánh giá. Khi report không khớp checkpoint/rule/split, trang đánh dấu kết quả đã lưu. Không dùng số đó để xác nhận phiên bản engine hiện tại.

## Những tình huống cần biết

| Tình huống | Cách xử lý |
|---|---|
| Cổng 8000 đang dùng | Dừng server cũ do bạn khởi chạy, hoặc dùng phiên app đang chạy; helper không tự tắt process khác |
| Model chưa sẵn sàng | Xem hướng dẫn cài đặt/checkpoint, khởi động lại backend sau khi file hợp lệ |
| Không có entity | Có thể copy nguyên văn, nhưng cần tự rà soát; không đồng nghĩa không có PII |
| Bỏ chọn entity | Những vị trí đó được giữ nguyên trong output theo lựa chọn của bạn |
| Copy bị browser chặn | Dùng nút chọn bản xem trước rồi copy thủ công, hoặc tải TXT |
| Lỗi request | Input được giữ; kiểm tra server và thử lại, không có output giả thay thế |
| Muốn nhập tiếng Việt/PDF | Ngoài phạm vi; app cảnh báo khi văn bản có vẻ không phải tiếng Anh. UI tiếng Việt không đồng nghĩa model nhận diện tiếng Việt |

Trên Windows, clipboard có thể chuyển LF sang CRLF. TXT giữ line ending của output từ backend. Browser cũng có thể chuẩn hóa newline khi paste/nhập vào textarea; offsets luôn theo text thực tế đã gửi API.


## Tính năng v3

- **Độ nhạy** (thanh trên cùng): *Ưu tiên che đủ* bật thêm các rule tìm tên/số điện thoại (bắt được nhiều hơn nhưng nhận nhầm nhiều hơn); *Cân bằng* là cấu hình được chọn trên validation; *Ưu tiên chính xác* chỉ giữ dự đoán chắc chắn hơn. Đổi độ nhạy sẽ phát hiện lại.
- **Tự đánh dấu**: ở chế độ *Vùng phát hiện*, bôi đen một đoạn bị bỏ sót rồi chọn loại (Tên người, Email, Điện thoại). Vùng mới được chọn che ngay và có nhãn nguồn *Thủ công*.
- **Xóa vùng nhận nhầm**: mở một nhóm trong *Thông tin được phát hiện* và bấm ✕ ở vị trí cần xóa.
- **Kiểu che** (góc bản xem trước): placeholder `[PERSON_1]`, che một phần (`j***@gmail.com`, 4 số cuối), hoặc giá trị giả nhất quán. Che một phần vẫn để lộ một phần thông tin; giá trị giả có thể bị tưởng là thật.
- **Nhập TXT**: nút *Nhập TXT* đọc file UTF-8 tối đa 10.000 ký tự, chỉ trong bộ nhớ của trang.
- **Trang Đánh giá** có thêm mục *Thí nghiệm v3*: các quyết định theo từng thành phần, learning curve và (sau khi chấm) kết quả holdout v3 kèm CI 95%.
