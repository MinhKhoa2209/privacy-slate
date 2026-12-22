# Hướng dẫn sử dụng

## Khởi chạy

Tại thư mục dự án:

```powershell
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

Ứng dụng mở ở `http://127.0.0.1:8000/workspace`. Chế độ này chỉ cần Python, model và `frontend/dist`; không cần Node hay Internet. Nhấn Ctrl+C trong cửa sổ server để dừng. Trên máy demo có sẵn `run_local\start_app.bat`: build lại giao diện rồi khởi động server.

Khi phát triển giao diện, chạy `run_app.py --open` (Vite ở cổng 5173). Không chạy hai chế độ cùng lúc vì cả hai dùng backend ở cổng 8000.

## Rà soát văn bản

1. Dán văn bản vào khung lớn, hoặc chọn một ví dụ ở cột bên phải. Giới hạn 200.000 ký tự.
2. Chọn độ nhạy: *Ít nhầm nhất*, *Cân bằng* (mặc định) hoặc *Che đủ nhất*. Rê chuột lên từng nút để xem khác biệt.
3. Bấm **Phát hiện** (hoặc Ctrl+Enter).
4. Rà các vùng tô màu. Mỗi vùng có tên loại ngay bên cạnh, nên không cần nhớ màu. Danh sách bên phải gom theo loại rồi theo giá trị.
   - Bấm một vùng trong văn bản để làm sáng dòng tương ứng trong danh sách, và ngược lại.
   - Với văn bản đang được chọn: **J/K** (hoặc ↑/↓) chuyển vùng, **Space** bật/tắt che, **Delete** xóa vùng nhận nhầm, **M** đánh dấu đoạn đang bôi đen.
   - Bỏ chọn cả nhóm, hoặc mở nhóm để chọn riêng từng lần xuất hiện. Vùng bị bỏ chọn hiện gạch ngang.
5. Mở tab **Đã che** để đọc bản kết quả. Chọn cách che: nhãn thay thế, che một phần hoặc giá trị giả.
6. Bấm **Sao chép bản đã che** hoặc **Tải .txt**.
7. Bấm **Xóa phiên** khi xong. Nút này xóa văn bản, tệp và kết quả khỏi trang; nó không xóa clipboard của hệ điều hành.

Sửa văn bản làm kết quả cũ hết hiệu lực ngay. Đổi độ nhạy sẽ phân tích lại nhưng giữ các vùng bạn tự đánh dấu, các vùng bạn đã xóa và các vùng bạn đã bỏ chọn. Nội dung vẫn còn khi chuyển sang trang Đánh giá, nhưng mất khi tải lại hoặc đóng trang. Ứng dụng không lưu lịch sử.

## Kiểm tra tài liệu

1. Bấm **Tải tệp** hoặc kéo tệp vào khung văn bản. Hỗ trợ TXT (UTF-8/UTF-16), DOCX và PDF có lớp chữ; tối đa 10 MB, 50 trang, 200.000 ký tự sau trích xuất.
2. Ứng dụng đọc tệp trong bộ nhớ và hiện bản trích xuất kèm số trang, số ký tự và cảnh báo:
   - trang không có chữ (thường là ảnh scan; nội dung trang đó không được kiểm tra),
   - dấu tiếng Việt bị tách khỏi chữ (font trong PDF thiếu ký tự; nên dùng bản DOCX),
   - text box trong DOCX không được trích xuất.
3. Đọc nhanh bản trích xuất rồi bấm **Phân tích**. Có thể **Hủy** trong lúc đọc tệp hoặc phân tích.
4. Rà soát như với văn bản dán. Danh sách ghi vị trí theo trang (PDF) hoặc đoạn, bảng (DOCX).
5. Kết quả tải về có tên `<tên tệp>-da-che.txt`. **Đây là văn bản trích xuất đã che. Tệp gốc không bị sửa và vẫn chứa thông tin gốc.**

Tệp có mật khẩu, tệp hỏng, `.doc` đời cũ, PDF scan và các định dạng khác sẽ bị từ chối kèm lý do. Chưa hỗ trợ OCR.

## Đọc trang Đánh giá

- Dòng đầu cho biết model và phiên bản quy tắc đang chạy. Số liệu chỉ hiện khi báo cáo `reports/current/evaluation.json` khớp với engine, model và các tập đánh giá; nếu không, trang nói rõ phần nào không khớp và không hiện số thay thế.
- Chọn tập (tiếng Anh, tiếng Việt, trộn) và độ nhạy để xem Precision, Recall, F1 theo từng loại và số thực thể chưa được che hết.
- Bảng *So sánh v2 và v3* là lịch sử, giữ lại để so hai phiên bản trên cùng holdout tiếng Anh.
- F1 là chất lượng phát hiện trên tập đánh giá, không phải mức độ an toàn của văn bản của bạn.

## Giới hạn

- Chưa nhận diện địa chỉ, ngày sinh, mật khẩu, mã OTP, biển số.
- Tên người viết thường, tên tiếng Anh trong đoạn tiếng Việt và tên không dấu dễ bị bỏ sót.
- Dãy số dài đúng đầu số di động (ví dụ mật khẩu wifi 0988…) có thể bị nhận nhầm là số điện thoại.
- Vẫn cần tự đọc lại bản đã che trước khi chia sẻ.
