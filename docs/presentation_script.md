# Kịch bản trình bày Privacy Slate — khoảng 7–8 phút

Phần trong ngoặc vuông là thao tác, không đọc thành tiếng. Dùng ví dụ synthetic trong app; thời gian bao gồm thao tác và chờ chuyển màn hình. Tập nói một lần với máy trình chiếu để điều chỉnh nhịp.

## 0:00–0:45 — Vấn đề và mục tiêu

Khi cần nhờ AI viết lại một email hoặc tóm tắt nội dung, chúng ta có thể dán luôn tên, email và số điện thoại của người khác vào đó. Nhóm em xây Privacy Slate để hỗ trợ rà soát những thông tin này trước khi chia sẻ.

App tập trung vào ba loại: tên người, email và số điện thoại trong văn bản tiếng Anh. Người dùng xem kết quả phát hiện, chọn phần muốn che rồi lấy bản đã thay thế. Mọi bước trong bản demo chạy trên máy local.

## 0:45–1:45 — Demo phát hiện thông tin

[Mở Workspace, chọn “Email hỗ trợ”, bấm “Phát hiện thông tin”.]

Ở bên trái là văn bản gốc. Những vùng được phát hiện có màu và nhãn để người dùng nhận biết loại thông tin. Bên phải là bản xem trước, trong đó các vị trí được chọn đã thành placeholder.

Tên Alice Smith xuất hiện hai lần và dùng cùng `[PERSON_1]`. Email và điện thoại có placeholder riêng. App giữ nguyên phần văn bản nằm ngoài các vùng được chọn.

## 1:45–2:45 — NLP được dùng thế nào?

[Chỉ nguồn phát hiện trong danh sách.]

Nhóm kết hợp NER tự train và regex. NER học từ văn bản có nhãn để dự đoán vị trí và loại thực thể. Regex nhận dạng các pattern email hoặc điện thoại. Backend hợp nhất các dự đoán, xử lý vùng chồng lấn rồi trả offsets cho frontend.

Nhóm khởi tạo spaCy blank English, train embedding/tok2vec và NER từ đầu cho ba nhãn, không dùng pretrained weights. Đây là supervised learning vì dữ liệu train đã có vị trí và nhãn thực thể.

## 2:45–3:45 — Người dùng kiểm soát output

[Mở nhóm tên có hai lần xuất hiện, bỏ chọn lần thứ hai.]

Bản xem trước đã giữ lại lần tên mà em vừa bỏ chọn. Số placeholder của lần còn lại không thay đổi. App cũng báo còn vị trí đã phát hiện nhưng đang được giữ nguyên.

[Copy hoặc tải TXT; sau đó sửa input.]

Nếu sửa văn bản gốc, kết quả cũ bị bỏ và nút copy không thể dùng bản cũ như kết quả hiện tại. Khi chuyển sang trang đánh giá rồi quay lại, phiên làm việc vẫn được giữ trong memory. Nút Xóa sẽ xóa trạng thái của app.

## 3:45–4:30 — Unicode và tính đúng của phần mềm

[Chọn ví dụ “Emoji & xuống dòng”, chạy phát hiện.]

Emoji là một ca kiểm thử cần chú ý. Python và JavaScript đếm vị trí ký tự khác nhau, nên frontend chuyển offset code point sang UTF-16 trước khi highlight. Nhóm đã kiểm tra emoji, xuống dòng CRLF, email lặp và placeholder đã có sẵn.

Các request cũ cũng bị hủy hoặc bỏ qua khi người dùng đổi nội dung hay checkbox. Điều này giúp tránh việc một response chậm ghi đè bản xem trước mới.

## 4:30–5:30 — Dataset và training

[Mở Evaluation, chỉ phần dataset và training.]

Nhóm dùng NVIDIA Nemotron-PII trên Hugging Face. Đây là văn bản tiếng Anh synthetic, có annotation ở mức span. Hai file Parquet tại revision đã lưu có tổng cộng 200.000 bản ghi.

Nhóm kiểm tra offset, mapping nhãn, loại bản lỗi và trùng, sau đó chuẩn bị 6.000 train, 1.000 validation và 1.000 test. Training trên RTX 3050 chạy 12 epoch trong khoảng 17,4 phút. Epoch 7 có validation F1 tốt nhất, 93,97%, nên được chọn để đưa vào app. Tập test được dùng sau bước chọn checkpoint.

## 5:30–6:45 — Kết quả và cải tiến có kiểm soát

[Chỉ bảng trên Evaluation và dòng đối chiếu v1/v2.]

Trên holdout mới, NER đạt exact F1 93,66%, hybrid v2 đạt 94,07%. Exact match yêu cầu đúng cả vị trí và nhãn, không chỉ che được một phần tên.

Bản v1 từng nhận dư PHONE, chẳng hạn nhầm IP thành điện thoại. Nhóm chọn lại policy trên validation, rồi khóa policy trước khi đo trên holdout mới. Trên cùng holdout này, hybrid v1 có F1 87,26%, còn v2 là 94,07%. Số nhận dư giảm rõ nhưng Recall cũng giảm nhẹ; đây là đánh đổi cần trình bày.

Những ví dụ lỗi trên trang là lỗi còn lại. App không bảo đảm ẩn danh hoàn chỉnh, và nhóm chưa kết luận đây là cấu hình tốt nhất trong mọi điều kiện.

## 6:45–7:45 — Khả năng demo và giới hạn

Model được train trên GPU nhưng inference của app chạy CPU. Cùng checkpoint đã trả spans giống nhau trên 1.000 validation và bốn ví dụ demo khi đối chiếu CPU với GPU. Bản production cũng đã được kiểm chứng khi chặn kết nối Internet ở process và browser, chỉ cho phép loopback.

Privacy Slate vẫn có thể bỏ sót hoặc nhận nhầm. App chỉ hỗ trợ ba loại thông tin; địa chỉ, tài khoản, mật khẩu và thông tin từ ngữ cảnh có thể vẫn còn. Người dùng cần rà soát bản xem trước trước khi chia sẻ.

Phần nhóm đã hoàn thành gồm model tự train, pipeline phát hiện/thay thế, giao diện hai trang và báo cáo đánh giá có ground truth. Bộ bàn giao có source, checkpoint, cấu hình và hướng dẫn để chạy lại bản demo.
