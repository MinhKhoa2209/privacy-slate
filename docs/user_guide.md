# Hướng dẫn sử dụng

## Khởi chạy

Tại thư mục dự án:

```powershell
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

Ứng dụng mở ở `http://127.0.0.1:8000/workspace`. Chế độ này chỉ cần Python, model và `frontend/dist`; không cần Node hay Internet. Nhấn Ctrl+C trong cửa sổ server để dừng. Trên máy demo có sẵn `run_local\start_app.bat`: build lại giao diện rồi khởi động server.

Khi phát triển giao diện, chạy `run_app.py --open` (Vite ở cổng 5173). Không chạy hai chế độ cùng lúc vì cả hai dùng backend ở cổng 8000.

## Rà soát văn bản

1. Chọn tab **Dán văn bản**, hoặc thử ví dụ bên dưới khung nhập. Giới hạn 200.000 ký tự.
2. Mở **Độ nhạy** để chọn *Ưu tiên ít nhầm*, *Cân bằng* (mặc định) hoặc *Ưu tiên ít bỏ sót*. Mỗi lựa chọn có giải thích đánh đổi ngay bên cạnh.
3. Bấm **Tìm thông tin nhạy cảm** (hoặc Ctrl+Enter).
4. Rà các vùng gạch dưới trong tài liệu. Danh sách bên trái ghi giá trị, loại và vị trí, mặc định theo thứ tự trong tài liệu; có tìm kiếm, lọc loại và sắp xếp theo loại.
   - Bấm một vùng trong văn bản để làm sáng dòng tương ứng trong danh sách, và ngược lại.
   - Với văn bản đang được chọn: **J/K** (hoặc ↑/↓) chuyển vùng, **Space** bật/tắt che, **Delete** xóa vùng nhận nhầm, **M** đánh dấu đoạn đang bôi đen.
   - Bỏ chọn cả nhóm để giữ nguyên, hoặc mở **Chi tiết** để chọn từng lần xuất hiện. Vùng giữ nguyên có viền đứt, không bị gạch ngang.
   - **Nhận diện nhầm** loại vùng khỏi danh sách; khác với giữ nguyên một thông tin vẫn được nhận diện đúng.
   - Bôi đen đoạn bị sót rồi bấm **Đánh dấu thông tin** và chọn loại. Có thể dùng **Hoàn tác** cho thay đổi rà soát gần nhất (tối đa 20 thay đổi trong RAM).
5. Mở tab **Bản đã che** để đọc bản kết quả, hoặc bấm **Xem trước và xuất** để chọn cách che: nhãn thay thế, che một phần hoặc giá trị giả.
6. Chọn **Định dạng tải xuống** rồi bấm **Tải bản đã che**, hoặc **Sao chép văn bản đã che**. Nút **Quay lại rà soát** giữ nguyên các lựa chọn.
7. Trong menu **Tùy chọn tài liệu** (dấu ba chấm), chọn **Xóa phiên** khi xong. Thao tác này bỏ nội dung và quyết định khỏi phiên, không xóa file trên máy hay clipboard. Cùng menu có **Sửa văn bản**, **Thay tài liệu** và **Tìm lại thông tin**.

Trên điện thoại, chuyển **Tài liệu / Danh sách vùng** để dành đủ diện tích cho từng việc. Chọn một giá trị trong danh sách sẽ quay về vị trí tương ứng trong tài liệu. Nút **Xem trước và xuất** nằm ở thanh tài liệu phía trên; các thiết lập xuất chỉ hiện ở giai đoạn xuất.

Sửa văn bản làm kết quả cũ hết hiệu lực ngay. Đổi độ nhạy sẽ phân tích lại nhưng giữ các vùng bạn tự đánh dấu, các vùng bạn đã xóa và các vùng bạn đã bỏ chọn. Nội dung vẫn còn khi chuyển sang trang Đánh giá, nhưng mất khi tải lại hoặc đóng trang. Ứng dụng không lưu lịch sử.

Bấm logo **Privacy Slate** để về màn hình nhập mới và đặt lại phiên. Nếu có quyết định rà soát thủ công, ứng dụng hỏi trước khi bỏ chúng. Chọn mục **Rà soát** trên thanh điều hướng để tiếp tục tài liệu đang làm.

## Kiểm tra tài liệu

1. Mở tab **Tải tài liệu** rồi **Chọn tệp**, hoặc kéo tệp vào vùng làm việc. Hỗ trợ TXT (UTF-8/UTF-16), DOCX và PDF (PDF scan cần OCR, xem bên dưới); tối đa 10 MB, 50 trang, 200.000 ký tự sau trích xuất.
2. Ứng dụng đọc tệp trong bộ nhớ và hiện bản trích xuất kèm số trang, số ký tự và cảnh báo:
   - trang không có chữ (thường là ảnh scan; nội dung trang đó không được kiểm tra),
   - dấu tiếng Việt bị tách khỏi chữ (font trong PDF thiếu ký tự; nên dùng bản DOCX),
   - text box trong DOCX không được trích xuất,
   - chữ được đọc bằng OCR (có thể đọc sai; hãy so với tệp gốc).
