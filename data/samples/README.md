# Tệp mẫu để thử Privacy Slate

Bộ tệp để thử nhanh app bằng tay, khi demo hoặc khi kiểm tra sau một lần sửa engine. **Mọi tên, số, email và địa chỉ trong thư mục này đều là thông tin giả.** Thẻ căn cước trong `pdf/02_…` là ảnh tự vẽ, không phải thẻ thật.

Thư mục này khác `data/eval/`, nơi chứa các tập đánh giá có gán nhãn dùng để chấm điểm. Không dùng tệp ở đây để tính F1.

## Cách dùng

1. Chạy app: `run_local\start_app.bat`, rồi mở http://127.0.0.1:8000/workspace.
2. Mở thẻ **Tải tài liệu**, chọn một tệp trong thư mục này. Với tệp `.txt`, bạn cũng có thể mở tệp, copy nội dung và dán vào thẻ **Dán văn bản**.
3. Bấm **Tìm thông tin nhạy cảm** ở chế độ Cân bằng, rồi so kết quả với bảng dưới đây.

Danh sách đầy đủ các vùng mà engine `privacy-slate-rules-v4.2.1` tìm được cho từng tệp nằm trong [`expected.json`](expected.json).

## Danh sách tệp

### Văn bản (`txt/`)

| Tệp | Thử điều gì | Kết quả mong đợi |
|---|---|---|
| `01_bieu_mau_vi.txt` | Biểu mẫu tiếng Việt có nhãn trường | 2 tên, CCCD, mã số thuế, số điện thoại, email, địa chỉ, số tài khoản |
| `02_tin_nhan_nhom.txt` | Chat nhóm: tên không có họ, tên trong danh sách, tên viết thường, tổng đài | Ngọc Lan, Bảo Long, Minh Thư, "hoàng", Quyên, Dũng, Hiếu, An; số điện thoại; 1900 6750 |
| `03_email_tron_viet_anh.txt` | Email trộn Việt–Anh, địa chỉ kiểu tiếng Anh có tên tòa nhà | Daniel, Oliver, Sarah, Lê Hoàng Yến, Minh Khang, Tuấn, Ngọc Hân; email; số +84; địa chỉ "Dreamplex, 21 Nguyen Trung Ngan…" |
| `04_english_contact.txt` | Văn bản tiếng Anh, do model NER tự train xử lý | Margaret Ellison, Thomas Reed (và các lần nhắc lại), số điện thoại Mỹ, email |
| `05_hop_dong_thue_nha.txt` | Hợp đồng: 2 CCCD, hộ chiếu, số bàn, số tài khoản | 2 tên (một tên lặp lại), 2 CCCD, hộ chiếu, số bàn, địa chỉ, số tài khoản |
| `06_khong_co_thong_tin.txt` | Trường hợp **không được che**: ngày, mã đơn, mã OTP, mật khẩu wifi, tên đường, số khẩn cấp 113/114/115 | Không có vùng nào |
| `07_unicode_to_hop_nfd.txt` | Chữ có dấu lưu ở dạng tổ hợp (NFD), dấu tách khỏi chữ | Nguyễn Thị Hồng Nhung, số điện thoại; vị trí tô màu vẫn khớp văn bản gốc |
| `08_khong_dau.txt` | Tiếng Việt không dấu | Nguyen Van Thanh (và "Thanh" lặp lại), số điện thoại, địa chỉ không dấu |
| `09_utf16.txt` | Tệp mã hóa UTF-16 | Vũ Minh Châu, số điện thoại |

### Word (`docx/`)

| Tệp | Thử điều gì | Kết quả mong đợi |
|---|---|---|
| `01_hop_dong_lao_dong.docx` | Tên bị tách qua nhiều run in đậm, bảng, header, footer, metadata tác giả | 11 vùng. **Tải .docx đã che** thành công: chữ được thay ngay trong tệp, định dạng giữ nguyên, thông tin tác giả bị xóa |
| `02_co_track_changes.docx` | Tệp còn *Track changes* | Phân tích bình thường, nhưng **xuất .docx bị từ chối** với thông báo yêu cầu chấp nhận hoặc từ chối mọi thay đổi trước |

### PDF (`pdf/`)

| Tệp | Thử điều gì | Kết quả mong đợi |
|---|---|---|
| `01_thu_moi_co_lop_chu.pdf` | PDF 2 trang có lớp chữ | 9 vùng (tên, email, số điện thoại, địa chỉ, CCCD, hộ chiếu, số bàn). **Tải PDF đã che** cho ra PDF dạng ảnh, vùng che tô đen, không còn lớp chữ |
| `02_the_can_cuoc_gia_scan_xoay.pdf` | Ảnh scan thẻ căn cước **giả**, xoay 90°; cần OCR | Cảnh báo "đọc bằng OCR"; số CCCD, họ tên, địa chỉ. Chỉ xuất được `.txt` |
| `03_thu_moi_ban_scan.pdf` | Bản scan của tệp `01`, nghiêng 1,5°; cần OCR | Gần giống tệp `01`. Có thể có lỗi OCR, ví dụ "Ánh Dương" đọc thành "Duong" và bị nhận nhầm là tên. Chỉ xuất được `.txt` |

## Lưu ý

- Các tệp PDF scan cần Tesseract OCR có gói tiếng Việt (xem `docs/user_guide.md`, mục "PDF scan và OCR"). Kết quả OCR có thể khác đôi chút giữa các phiên bản Tesseract, nên `expected.json` chỉ chính xác tuyệt đối với tệp có lớp chữ.
- Tệp `07_…` và `09_…` cố ý lưu ở dạng NFD và UTF-16. Đừng mở rồi lưu lại bằng trình soạn thảo, vì làm vậy có thể đổi mã hóa của tệp.
- Khi sửa engine, chạy lại toàn bộ tệp mẫu và so với `expected.json`. Nếu kết quả đổi theo hướng tốt hơn, cập nhật `expected.json`.
