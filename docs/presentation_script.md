# Kịch bản trình bày Privacy Slate — khoảng 8 phút

Phần trong ngoặc vuông là thao tác, không đọc thành tiếng. Thời gian đã tính cả thao tác và chờ chuyển màn hình. Nên tập nói một lần trên máy trình chiếu để điều chỉnh nhịp.

**Chuẩn bị trước:**
- Chạy `run_app.py --production --open`, kiểm tra góc phải có "Model sẵn sàng".
- Chuẩn bị sẵn để dán câu demo: `Contact: Ngoc Tran, tel 090-123-4567. Thanks, ngoc`
- Mở sẵn [Hỏi đáp v3](defense_qa_v3.md) để tra khi bị hỏi.

## 0:00–0:40 — Vấn đề và mục tiêu

Khi nhờ AI viết lại một email hay tóm tắt một tài liệu, chúng ta rất dễ dán luôn tên, email và số điện thoại của người khác vào đó. Privacy Slate giúp rà soát những thông tin này trước khi chia sẻ.

App tập trung vào ba loại thông tin: tên người, email và số điện thoại trong văn bản tiếng Anh. Người dùng xem kết quả, chọn phần cần che rồi lấy bản đã che. Mọi thứ chạy trên máy cá nhân, không gửi dữ liệu ra ngoài.

## 0:40–1:30 — Demo cơ bản

[Mở Workspace, chọn ví dụ "Email hỗ trợ", nhấn Ctrl+Enter.]

Bên trái là văn bản gốc, các vùng được phát hiện có màu theo loại. Bên phải là bản xem trước: tên, email và số điện thoại đều đã thành placeholder.

Tên Alice Smith xuất hiện hai lần và nhận cùng một placeholder `[PERSON_1]`, nên bản đã che vẫn đọc hiểu được. Phần văn bản còn lại được giữ nguyên từng ký tự.

## 1:30–3:00 — Mức độ nhạy và quyền kiểm soát của người dùng

[Dán câu demo, giữ chế độ Cân bằng, nhấn Ctrl+Enter.]

Ở chế độ Cân bằng, model bắt được tên Ngoc Tran nhưng bỏ sót số điện thoại. Không model nào hoàn hảo, nên app cho người dùng thêm công cụ.

[Chuyển sang "Ưu tiên che đủ".]

Chế độ Ưu tiên che đủ bật thêm các luật: regex cho số điện thoại, bắt tên theo nhãn trường như "Name:", và lan truyền một tên đã phát hiện sang các lần xuất hiện khác. Số điện thoại đã được bắt. Đổi lại, chế độ này dễ nhận nhầm hơn.

[Chỉ vào chữ "ngoc" viết thường cuối câu.]

Chữ "ngoc" viết thường vẫn bị sót ở mọi chế độ. [Ở chế độ xem "Vùng phát hiện", bôi đen "ngoc", chọn "Tên người".] Người dùng tự đánh dấu, vùng mới có nhãn nguồn "Thủ công" và được che ngay. Nếu app nhận nhầm, người dùng cũng có thể xóa vùng đó trong danh sách.

[Đổi "Kiểu che" sang "Che một phần", rồi "Giá trị giả nhất quán".]

Ngoài placeholder, có thể che một phần hoặc thay bằng giá trị giả nhất quán. App hiện cảnh báo vì hai kiểu này vẫn để lộ một phần thông tin, hoặc có thể bị tưởng là thật.

## 3:00–3:40 — Những trường hợp dễ sai

[Chọn ví dụ "Trường hợp dễ nhầm", phát hiện.]

Câu này có "May" vừa là tên người vừa là tên tháng, và một mã tài khoản 10 chữ số trông giống số điện thoại. Model không nhận nhầm vùng nào. App vẫn nhắc rằng không phát hiện được gì không có nghĩa là văn bản đã an toàn.

[Chọn "Emoji & xuống dòng", phát hiện.]

Emoji là ca kiểm thử quan trọng: Python và JavaScript đếm vị trí ký tự khác nhau. Backend trả offset theo Unicode code point, frontend chuyển sang UTF-16 trước khi tô màu, nên vị trí luôn đúng.

