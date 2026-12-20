# Privacy Slate — Báo cáo đồ án NLP

Cập nhật: 20/12/2026. Model: `ner-745f3e7a2fae` (v3). Phạm vi: web app chạy cục bộ, giao diện tiếng Việt, xử lý văn bản tiếng Anh cho ba loại thông tin PERSON, EMAIL, PHONE.

## 1. Bài toán và đầu ra

Trước khi chia sẻ một đoạn văn bản (ví dụ dán vào công cụ AI hoặc gửi cho người khác), người dùng cần rà soát thông tin cá nhân trong đó. Privacy Slate phát hiện tên người, email và số điện thoại, cho người dùng chọn từng lần xuất hiện cần che, rồi thay bằng placeholder như `[PERSON_1]`, bản che một phần hoặc giá trị giả. Đầu ra là văn bản để sao chép hoặc tải TXT.

Về NLP, đây là bài toán **nhận dạng thực thể có tên (NER) ở mức span ký tự**: với mỗi thực thể, hệ thống trả về vị trí bắt đầu, vị trí kết thúc và nhãn. Văn bản gốc được giữ nguyên để offset chính xác và mọi phần không được chọn không bị thay đổi. Hệ thống không giải quyết đồng tham chiếu, không phục hồi danh tính và không phát hiện toàn bộ các loại PII/PHI.

## 2. Kiến thức NLP được áp dụng

| Kiến thức | Áp dụng trong sản phẩm |
|---|---|
| Tokenization và căn chỉnh span | Tokenizer luật của spaCy cho tiếng Anh; span ký tự được căn sang token ở chế độ strict, document không căn được bị loại |
| Gán nhãn chuỗi | Sơ đồ BILUO cho ba nhãn; giải mã bằng mô hình transition-based |
| Biểu diễn từ | Word vectors FastText tự train (subword 3–5 ký tự) kết hợp hash embedding từ NORM, PREFIX, SUFFIX, SHAPE |
| Mô hình ngữ cảnh | Encoder CNN Maxout 4 lớp trên chuỗi token |
| Học có giám sát | Train NER từ đầu trên văn bản có span và nhãn; chọn cấu hình trên validation |
| Luật và biểu thức chính quy | Regex EMAIL/PHONE có kiểm tra ngữ cảnh, bắt tên theo nhãn trường, lan truyền tên, denylist; dùng cho các mức độ nhạy |
| Chống rò rỉ dữ liệu | Chia theo UID và nhóm văn bản; phát hiện văn bản gần trùng bằng MinHash LSH |
| Đánh giá | Precision/Recall/F1 theo exact span, overlap F1, F2; bootstrap CI và paired bootstrap; phân tích lỗi và lát cắt |

Không dùng phân loại văn bản hay mô hình chủ đề, vì đầu ra cần vị trí cụ thể để thay thế chứ không phải một nhãn cho cả văn bản. Không dùng trọng số pretrained bên ngoài: mọi tham số, kể cả word vectors, được học từ dữ liệu của dự án.

## 3. Dataset và chuẩn bị dữ liệu

Nguồn dữ liệu là [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), văn bản tiếng Anh synthetic có annotation ở mức span, giấy phép CC BY 4.0. Revision được pin và hai file Parquet (official train và official test, mỗi file 100.000 bản ghi) được kiểm tra SHA-256. Mỗi UID có hai biến thể văn bản theo locale (us/intl) cho cùng một kịch bản.

**Quy ước nhãn v3** (chốt ngày 18/12/2026, trước khi tạo holdout; bằng chứng chỉ lấy từ official train):

- `first_name`, `last_name` → PERSON (gộp các phần tên liền nhau chỉ ngăn bởi khoảng trắng); `email` → EMAIL; `phone_number` và `fax_number` → PHONE. Trong official train, cả 7.357 span fax đều có định dạng giống số điện thoại, và về mặt riêng tư fax cũng là số liên lạc cần che.
- Danh xưng ("Dr.", "Mr.") không thuộc PERSON, theo chính quy ước của dữ liệu gốc (73/75 trường hợp danh xưng nằm ngoài span tên).
- Bản ghi có span chính không hợp lệ hoặc chồng lấn bị loại toàn bộ.

**Chia tập** (UID-disjoint, group-disjoint, MinHash LSH với shingle 5 từ, 128 hoán vị, ngưỡng Jaccard 0,8):

