# Che thông tin trong PDF: các cách làm và lựa chọn của Privacy Slate

Ghi chú nghiên cứu cho tính năng "Tải PDF đã che" (v4.1).

## Vấn đề

Che một vùng trong PDF không đơn giản như tô một hình chữ nhật đen. PDF lưu chữ và hình vẽ thành các lệnh riêng. Một ô đen vẽ đè lên chỉ che phần nhìn thấy: chữ bên dưới vẫn còn trong tệp, nên vẫn chọn, sao chép, tìm kiếm hoặc trích xuất được. Đây là lỗi lộ dữ liệu thường gặp nhất khi che PDF.

Ngoài lớp chữ, thông tin nhạy cảm còn có thể nằm ở metadata (tác giả, tiêu đề), bookmark, chú thích, liên kết, tệp đính kèm, trường form, các phiên bản cũ (incremental update) và văn bản thay thế của ảnh.

## Các cách làm

| Cách | Cách hoạt động | Ưu điểm | Nhược điểm |
|---|---|---|---|
| Vẽ ô đen đè lên | Thêm hình chữ nhật vào trang | Đơn giản, giữ nguyên chữ còn lại | **Không an toàn**: chữ gốc vẫn còn trong tệp |
| Redaction thật trên lớp nội dung | Xóa các glyph, hình và ảnh nằm trong vùng che khỏi content stream, rồi vẽ ô đen (ví dụ `apply_redactions` của PyMuPDF) | Tệp vẫn tìm kiếm được, nhỏ, sắc nét | Cần thư viện sửa content stream đúng; ảnh bị cắt một phần, font subset, chữ xoay là các trường hợp khó; PyMuPDF dùng giấy phép AGPL-3.0 hoặc giấy phép thương mại |
| Raster hóa (vẽ lại thành ảnh) | Vẽ mỗi trang thành ảnh, tô đen vùng che trên ảnh, ghép lại thành PDF chỉ có ảnh | Không còn gì của tệp gốc: lớp chữ, metadata, liên kết, đính kèm, form, phiên bản cũ đều mất; dễ kiểm chứng | Mất khả năng tìm kiếm và chọn chữ; tệp lớn hơn; chữ bị răng cưa nếu DPI thấp |
| Raster hóa rồi OCR lại | Như trên, sau đó chạy OCR để thêm lớp chữ mới | Tìm kiếm lại được | Lớp chữ OCR có thể đọc sai; vùng đã che có thể bị OCR "đọc" ra rác; thêm phụ thuộc |

## Lựa chọn

Privacy Slate dùng **raster hóa** với `pypdfium2` (BSD-3-Clause / Apache-2.0) và Pillow (MIT-CMU):

1. Mở PDF trong RAM bằng PDFium.
2. Với mỗi trang, tìm từng giá trị đã chọn qua lớp chữ của PDFium (`PdfTextPage.search`). Kết quả là các hình chữ nhật theo đơn vị point.
3. Vẽ trang thành ảnh 150 DPI, tô đen các hình chữ nhật (thêm lề 1,5 pt).
4. Ghép các ảnh thành một PDF mới bằng Pillow. Không sao chép bất cứ đối tượng nào của tệp gốc.
5. Nếu có giá trị đã chọn mà không tìm thấy trên trang nào, máy chủ trả lỗi `EXPORT_INCOMPLETE` và không trả tệp. Như vậy người dùng không nhận một tệp tưởng là đã che hết.

Lý do chọn:

- Đúng mục tiêu của dự án: an toàn trước, tiện sau. Raster hóa loại bỏ toàn bộ lớp chữ và metadata, nên không thể lộ qua sao chép hay trích xuất.
- Kiểm chứng được: test tự động kiểm tra rằng PDF xuất ra không còn chữ nào trích xuất được.
- Giấy phép phù hợp: tránh AGPL (PyMuPDF) cho một dự án học tập muốn giữ giấy phép mở đơn giản.

## Giới hạn đã biết

- PDF xuất ra không tìm kiếm được và lớn hơn bản gốc (khoảng 100–300 KB mỗi trang A4 ở 150 DPI).
- Vị trí che dựa vào lớp chữ của PDFium. Nếu cách PDFium tách chữ khác với `pypdf` (dùng để trích văn bản) đến mức không tìm thấy giá trị, việc xuất bị từ chối thay vì che thiếu.
- PDF scan (chữ đọc bằng OCR) chưa xuất được dạng PDF, vì vị trí chữ đến từ Tesseract chứ không phải lớp chữ. Khi đó chỉ xuất được bản `.txt`.
- Chữ nằm trong ảnh (logo, chữ ký, con dấu chụp) không được tìm thấy, nên không được che.

## DOCX

Với DOCX, Privacy Slate sửa trực tiếp văn bản. Mỗi lần xuất hiện của giá trị đã chọn được thay trong các `w:t` của đoạn văn, kể cả khi giá trị bị chia qua nhiều run. Việc thay áp dụng cho thân văn bản, bảng, header, footer, chú thích cuối trang và text box. Metadata của tài liệu (tác giả, tiêu đề, công ty) bị xóa. Tệp còn "Track changes" hoặc bình luận bị từ chối (`TRACKED_CHANGES`, `HAS_COMMENTS`), vì nội dung cũ trong đó sẽ không được che. Sau khi thay, máy chủ đọc lại tệp và từ chối trả kết quả nếu còn sót giá trị nào.

## Tham khảo

- PDFium text API (`FPDFText_FindStart`, `FPDFText_GetRect`) qua pypdfium2: https://pypdfium2.readthedocs.io
- PyMuPDF redaction (`add_redact_annot`, `apply_redactions`) và giấy phép AGPL: https://pymupdf.readthedocs.io
- NSA, *Redacting with Confidence: How to Safely Publish Sanitized Reports Converted From Word to PDF* (2005), mô tả lỗi ô đen đè lên chữ.
