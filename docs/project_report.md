# Privacy Slate: báo cáo đồ án NLP

Cập nhật 24/12/2026. Phiên bản v5.1, model `ner-dc8a91bbf473`.

## 1. Bài toán

Trước khi dán một văn bản vào công cụ AI hoặc gửi cho người khác, người dùng cần loại bỏ thông tin cá nhân trong đó. Privacy Slate tìm thông tin cá nhân trong văn bản tiếng Anh, cho người dùng rà soát từng mục, rồi tạo bản đã che. Ứng dụng chạy hoàn toàn trên máy cá nhân.

Về NLP, đây là bài toán **nhận dạng thực thể có tên (NER) ở mức ký tự**. Đầu vào là văn bản; đầu ra là vị trí bắt đầu, vị trí kết thúc và loại của từng thực thể. Hệ thống nhận chín loại: tên người, email, số điện thoại, địa chỉ, ngày sinh, mã định danh, thẻ tín dụng, tài khoản ngân hàng và địa chỉ IP.

## 2. Kiến thức NLP được áp dụng

| Kiến thức | Áp dụng |
|---|---|
| Tách từ và căn nhãn | Tokenizer của spaCy; nhãn ký tự được căn sang token, văn bản có nhãn lệch bị loại khỏi train |
| Biểu diễn từ | Vector FastText (CBOW, 128 chiều, subword 3–5 ký tự) tự train, kết hợp đặc trưng tiền tố, hậu tố, hình dạng chữ |
| Mô hình ngữ cảnh | CNN 4 lớp trên chuỗi token |
| Gán nhãn chuỗi | Bộ giải mã transition-based với sơ đồ BILUO |
| Biểu thức chính quy và luật | Bổ sung ngày sinh sau từ gợi ý; thêm luật ở chế độ Catch more |
| Chuẩn hóa văn bản | Unicode NFC kèm bảng ánh xạ về vị trí gốc |
| Chống rò rỉ dữ liệu | Chia theo `uid`; phát hiện văn bản gần trùng bằng MinHash |
| Đánh giá | Precision, Recall, F1 theo khớp chính xác; khoảng tin cậy bootstrap |

Không chuyển chữ thường, bỏ stop word hay stemming, vì ứng dụng phải che đúng từng ký tự của văn bản gốc.

## 3. Dữ liệu

Nguồn là [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), giấy phép CC BY 4.0: 200.000 văn bản tiếng Anh tổng hợp có nhãn ở mức ký tự, gồm 100.000 train và 100.000 test.

**Quy trình:**

1. Khóa tập kiểm tra 3.000 văn bản từ tệp test, loại văn bản trùng và gần trùng với train.
2. Gộp 16 nhãn gốc thành 9 loại theo bảng nhãn chốt trước khi train.
3. Loại văn bản có nhãn sai vị trí, bỏ nhãn vô lý như email không có @.
4. Tách từ, căn nhãn, loại văn bản bị lệch.
5. Chia train và validation theo `uid`.

| Tập | Văn bản | Nhãn |
|---|---:|---:|
| Train | 92.394 | 217.197 |
| Validation | 2.996 | 7.112 |
| Kiểm tra (holdout v5) | 3.000 | 8.459 |

Tập kiểm tra giữ nguyên nhãn gốc. Có 70 nhãn mà tokenizer không biểu diễn được; chúng được giữ lại và tính là lỗi. Chi tiết: [dataset card](reports/dataset_card.md).

## 4. Huấn luyện

Mọi tham số được train từ đầu, không dùng trọng số có sẵn. Tối ưu bằng Adam, dropout 0,2, learning rate tăng rồi giảm tuyến tính, trên GPU RTX 3050 Laptop.

Các thí nghiệm chọn theo F1 validation với quy tắc khai báo trước: chỉ giữ thay đổi giúp tăng ít nhất 0,1 điểm. Vòng đầu, với ba loại thông tin, chọn được công thức: dùng toàn bộ dữ liệu (+3,7 điểm), vector FastText (+0,2) và lịch learning rate (+0,2). Nhãn phụ, pretrain và tăng cường dữ liệu bị loại ([báo cáo v3](reports/training_evaluation_v3.md)).

Vòng hai áp dụng công thức đó cho chín loại:

| Thí nghiệm | F1 validation | Quyết định |
|---|---:|---|
| N1: chín loại, 10.000 bước | 97,89% | mốc |
| N2: thêm nhãn phụ cho ngày thường và các mã khác | 97,75% | bỏ |
| N3: 20.000 bước | **98,26%** | giữ |

## 5. Hệ thống

Văn bản gốc → chuẩn hóa NFC → model NER → luật bổ sung → sửa ranh giới → xử lý chồng lấn → người dùng rà soát → che và xuất.