| Tập | Nguồn | Document | Ghi chú |
|---|---|---:|---|
| Train | Official train | 93.248 | Cả hai biến thể của 46.877 UID |
| Validation | Official train | 3.000 | Mỗi UID một biến thể, biến thể còn lại bị bỏ |
| Holdout v3 | Official test | 3.000 | Mỗi UID một document; 5.433 entity gold |

Từ 100.000 bản ghi official train: 494 bị loại vì span chính không hợp lệ, 296 vì không căn được với tokenizer, 2.962 là biến thể anh em của UID validation. Trên train/validation có làm sạch nhẹ: bỏ 276 EMAIL không có `@`, 2 PHONE dưới 7 chữ số, cắt danh xưng ở 20 span PERSON. Gold của holdout được giữ nguyên, không làm sạch.

Holdout v3 loại mọi UID và nhóm văn bản đã xuất hiện ở official train, test v1 và holdout v2. Holdout có 2.939 PERSON, 1.581 EMAIL, 913 PHONE (trong đó 199 span fax); 819 document không có thực thể nào. Nguồn, giấy phép và thống kê audit dữ liệu gốc: [dataset card](reports/dataset_card.md).

## 4. Huấn luyện model

Model khởi tạo từ `spacy.blank('en')` với pipeline `tok2vec` + `ner`, không tải trọng số ngoài.

- **Word vectors:** FastText CBOW 128 chiều, cửa sổ 5, subword 3–5 ký tự, 5 epoch, train trên văn bản tập train (từ điển 104.389 từ, xuất 100.000 vector).
- **Kiến trúc:** MultiHashEmbed (độ rộng 96) ghép static vectors → MaxoutWindowEncoder 4 lớp → TransitionBasedParser (hidden 64).
- **Tối ưu:** Adam (L2 0,01, grad clip 1,0), learning rate warmup 500 bước rồi giảm tuyến tính từ 0,001 trong 10.000 bước; dropout 0,2; batch theo số từ tăng dần 1.000 → 4.000; đánh giá mỗi 1.000 bước, dừng sớm nếu 3.000 bước không cải thiện.
- **Phần cứng:** GPU NVIDIA RTX 3050 Laptop 4 GB. Run được chọn mất khoảng 43 phút; toàn bộ 15 run thí nghiệm khoảng 10,9 giờ GPU.

**Thí nghiệm trên validation** (F1 NER-only, trung bình 2 seed; quy tắc chọn khai báo trước: giữ thành phần nếu F1 tăng ≥ 0,1 điểm và Recall không giảm quá 0,1 điểm):

| Thí nghiệm | F1 | Kết luận |
|---|---:|---|
| E0 — công thức v2, 6.000 document | 94,73% | Mốc so sánh |
| E1 — dữ liệu đầy đủ | 98,13% | Cải thiện lớn nhất |
| E2 — thêm nhãn phụ LOC/ORG | 98,03% | Bỏ |
| E3 — word vectors tự train | 98,35% | Giữ (+0,22) |
| E4 — pretrain tok2vec | 98,17% | Bỏ |
| E6 — lịch warmup + giảm tuyến tính | 98,56% | Giữ (+0,22) |
| E7 — tăng cường dữ liệu | 98,56% | Bỏ (không tăng F1) |

Do hạn chót, kế hoạch được rút gọn từ 3 xuống 2 seed và bỏ hai thí nghiệm. Điều chỉnh này được ghi vào quy tắc chọn trước khi có kết quả E1 nào. Checkpoint được đưa vào app là E6, seed 43, với validation F1 98,58%.

Hậu xử lý cũng được chọn trên validation. Với model mạnh này, thêm luật/regex vào chế độ mặc định làm giảm F1 validation, nên chế độ *Cân bằng* dùng NER thuần; các luật vẫn có trong hai chế độ còn lại.

## 5. Pipeline phục vụ

Văn bản gốc → NER → luật theo mức độ nhạy → giải quyết chồng lấn → metadata và highlight → người dùng chọn → render trên văn bản gốc.

| Mức độ nhạy | Thành phần |
|---|---|
| Ưu tiên che đủ | NER + regex EMAIL + luật PHONE + bắt tên theo nhãn trường + lan truyền tên |
| Cân bằng (mặc định) | NER thuần, cấu hình chọn trên validation |
| Ưu tiên chính xác | NER + denylist từ viết hoa không phải tên (rút từ tập train) |