## 3:40–4:50 — Các kỹ thuật NLP

[Mở trang "Cách hoạt động & đánh giá", chỉ sơ đồ pipeline.]

Về NLP, đây là bài toán nhận dạng thực thể có tên ở mức span ký tự. Model được train hoàn toàn từ đầu, không dùng trọng số pretrained nào:

- Văn bản được tách từ bằng tokenizer luật, nhãn mã hóa theo sơ đồ BILUO.
- Mỗi từ được biểu diễn bằng hash embedding từ dạng chuẩn hóa, tiền tố, hậu tố và hình dạng chữ, ghép với word vectors FastText do nhóm tự train. Nhờ subword, model xử lý được cả những tên chưa gặp.
- Một encoder CNN 4 lớp học ngữ cảnh xung quanh mỗi từ, rồi bộ giải mã transition-based dự đoán ranh giới và nhãn của thực thể.

Sau model là lớp luật theo mức độ nhạy, rồi bước giải quyết chồng lấn ưu tiên email, rồi điện thoại, rồi tên.

## 4:50–5:50 — Dữ liệu và cách đánh giá đáng tin

[Chỉ phần Dataset & nguồn dữ liệu.]

Dữ liệu là NVIDIA Nemotron-PII: văn bản tiếng Anh synthetic có gán nhãn vị trí. Trước khi train, nhóm chốt quy ước nhãn: số fax tính là điện thoại, danh xưng như "Dr." không thuộc tên. Cả hai quyết định đều dựa trên thống kê từ tập train.

Điểm nhóm chú trọng nhất là đánh giá trung thực. Tập holdout 3.000 document được khóa bằng manifest và commit **trước** thí nghiệm đầu tiên. Mọi lựa chọn chỉ dựa trên tập validation. Holdout được chấm đúng một lần, sau khi đóng băng hệ thống. Các tập được tách theo UID, và văn bản gần trùng được loại bằng MinHash LSH để không rò rỉ.

## 5:50–6:50 — Thí nghiệm và kết quả

[Chỉ phần "Thí nghiệm v3" và learning curve.]

Nhóm chạy 15 run thí nghiệm, khoảng 11 giờ GPU, mỗi cấu hình 2 seed. Cải thiện lớn nhất đến từ dữ liệu: tăng từ 6.000 lên hơn 93.000 document đưa F1 validation từ 94,4% lên 98,1%. Word vectors tự train và lịch learning rate được giữ vì vượt ngưỡng khai báo trước. Nhãn phụ, pretrain và tăng cường dữ liệu bị bỏ vì không giúp.

[Chỉ bảng holdout.]

Trên holdout, v3 đạt F1 **98,64%**, so với 91,79% của phiên bản trước. Mức chênh 6,84 điểm có khoảng tin cậy 95% từ 6,14 đến 7,55 điểm, tính bằng paired bootstrap trên cùng document. Email và điện thoại đều trên 99,5%; tên người 97,85%.

Nhìn theo cách người dùng quan tâm: chỉ 77 trên 5.433 thông tin chưa được che hết, so với 590 ở phiên bản trước.

## 6:50–7:50 — Giới hạn và kết luận

[Chỉ phần "Những trường hợp model vẫn có thể sai".]

Lỗi còn lại chủ yếu là tên người: bị bỏ sót hoàn toàn hoặc nhận nhầm. Dữ liệu là synthetic từ một nguồn, nên kết quả chưa chứng minh được trên văn bản thật. App chỉ hỗ trợ tiếng Anh và ba loại thông tin; địa chỉ, số tài khoản hay mật khẩu sẽ không được che. Vì vậy người dùng vẫn cần rà soát bản xem trước.

Tóm lại, nhóm đã xây dựng một model NER tự train từ đầu, một quy trình đánh giá chống rò rỉ, và một ứng dụng chạy cục bộ trên CPU với thời gian phản hồi dưới 30 ms cho văn bản 3.000 ký tự. Cảm ơn thầy cô và các bạn đã lắng nghe.
