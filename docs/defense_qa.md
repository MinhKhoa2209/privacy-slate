# Câu hỏi bảo vệ Privacy Slate

## Vì sao dùng NER?

App cần biết chính xác đoạn ký tự nào là tên, email hoặc số điện thoại. NER trả vị trí và loại của từng thực thể. Document classification chỉ trả nhãn cho cả văn bản, chưa đủ để thay đúng từng vùng. Topic modeling tìm các chủ đề chung, cũng không giải quyết trực tiếp yêu cầu này.

## Đây là supervised hay unsupervised learning?

NER của nhóm là supervised learning. Input là văn bản, target là các span có nhãn PERSON/EMAIL/PHONE. Model học từ train; validation chọn checkpoint; test đo kết quả sau khi đã chọn model. Các quy tắc regex được viết bằng pattern, không học trọng số từ dữ liệu.

## Nhóm đã tự train những gì?

Nhóm khởi tạo `spacy.blank('en')`, thêm NER ba nhãn và train cả embedding/tok2vec lẫn NER từ đầu. Kiến trúc dùng HashEmbedCNN và transition-based NER. Không dùng pretrained weights. Training trên GPU chạy 12 epoch; chọn epoch 7 bằng validation exact micro F1 93,97%.

## Dataset ở đâu, có bao nhiêu mẫu?

NVIDIA Nemotron-PII trên Hugging Face, card công bố CC BY 4.0. Đây là văn bản tiếng Anh synthetic. Parquet tại revision đã pin có 100.000 train và 100.000 test, khác mô tả 100.000 total trong card. Sau audit/dedup, nhóm chọn 6.000 train, 1.000 validation và 1.000 test. Dataset card, URL, revision, checksum và UID từng tập đã lưu.

## Tiền xử lý thế nào? Vì sao không lowercase hoặc xóa số?

Nhóm kiểm tra text, parse spans an toàn, kiểm tra offset/substring, mapping nhãn, loại bản lỗi/trùng và strict-align với tokenizer. `first_name/last_name` liền nhau bằng whitespace được ghép PERSON. Email/phone dùng nhãn nguồn tương ứng. Lowercase hay xóa số trước inference sẽ thay văn bản, có thể mất thông tin và làm sai offset. Casefold/gộp whitespace chỉ dùng để dedup và đối chiếu placeholder, không sửa input gốc.

## Có tránh data leakage hoàn toàn không?

Đã dedup theo UID và hash văn bản chuẩn hóa case/whitespace, kiểm tra nhóm không giao nhau giữa các split. Train/validation xuất phát từ official train; test giữ nguồn official test. Nhóm chưa loại mọi near-duplicate theo template/persona, nên không tuyên bố loại hết leakage. Kết quả hiện tại cũng chỉ có một seed.

## Vì sao GPU train được nhưng demo bằng CPU?

Training cần nhiều lần cập nhật trọng số; GPU giúp xử lý batch. Demo chỉ chạy inference trên một đoạn text, nên CPU thuận tiện hơn. Cùng checkpoint đã cho kết quả span giống nhau trên 1.000 validation và 4 ví dụ demo, với backend NumPy/CuPy tương ứng. Đây là kết quả trên môi trường đã kiểm tra, không cam kết mọi GPU cho floating-point giống hệt nhau.

## TP, FP, FN và exact F1 được tính thế nào?

TP phải đúng cả start, end và label. Dự đoán thừa/sai là FP; gold không được khớp là FN. Sai boundary thường tạo một FP và một FN. Ví dụ gold chỉ có `Smith`, model trả `Dr. Smith` thì không đạt exact match dù vùng gold có thể đã được che. Precision = TP/(TP+FP), Recall = TP/(TP+FN). Báo theo nhãn và micro tổng; mẫu số bằng 0 ghi N/A.

## Kết quả chính là gì?