3. Đọc nhanh bản trích xuất rồi bấm **Tìm thông tin nhạy cảm**. Có thể **Hủy** trong lúc đọc tệp hoặc phân tích. Khi thay tài liệu, đọc tệp mới thất bại hoặc bị hủy sẽ giữ tài liệu và quyết định đang làm.
4. Rà soát như với văn bản dán. Danh sách ghi vị trí theo trang (PDF) hoặc đoạn, bảng (DOCX).
5. Bấm **Xem trước và xuất**, chọn định dạng rồi **Tải bản đã che**:
   - **TXT · văn bản thuần**: văn bản trích xuất đã che, tên `<tên tệp>-da-che.txt`.
   - **DOCX · giữ định dạng**: bản sao của tệp Word, các giá trị đã chọn được thay ngay trong tệp (kể cả bảng, header, footer, chú thích, text box), định dạng giữ nguyên, thông tin tác giả và tiêu đề bị xóa. Tệp còn *Track changes* hoặc bình luận bị từ chối: hãy chấp nhận/từ chối mọi thay đổi và xóa bình luận trong Word trước.
   - **PDF · dạng ảnh**: mỗi trang được vẽ lại thành ảnh 150 DPI, vùng che tô đen. Tệp mới không còn lớp chữ, metadata hay liên kết của tệp gốc, nên không sao chép hay tìm kiếm được chữ. Lý do chọn cách này: [ghi chú về cách che PDF](research/pdf_redaction.md).

   Định dạng gốc chỉ chọn được khi nội dung khớp với bản trích xuất và không phải bản scan qua OCR. DOCX thay các giá trị đã chọn tại mọi chỗ phù hợp trong tệp; PDF che các vùng theo vị trí chữ. Nếu máy chủ không tìm thấy một giá trị cần che, nó từ chối xuất và gợi ý TXT. **Tệp gốc trên máy bạn không bị sửa.**

Tệp có mật khẩu, tệp hỏng, `.doc` đời cũ và các định dạng khác sẽ bị từ chối kèm lý do.

## PDF scan và OCR

PDF không có lớp chữ (ảnh scan) được đọc bằng [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) **nếu máy đã cài**. OCR là tùy chọn; không cài thì ứng dụng báo `PDF này không có lớp chữ`.

1. Cài Tesseract cho Windows (bản build của UB Mannheim: https://github.com/UB-Mannheim/tesseract/wiki). Khi cài, chọn thêm **Vietnamese** trong *Additional language data*.
2. Ứng dụng tự tìm `tesseract` trong `PATH` hoặc ở `C:\Program Files\Tesseract-OCR\tesseract.exe`. Nếu cài chỗ khác, đặt biến môi trường `TESSERACT_CMD` trỏ tới `tesseract.exe`. Đặt `PRIVACY_SLATE_OCR=0` để tắt OCR.
3. Khởi động lại server.

OCR chạy trên máy, tối đa 20 trang, mỗi trang vẽ ở 300 DPI trong bộ nhớ. Kết quả OCR có thể sai chữ, sai dấu, nhất là với bản scan mờ; hãy so với tệp gốc. Bản scan chỉ xuất được dạng `.txt`.

## Đọc trang Đánh giá

- Mục **Hiện tại** chỉ hiện số liệu khi `reports/current/evaluation.json` khớp với engine, model và các tập đánh giá. Trạng thái chưa có báo cáo, báo cáo không khớp và lỗi tải được trình bày riêng.
- Chọn ngôn ngữ/tập dữ liệu và chế độ phát hiện để xem Precision, Recall, F1, số chưa che hết và bảng theo loại. Mặc định là tập tiếng Việt hiện hành. Trên điện thoại, chỉ bảng cuộn ngang để xem thêm cột.
- Mục **Lịch sử** chứa bảng *So sánh v2 và v3* trên cùng holdout tiếng Anh và kết quả engine hiện tại trên những tập cũ đã xem.
- Mục **Phương pháp** trình bày nguồn dữ liệu và cách huấn luyện, xử lý tiếng Việt.
- Tập được khóa trước lần đánh giá vẫn trở thành dữ liệu đã xem sau khi chấm; cần tập mới cho lần cải tiến tiếp theo.
- F1 là chất lượng phát hiện trên tập đánh giá, không phải mức độ an toàn của văn bản của bạn.

## Giới hạn

- Địa chỉ không có số nhà hoặc tín hiệu ngữ cảnh vẫn dễ bị bỏ sót. Hệ thống có quy tắc cho một số địa chỉ kiểu tiếng Anh, nhưng chưa bao phủ mọi cách viết. Chưa nhận diện ngày sinh, mật khẩu, mã OTP, biển số.
- Tên một âm tiết không có danh xưng, tên nước ngoài lạ trong tin nhắn trộn Việt – Anh và tên không dấu vẫn có thể bị bỏ sót.
- PDF che dạng ảnh không che được chữ nằm sẵn trong ảnh (chữ ký, con dấu, logo).
- Dãy số dài đúng đầu số di động (ví dụ mật khẩu wifi 0988…) có thể bị nhận nhầm là số điện thoại.
- Vẫn cần tự đọc lại bản đã che trước khi chia sẻ.