Resolver ưu tiên EMAIL > PHONE > PERSON, ưu tiên span dài hơn trong cùng nhãn. Offset dùng Unicode code point, nửa mở `[start, end)`; frontend chuyển sang UTF-16 trước khi cắt chuỗi. Không lowercase, không chuẩn hóa Unicode trước inference.

Placeholder được gán trước thao tác chọn; cùng giá trị chuẩn hóa nhận cùng placeholder trong một văn bản, và số thứ tự tránh trùng với placeholder có sẵn. Điều này không xác nhận hai lần xuất hiện là cùng một người. Ba kiểu che: placeholder, che một phần (`j***@gmail.com`, giữ 4 số cuối) và giá trị giả nhất quán.

Backend render không lưu trạng thái: kiểm tra hash văn bản, ID, nhãn, biên và lựa chọn. Sửa input làm kết quả cũ hết hiệu lực. API nạp checkpoint một lần, kiểm tra manifest và checksum, chạy trên CPU; không có model hợp lệ thì trả 503. API không trả confidence, vì xác suất từ beam search trên model train greedy đã được kiểm chứng là không đáng tin.

## 6. Đánh giá chất lượng

**Giao thức:** holdout v3 được khóa bằng manifest và commit lúc 18/12/2026, trước thí nghiệm đầu tiên. Mọi lựa chọn chỉ dựa trên validation. Holdout được chấm đúng một lần sau khi đóng băng model, luật và hậu xử lý; script từ chối chấm lại nếu hệ thống đã thay đổi. Exact match yêu cầu đúng cả vị trí bắt đầu, kết thúc và nhãn.

| Hệ thống (holdout v3) | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|
| **v3, Cân bằng** | 98,75% | 98,53% | **98,64%** | 98,31–98,94% |
| v3, Ưu tiên chính xác | 98,85% | 98,45% | 98,65% | 98,33–98,96% |
| v3, Ưu tiên che đủ | 96,61% | 99,04% | 97,81% | 97,34–98,21% |
| E0 (công thức v2 train lại) | 97,56% | 89,09% | 93,13% | 92,35–93,82% |
| v2 đã phát hành | 95,09% | 88,72% | 91,79% | 91,01–92,57% |
| Chỉ regex | 99,70% | 37,27% | 54,26% | 52,65–55,62% |

So sánh cặp bằng paired bootstrap trên cùng document: v3 hơn v2 **+6,84 điểm F1** (CI 95% +6,14 đến +7,55) và hơn E0 +5,51 điểm (CI +4,81 đến +6,24). Phần lớn cải thiện đến từ việc dùng toàn bộ dữ liệu train sạch; vectors và lịch learning rate đóng góp thêm khoảng 0,4 điểm trên validation.

| Nhãn (v3, Cân bằng) | Precision | Recall | F1 | FP | FN |
|---|---:|---:|---:|---:|---:|
| PERSON | 97,99% | 97,72% | 97,85% | 59 | 67 |
| EMAIL | 99,81% | 99,37% | 99,59% | 3 | 10 |
| PHONE | 99,34% | 99,67% | 99,51% | 6 | 3 |

**Mức độ che thực tế:** 77/5.433 entity gold (1,42%) chưa được che đủ ký tự (64 PERSON, 10 EMAIL, 3 PHONE), nằm trong 59 document. Con số này ở v2 là 590. Chế độ *Ưu tiên che đủ* giảm xuống 46 entity, đổi lại số vùng nhận nhầm tăng từ 61 lên 172.

**Theo lát cắt:** văn bản dài từ 3.000 ký tự có F1 thấp nhất (96,61%, chỉ 121 entity); văn bản có cấu trúc 98,28%, văn bản tự do 99,04%.

**Phân tích lỗi:** lỗi còn lại tập trung ở PERSON. So khớp theo overlap cho thấy chỉ khoảng 6 lỗi là lệch biên; phần lớn là tên bị bỏ sót hoàn toàn (khoảng 61/67 FN) hoặc vùng bị nhận nhầm là tên (khoảng 53/59 FP).

Validation và holdout không so trực tiếp được với nhau: official test có mật độ PERSON cao hơn official train (khoảng 0,98 so với 0,65 mỗi document). Chi tiết: [báo cáo đánh giá v3](reports/training_evaluation_v3.md), [model card](reports/model_card.md).