Trên 1.000 holdout mới v2: NER F1 93,66%, hybrid 94,07%, regex 51,02%. Regex không phát hiện PERSON nhưng PERSON vẫn nằm trong mẫu số tổng. Các metric đo trước khi người dùng sửa checkbox. Không dùng kết quả sau chỉnh tay để báo điểm model.

## Vì sao v1 thấp, và v2 cải thiện thế nào?

Bản v1 thêm PHONE regex quá rộng, dẫn tới nhận dư như IP hoặc mã số. Nhóm định nghĩa năm policy và chọn bằng validation: phone_context đạt F1 94,44%, cao hơn legacy 83,98% và NER-only 93,97%. V2 lọc EMAIL sai định dạng, kiểm tra kiểu PHONE và chỉ thêm PHONE rule khi có cue phù hợp.

Trên holdout mới 1.000 document, cùng dữ liệu cho v1 và v2: F1 tăng 87,26% → 94,07%, FP giảm 356 → 60; Recall giảm 92,87% → 91,80%. Vì vậy không nói v2 tốt hơn theo mọi tiêu chí. Kết quả v1 cũ và v2 không được so khi khác cohort. Protocol/hashes được lưu để tránh dùng test đã xem như test độc lập mới.

## Nếu muốn cải thiện thì làm gì?

Phân tích lỗi trên development/validation, kiểm tra ngữ cảnh và kiểu số trong PHONE, xem các dự đoán EMAIL sai định dạng và dữ liệu PERSON còn yếu. Chốt rule/model mới trước khi đo trên một tập test mới chưa dùng để định hướng thay đổi. Nguồn processed còn dữ liệu để chuẩn bị holdout mới; phải tiếp tục kiểm tra trùng và provenance.

## Vì sao emoji dễ làm highlight lệch?

Python đếm Unicode code point; JavaScript string dùng UTF-16 code unit. Một emoji có thể chiếm hai code unit. Frontend tạo bảng chuyển offset trước khi slice và highlight. Đã kiểm tra emoji, ký tự ngoài BMP, dấu kết hợp và CRLF. Không dùng offset cũ sau khi input thay đổi.

## Cùng tên có nghĩa cùng người không?

Không đủ căn cứ để xác định danh tính chỉ từ chuỗi tên. App dùng placeholder nhất quán cho cùng chuỗi đã chuẩn hóa trong một tài liệu. `Alice` và `Alice Smith` không tự nối thành một người. Hai người cùng tên cũng có thể bị nhóm chung. Đây không phải coreference resolution.

## App lưu nội dung ở đâu?

Trong memory của phiên frontend và trong thời gian xử lý request tại backend local. Không có database, lịch sử, localStorage hay sessionStorage. Copy chỉ đưa output vào clipboard; TXT chỉ chứa output. Reset xóa trạng thái app, không hứa xóa clipboard hoặc ghi đè an toàn mọi vùng nhớ của hệ điều hành.

## Đã che xong thì còn nguy cơ gì?

Model có thể bỏ sót hoặc nhận nhầm. Phạm vi chỉ có PERSON/EMAIL/PHONE; địa chỉ, tài khoản, mật khẩu và các loại khác có thể vẫn còn. Ngữ cảnh cũng có thể nhận diện một người. App hỗ trợ người dùng rà soát trước khi chia sẻ, không chứng nhận ẩn danh hoàn chỉnh.

## Có dùng offline được không? Nếu đưa lên server thì sao?

Bản production phục vụ frontend build, model và báo cáo bằng một Python server local; sau cài dependency không cần Node hoặc tải model lúc demo. Đã kiểm chứng khi chặn kết nối ngoài loopback ở worker và browser, không thay đổi adapter mạng của Windows. Nếu public deploy, text sẽ được gửi tới máy chạy backend; không được giữ nguyên lời mô tả local nếu kiến trúc đã đổi. Public hosting, tài khoản và multi-user nằm ngoài MVP.
