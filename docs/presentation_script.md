# Kịch bản trình bày Privacy Slate — khoảng 8 phút

Phần trong ngoặc vuông là thao tác, không đọc thành tiếng. Thời gian đã tính cả thao tác. Nên tập một lần trên máy trình chiếu.

**Chuẩn bị trước:**
- Nhấp đúp `run_local\start_app.bat` (hoặc chạy `run_app.py --production --open`), kiểm tra góc phải có "Model sẵn sàng".
- Mở sẵn thư mục `backend\tests\fixtures\documents\` để kéo tệp `sample.pdf` vào ứng dụng.
- Mở sẵn [Hỏi đáp v3](defense_qa_v3.md) để tra khi bị hỏi.

## 0:00–0:40 — Vấn đề và mục tiêu

Khi nhờ AI viết lại email hay tóm tắt hợp đồng, chúng ta thường dán luôn tên, số điện thoại, số CCCD của người khác vào đó, và tất cả được gửi tới một máy chủ ta không kiểm soát.

Privacy Slate tìm những thông tin này trước khi văn bản được chia sẻ. Ứng dụng xử lý văn bản tiếng Việt và tiếng Anh, cả tài liệu Word và PDF. Người dùng rà soát, chọn phần cần che và lấy bản đã che. Mọi thứ chạy trên máy cá nhân, không gửi dữ liệu ra ngoài.

## 0:40–2:00 — Demo văn bản tiếng Việt

[Ở cột phải, chọn ví dụ "Biểu mẫu tiếng Việt", bấm Phát hiện.]

Bên trái là văn bản gốc, mỗi vùng có màu và tên loại ngay cạnh. Bên phải là danh sách vùng, gom theo loại. Ứng dụng tìm được tên, CCCD, số điện thoại, email và số tài khoản.

[Chỉ vào dòng "mã đơn hàng 0981234567".]

Dãy số này có đúng mười chữ số và đầu số di động, nhưng đứng sau "mã đơn hàng" nên không bị coi là số điện thoại. Với CCCD hay số tài khoản, ứng dụng chỉ báo khi có nhãn trường đi kèm. Một dãy số đứng một mình không bị coi là dữ liệu nhạy cảm.

[Bấm vào khung văn bản, nhấn J vài lần, nhấn Space ở một vùng.]

Người dùng rà bằng bàn phím: J/K chuyển vùng, Space bật hoặc tắt che, Delete xóa vùng nhận nhầm. Vùng được giữ lại hiện gạch ngang, và danh sách bên phải luôn đồng bộ.

[Mở tab "Đã che".]

Tab "Đã che" là kết quả cuối, có thể sao chép hoặc tải về.

## 2:00–3:00 — Tài liệu tải lên

[Kéo `sample.pdf` vào khung văn bản.]

Với tài liệu, ứng dụng đọc tệp trong bộ nhớ rồi cho xem bản trích xuất trước khi phân tích, kèm cảnh báo nếu có trang không có chữ hoặc dấu tiếng Việt bị tách. Nó từ chối tệp có mật khẩu, tệp hỏng hay PDF scan kèm lý do.

[Bấm Phân tích. Chỉ vào "Trang 1" trong danh sách.]

Mỗi vùng được ghi trang hoặc đoạn. Có một điểm chúng tôi nói rõ trên giao diện: ứng dụng che trên văn bản trích xuất, còn tệp gốc không bị sửa.

## 3:00–4:20 — Các kỹ thuật NLP

[Mở trang "Đánh giá", hoặc dùng slide sơ đồ trong README.]

Đây là bài toán nhận dạng thực thể ở mức span ký tự. Pipeline có bốn bước:

- Chuẩn hóa Unicode NFC trên một bản sao, giữ bảng ánh xạ offset, để tiếng Việt gõ dạng tổ hợp vẫn được che đúng chỗ.
- Nhận diện ngôn ngữ theo từng đoạn: tiếng Việt, tiếng Anh hay trộn.
- Lớp tiếng Anh là model NER chúng tôi tự train từ đầu: hash embedding và word vectors FastText tự train, encoder CNN 4 lớp, bộ giải mã transition-based.
- Lớp tiếng Việt là quy tắc: họ phổ biến, nhãn trường, danh xưng; loại trừ tên đường, trường học, công ty mang tên người; số điện thoại theo đầu số Việt Nam.

Chúng tôi cũng thử train một model tiếng Việt từ dữ liệu tổng hợp. Trên dữ liệu tổng hợp nó đạt gần 100%, nhưng trên tập dev viết tay chỉ 86% so với 97% của quy tắc, nên chúng tôi không dùng nó.

## 4:20–5:20 — Dữ liệu và cách đánh giá đáng tin

Tiếng Anh dùng NVIDIA Nemotron-PII, chia theo UID, loại văn bản gần trùng bằng MinHash LSH. Tập holdout 3.000 văn bản được khóa trước thí nghiệm đầu tiên và chấm đúng một lần.

Với tiếng Việt chưa có bộ dữ liệu phù hợp, nên chúng tôi soạn và gán nhãn thủ công: các tập dev chỉ để phát triển quy tắc, và tập kiểm tra mới nhất gồm 248 văn bản tiếng Việt và 191 văn bản trộn Việt–Anh, với những thể loại chưa từng xuất hiện khi phát triển: nhóm Zalo, phiếu giao hàng, hóa đơn, Slack. Mỗi tập kiểm tra được viết và khóa manifest trước khi chỉnh quy tắc, rồi chỉ chấm một lần. Tập kiểm tra cũ, sau khi chấm, mới được dùng làm dữ liệu phát triển.

[Chỉ dòng trạng thái đầu trang Đánh giá.]

Trang này chỉ hiện số liệu khi báo cáo khớp với model, quy tắc và mã nguồn đang chạy. Nếu có gì thay đổi, nó báo không khớp thay vì hiện số cũ.

## 5:20–6:40 — Kết quả

[Chuyển các tab Tiếng Anh, Tiếng Việt · test v3, Trộn · test v3.]

Tiếng Anh: F1 98,6%, gần như không đổi so với 98,64% của v3 trên cùng holdout. So với phiên bản v2, v3 tăng 6,84 điểm F1 với khoảng tin cậy từ 6,14 đến 7,55.

Tiếng Việt: F1 91,5%, tính cả địa chỉ; phiên bản trước chỉ đạt 79% trên cùng tập. Tên người tăng từ 78% lên 92%.

Văn bản trộn: F1 85,6%, tăng từ 78%. Precision trên 93% ở cả hai tập, lỗi còn lại chủ yếu là bỏ sót tên trong tin nhắn trộn và địa chỉ không có số nhà. Trên dữ liệu phát triển chúng tôi đạt khoảng 98%; khoảng cách đó cho thấy quy tắc vẫn khớp dữ liệu đã thấy hơn văn bản mới, và chúng tôi báo cáo đúng con số trên tập kiểm tra.

## 6:40–7:50 — Giới hạn và kết luận

[Tải một tệp DOCX, bấm Tải .docx đã che, mở tệp vừa tải.]

Với tệp Word, ứng dụng xuất lại đúng tệp đó với các giá trị đã được thay, giữ nguyên định dạng. Với PDF, mỗi trang được vẽ lại thành ảnh và tô đen, nên không còn chữ gốc nào trong tệp. PDF scan được đọc bằng OCR nếu máy có cài Tesseract.

Giới hạn: các tập tiếng Việt do cùng một tác giả với quy tắc viết, nên kết quả có thể lạc quan. Tên trong tin nhắn trộn và địa chỉ không có số nhà vẫn hay bị bỏ sót. Người dùng vẫn cần tự đọc lại bản đã che.

Tóm lại, chúng tôi đã xây dựng một model NER tự train, một lớp xử lý tiếng Việt có kiểm soát nhận nhầm, luồng xử lý tài liệu an toàn, và một quy trình đánh giá trung thực, tất cả chạy cục bộ trên CPU. Cảm ơn thầy cô và các bạn đã lắng nghe.