## 7. Giao diện, quyền riêng tư và kiểm thử

Workspace cho phép dán văn bản, chọn ví dụ hoặc nhập TXT; chọn mức độ nhạy; xem highlight theo nhãn; chọn hoặc bỏ chọn theo nhóm hay từng lần xuất hiện; tự đánh dấu vùng bị bỏ sót; xóa vùng nhận nhầm; chọn kiểu che; sao chép hoặc tải TXT. App cảnh báo khi văn bản có vẻ không phải tiếng Anh. Trang Đánh giá hiển thị kết quả thí nghiệm, learning curve và kết quả holdout kèm CI. Giao diện hỗ trợ bàn phím (Ctrl+Enter để phát hiện), skip link và thông báo aria-live.

Không có database, analytics, localStorage/sessionStorage hay gọi AI bên ngoài. Văn bản không được ghi vào log lỗi; response đặt no-store. Nội dung chỉ nằm trong bộ nhớ của trang; nút Xóa xóa trạng thái app. Clipboard và bộ nhớ hệ điều hành không được hứa xóa an toàn.

Kiểm thử gồm: backend (resolver, mapping, pseudonymizer, API, Unicode/CRLF, quy ước nhãn v3, tính tách biệt của holdout), unit test frontend và E2E trên trình duyệt thật. Bản kiểm chứng cuối ([final_verification.json](../reports/v3/final_verification.json)) đạt 12/12 mục, gồm holdout khóa trước thí nghiệm, model tự train, policy chọn trên validation, holdout chấm một lần, toàn bộ test và độ trễ. CI chạy test và quality gate trên Windows và Ubuntu cho mỗi push.

## 8. Hiệu năng

Độ trễ qua loopback HTTP, một client, 30 request mỗi ô sau 3 lần warm-up, trên CPU x86_64:

| Kích thước | p95 (3 mức độ nhạy) | Ngân sách p95 |
|---|---:|---:|
| 1.000 ký tự | 11,1–13,1 ms | 150 ms |
| 3.000 ký tự | 27,2–29,6 ms | 300 ms |

Văn bản đo là synthetic lặp lại, chưa đại diện cho tải đồng thời. Số liệu từng lần đo: [latency.json](../reports/v3/latency.json). Bản production dùng FastAPI phục vụ luôn bản build React, chạy trên CPU, không cần Internet sau khi cài dependency.

## 9. Bàn giao và tái lập

Repo chứa source, checkpoint đang phục vụ, checkpoint v2 để so sánh, cấu hình, manifest dữ liệu và kết quả từng thí nghiệm. Dataset gốc, virtualenv, node_modules và trọng số của các run thí nghiệm không được đưa lên Git; dữ liệu được tải và tạo lại bằng script với SHA-256 đã pin. Checkpoint đã được làm sạch 2 chuỗi giống API key mẫu (từ văn bản synthetic) trong bộ từ vựng; dự đoán trên validation và holdout được kiểm chứng giống hệt trước và sau.

Cách cài đặt và chạy: [README](README.md). Các bước huấn luyện lại: [quy trình huấn luyện v3](training_v3.md).

## 10. Giới hạn và hướng phát triển

- Dữ liệu synthetic từ một nguồn: kết quả chưa chứng minh được khả năng tổng quát sang văn bản thật.
- Chỉ tiếng Anh và ba nhãn. Địa chỉ, số tài khoản, mật khẩu và thông tin nhận dạng qua ngữ cảnh không được che.
- Chỉ 2 seed, nên độ lệch chuẩn giữa các seed chỉ mang tính tham khảo.
- PERSON vẫn là nguồn lỗi chính (bỏ sót và nhận nhầm tên), và F1 giảm ở văn bản dài.
- Không có điểm tin cậy cho từng dự đoán.

Hướng phát triển: đánh giá trên văn bản thật có gán nhãn, mở rộng nhãn (địa chỉ, số tài khoản), hỗ trợ tiếng Việt, xử lý nhiều văn bản cùng lúc, và hiệu chỉnh xác suất để có điểm tin cậy đáng tin. Mọi cải tiến tiếp theo cần một holdout mới, vì holdout v3 đã được dùng. Người dùng vẫn cần tự rà soát kết quả trước khi chia sẻ.
