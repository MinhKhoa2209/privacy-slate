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
6. Bấm **Sao chép bản đã che** hoặc **Tải .txt**. Với tệp DOCX hoặc PDF còn có nút tải lại đúng định dạng gốc (xem bên dưới).
7. Bấm **Xóa phiên** khi xong. Nút này xóa văn bản, tệp và kết quả khỏi trang; nó không xóa clipboard của hệ điều hành.

Trên điện thoại, danh sách vùng nằm trong một bảng ở đáy màn hình: bấm **Mở danh sách vùng** để xem, **Thu gọn danh sách** để quay lại văn bản. Nút sao chép và tải luôn hiện.

Sửa văn bản làm kết quả cũ hết hiệu lực ngay. Đổi độ nhạy sẽ phân tích lại nhưng giữ các vùng bạn tự đánh dấu, các vùng bạn đã xóa và các vùng bạn đã bỏ chọn. Nội dung vẫn còn khi chuyển sang trang Đánh giá, nhưng mất khi tải lại hoặc đóng trang. Ứng dụng không lưu lịch sử.

## Kiểm tra tài liệu

1. Bấm **Tải tệp** hoặc kéo tệp vào khung văn bản. Hỗ trợ TXT (UTF-8/UTF-16), DOCX và PDF (PDF scan cần OCR, xem bên dưới); tối đa 10 MB, 50 trang, 200.000 ký tự sau trích xuất.
2. Ứng dụng đọc tệp trong bộ nhớ và hiện bản trích xuất kèm số trang, số ký tự và cảnh báo:
   - trang không có chữ (thường là ảnh scan; nội dung trang đó không được kiểm tra),
   - dấu tiếng Việt bị tách khỏi chữ (font trong PDF thiếu ký tự; nên dùng bản DOCX),
   - text box trong DOCX không được trích xuất,
   - chữ được đọc bằng OCR (có thể đọc sai; hãy so với tệp gốc).
3. Đọc nhanh bản trích xuất rồi bấm **Phân tích**. Có thể **Hủy** trong lúc đọc tệp hoặc phân tích.
4. Rà soát như với văn bản dán. Danh sách ghi vị trí theo trang (PDF) hoặc đoạn, bảng (DOCX).
5. Chọn cách tải kết quả:
   - **Tải .txt**: văn bản trích xuất đã che, tên `<tên tệp>-da-che.txt`.
   - **Tải .docx đã che (giữ định dạng)**: bản sao của tệp Word, các giá trị đã chọn được thay ngay trong tệp (kể cả bảng, header, footer, chú thích, text box), định dạng giữ nguyên, thông tin tác giả và tiêu đề bị xóa. Tệp còn *Track changes* hoặc bình luận bị từ chối: hãy chấp nhận/từ chối mọi thay đổi và xóa bình luận trong Word trước.
   - **Tải PDF đã che (dạng ảnh)**: mỗi trang được vẽ lại thành ảnh 150 DPI, vùng che tô đen. Tệp mới không còn lớp chữ, metadata hay liên kết của tệp gốc, nên không sao chép hay tìm kiếm được chữ. Lý do chọn cách này: [ghi chú về cách che PDF](research/pdf_redaction.md).

   Nút tải theo định dạng gốc chỉ hiện khi văn bản chưa bị sửa sau khi tải tệp. Mọi giá trị đã chọn được thay ở **mọi** chỗ xuất hiện trong tệp. Nếu máy chủ không tìm thấy một giá trị trong tệp gốc, nó từ chối xuất thay vì trả một tệp che thiếu. **Tệp gốc trên máy bạn không bị sửa.**

Tệp có mật khẩu, tệp hỏng, `.doc` đời cũ và các định dạng khác sẽ bị từ chối kèm lý do.

## PDF scan và OCR

PDF không có lớp chữ (ảnh scan) được đọc bằng [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) **nếu máy đã cài**. OCR là tùy chọn; không cài thì ứng dụng báo `PDF này không có lớp chữ`.

1. Cài Tesseract cho Windows (bản build của UB Mannheim: https://github.com/UB-Mannheim/tesseract/wiki). Khi cài, chọn thêm **Vietnamese** trong *Additional language data*.
2. Ứng dụng tự tìm `tesseract` trong `PATH` hoặc ở `C:\Program Files\Tesseract-OCR\tesseract.exe`. Nếu cài chỗ khác, đặt biến môi trường `TESSERACT_CMD` trỏ tới `tesseract.exe`. Đặt `PRIVACY_SLATE_OCR=0` để tắt OCR.
3. Khởi động lại server.

OCR chạy trên máy, tối đa 20 trang, mỗi trang vẽ ở 300 DPI trong bộ nhớ. Kết quả OCR có thể sai chữ, sai dấu, nhất là với bản scan mờ; hãy so với tệp gốc. Bản scan chỉ xuất được dạng `.txt`.

## Đọc trang Đánh giá

- Dòng đầu cho biết model và phiên bản quy tắc đang chạy. Số liệu chỉ hiện khi báo cáo `reports/current/evaluation.json` khớp với engine, model và các tập đánh giá; nếu không, trang nói rõ phần nào không khớp và không hiện số thay thế.
- Chọn tập (tiếng Anh, tiếng Việt, trộn) và độ nhạy để xem Precision, Recall, F1 theo từng loại và số thực thể chưa được che hết.
- Bảng *So sánh v2 và v3* là lịch sử, giữ lại để so hai phiên bản trên cùng holdout tiếng Anh.
- F1 là chất lượng phát hiện trên tập đánh giá, không phải mức độ an toàn của văn bản của bạn.

## Giới hạn

- Địa chỉ chỉ được nhận khi có số nhà, đơn vị (tầng, phòng, ngõ…) hoặc từ gợi ý; địa chỉ nước ngoài chưa được hỗ trợ. Chưa nhận diện ngày sinh, mật khẩu, mã OTP, biển số.
- Tên một âm tiết không có danh xưng, tên nước ngoài lạ trong tin nhắn trộn Việt – Anh và tên không dấu vẫn có thể bị bỏ sót.
- PDF che dạng ảnh không che được chữ nằm sẵn trong ảnh (chữ ký, con dấu, logo).
- Dãy số dài đúng đầu số di động (ví dụ mật khẩu wifi 0988…) có thể bị nhận nhầm là số điện thoại.
- Vẫn cần tự đọc lại bản đã che trước khi chia sẻ.