- **Hai chế độ.** *Balanced* là mặc định. *Catch more* bật thêm luật để bớt sót.
- **Cảnh báo ngôn ngữ.** Model chỉ đọc tiếng Anh. Khi có đoạn bằng ngôn ngữ khác, ứng dụng cảnh báo để người dùng không hiểu nhầm "không tìm thấy" là an toàn. Trên 3.000 văn bản tiếng Anh, không có lần báo nhầm nào.
- **Tài liệu.** Đọc TXT, DOCX, PDF và PDF scan (OCR). Xuất TXT, DOCX giữ định dạng, hoặc PDF dạng ảnh để không còn lớp chữ ẩn.
- **Ba cách che.** Nhãn thay thế, che một phần, giá trị giả. Cùng một giá trị luôn nhận cùng một nhãn.
- **Riêng tư.** Nội dung chỉ nằm trong bộ nhớ, không lưu, không ghi log, không gọi dịch vụ ngoài.

Chi tiết: [kiến trúc](architecture.md), [API](api.md), [hướng dẫn sử dụng](user_guide.md).

## 6. Kết quả

Hệ thống được khóa bằng một commit trước khi chấm. Tập kiểm tra chấm đúng một lần.

| Chế độ | Precision | Recall | F1 | CI 95% F1 | Chưa che hết |
|---|---:|---:|---:|---:|---:|
| Balanced | 98,00% | 97,67% | **97,83%** | 97,44–98,20% | 154/8.459 |
| Catch more | 97,53% | 98,06% | 97,80% | 97,36–98,19% | 120/8.459 |

| Loại (Balanced) | Số lượng | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Tên người | 2.915 | 97,82% | 96,88% | 97,35% |
| Email | 1.626 | 99,45% | 99,26% | 99,35% |
| Số điện thoại | 911 | 98,48% | 99,34% | 98,91% |
| Địa chỉ | 716 | 97,04% | 96,09% | 96,56% |
| Ngày sinh | 580 | 97,96% | 99,48% | 98,72% |
| Mã định danh | 282 | 92,54% | 96,81% | 94,63% |
| Thẻ tín dụng | 392 | 98,98% | 98,72% | 98,85% |
| Tài khoản ngân hàng | 784 | 97,67% | 96,43% | 97,05% |
| Địa chỉ IP | 253 | 97,54% | 94,07% | 95,77% |

**So với model ba loại (v3)** trên cùng 3.000 văn bản: F1 của tên, email và số điện thoại là 98,20% và 98,21%, chênh +0,01 điểm (CI 95% −0,18 đến +0,20). Thêm sáu loại mới không làm giảm chất lượng của ba loại cũ.

**Phân tích lỗi.** Tên người có nhiều lỗi nhất về số lượng: 91 lần sót và 63 lần nhầm. Mã định danh có F1 thấp nhất. Trên validation, 15 trong 23 trường hợp nhận nhầm của loại này là SSN mà dataset không gắn nhãn.

**Tốc độ (p95), đo trên máy Linux 2 nhân chỉ dùng CPU:** 14 ms cho 1.000 ký tự và 40 ms cho 3.000 ký tự. Chưa đo lại trên laptop trình diễn.

## 7. Kiểm thử

Bộ kiểm thử gồm test backend, trong đó có model thật chạy trên tệp mẫu, test giao diện, và 18 kịch bản đầu cuối gồm kiểm tra khả năng tiếp cận. CI chạy trên Windows và Ubuntu, và chặn khi báo cáo đánh giá không khớp với code hoặc khi F1 trên holdout v3 giảm quá 0,5 điểm.

## 8. Giới hạn và hướng phát triển

- Dữ liệu là tổng hợp từ một nguồn; chưa có số liệu trên văn bản thật.
- Chỉ hỗ trợ tiếng Anh. Tên thuộc nguồn gốc ít có trong dữ liệu, trong đó có một số tên Việt, dễ bị sót hơn.
- Không nhận diện mật khẩu, mã OTP, tên đăng nhập và thông tin nằm trong ảnh.
- Mỗi cấu hình chỉ chạy hai seed.

Hướng phát triển: đánh giá trên văn bản thật đã được cho phép sử dụng, và bổ sung dữ liệu tên đa dạng hơn.

## 9. Lịch sử phiên bản

| Phiên bản | Nội dung |
|---|---|
| v3 | Model tiếng Anh ba loại, holdout khóa trước, F1 98,64% |
| v4 – v4.2 | Thêm tiếng Việt bằng quy tắc, đọc và xuất tài liệu, OCR. Lưu ở tag `v4.2.1-bilingual` |
| v5.0 | Chỉ tiếng Anh, giao diện mới, hai chế độ, cảnh báo ngôn ngữ |
| v5.1 | Model chín loại, F1 97,83% trên tập kiểm tra mới |

Cài đặt và chạy: [README](README.md). Train lại: [development](development.md).
