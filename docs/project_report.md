# Privacy Slate — Báo cáo đồ án NLP

Cập nhật: 22/12/2026. Engine v4.2 (`privacy-slate-rules-v4.2`), model tiếng Anh `ner-745f3e7a2fae` (v3). Phạm vi: web app chạy cục bộ, giao diện tiếng Việt, xử lý văn bản và tài liệu (TXT, DOCX, PDF, PDF scan qua OCR tùy chọn) tiếng Anh và tiếng Việt cho 8 loại thông tin, xuất lại DOCX/PDF đã che. Các mục 1–9 mô tả lớp tiếng Anh (v3); mục 10 mô tả v4, mục 11 mô tả v4.1, mục 12 mô tả v4.2.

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
| Che đủ nhất | NER + regex EMAIL + luật PHONE + bắt tên theo nhãn trường + lan truyền tên |
| Cân bằng (mặc định) | NER thuần, cấu hình chọn trên validation |
| Ít nhầm nhất | NER + denylist từ viết hoa không phải tên (rút từ tập train) |

Resolver ưu tiên EMAIL > PHONE > PERSON, ưu tiên span dài hơn trong cùng nhãn. Offset dùng Unicode code point, nửa mở `[start, end)`; frontend chuyển sang UTF-16 trước khi cắt chuỗi. Không lowercase, không chuẩn hóa Unicode trước inference.

Placeholder được gán trước thao tác chọn; cùng giá trị chuẩn hóa nhận cùng placeholder trong một văn bản, và số thứ tự tránh trùng với placeholder có sẵn. Điều này không xác nhận hai lần xuất hiện là cùng một người. Ba kiểu che: placeholder, che một phần (`j***@gmail.com`, giữ 4 số cuối) và giá trị giả nhất quán.

Backend render không lưu trạng thái: kiểm tra hash văn bản, ID, nhãn, biên và lựa chọn. Sửa input làm kết quả cũ hết hiệu lực. API nạp checkpoint một lần, kiểm tra manifest và checksum, chạy trên CPU; không có model hợp lệ thì trả 503. API không trả confidence, vì xác suất từ beam search trên model train greedy đã được kiểm chứng là không đáng tin.

## 6. Đánh giá chất lượng

**Giao thức:** holdout v3 được khóa bằng manifest và commit lúc 18/12/2026, trước thí nghiệm đầu tiên. Mọi lựa chọn chỉ dựa trên validation. Holdout được chấm đúng một lần sau khi đóng băng model, luật và hậu xử lý; script từ chối chấm lại nếu hệ thống đã thay đổi. Exact match yêu cầu đúng cả vị trí bắt đầu, kết thúc và nhãn.

| Hệ thống (holdout v3) | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|
| **v3, Cân bằng** | 98,75% | 98,53% | **98,64%** | 98,31–98,94% |
| v3, Ít nhầm nhất | 98,85% | 98,45% | 98,65% | 98,33–98,96% |
| v3, Che đủ nhất | 96,61% | 99,04% | 97,81% | 97,34–98,21% |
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

Giao diện v4 theo hướng "bàn rà soát": văn bản gốc và danh sách vùng nằm cạnh nhau, đồng bộ hai chiều; tab *Đã che* hiện bản kết quả trong cùng khung. Người dùng dán văn bản hoặc tải tệp, kiểm tra bản trích xuất, chọn độ nhạy, rà từng vùng (phím J/K, Space, Delete, M), chọn cách che rồi sao chép hoặc tải `.txt`. Màu thực thể luôn đi kèm tên loại. Trang Đánh giá chỉ hiện số liệu khi báo cáo khớp engine đang chạy.

Không có database, analytics, localStorage/sessionStorage hay gọi AI bên ngoài; font được đóng gói cục bộ. Văn bản và tệp chỉ nằm trong bộ nhớ; tệp tải lên được đọc trong RAM, không ghi tệp tạm. Lỗi không lặp lại nội dung; response đặt no-store. Nút *Xóa phiên* xóa trạng thái của trang; clipboard và bộ nhớ hệ điều hành không được hứa xóa an toàn.

Kiểm thử: 101 test backend (resolver, mapping, pseudonymizer, API, Unicode/NFD/CRLF, quy tắc tiếng Việt, trích xuất tài liệu, tính tách biệt của holdout, nguồn báo cáo), 10 unit test frontend và 5 kịch bản E2E với model thật (tiếng Việt, tiếng Anh, DOCX/PDF, trang Đánh giá). CI chạy test, kiểm tra manifest các tập đánh giá và quality gate trên Windows và Ubuntu.

## 8. Hiệu năng

Độ trễ qua loopback HTTP, một client, 30 request mỗi ô sau 3 lần warm-up, trên CPU x86_64:

| Kích thước | p95 (3 mức độ nhạy) | Ngân sách p95 |
|---|---:|---:|
| 1.000 ký tự | 11,1–13,1 ms | 150 ms |
| 3.000 ký tự | 27,2–29,6 ms | 300 ms |

Văn bản đo là synthetic lặp lại, chưa đại diện cho tải đồng thời. Với engine v4 (thêm chuẩn hóa NFC, định tuyến ngôn ngữ và quy tắc tiếng Việt), đo trên máy ảo 2 vCPU: p95 16 ms (tiếng Anh) và 21 ms (tiếng Việt) với 1.000 ký tự; 29 ms và 46 ms với 3.000 ký tự; 0,3–0,6 giây với 50.000 ký tự. Máy demo có thể khác. Số liệu từng lần đo: [latency.json](../reports/v3/latency.json). Bản production dùng FastAPI phục vụ luôn bản build React, chạy trên CPU, không cần Internet sau khi cài dependency.

## 9. Bàn giao và tái lập

Repo chứa source, checkpoint đang phục vụ, checkpoint v2 để so sánh, cấu hình, manifest dữ liệu và kết quả từng thí nghiệm. Dataset gốc, virtualenv, node_modules và trọng số của các run thí nghiệm không được đưa lên Git; dữ liệu được tải và tạo lại bằng script với SHA-256 đã pin. Checkpoint đã được làm sạch 2 chuỗi giống API key mẫu (từ văn bản synthetic) trong bộ từ vựng; dự đoán trên validation và holdout được kiểm chứng giống hệt trước và sau.

Cách cài đặt và chạy: [README](README.md). Các bước huấn luyện lại: [quy trình huấn luyện v3](training_v3.md).

## 10. Bổ sung v4: tiếng Việt, tài liệu tải lên, giao diện mới

**Tiếng Việt.** Model tiếng Anh không nhận được tên người Việt nào trong thử nghiệm ban đầu, và đọc chữ viết hoa tiếng Việt ("Trụ sở", "Sinh viên") thành tên. v4 thêm:

- Chuẩn hóa NFC trên bản sao kèm ánh xạ offset, để văn bản gõ dạng tổ hợp (NFD) vẫn được nhận và che đúng chỗ.
- Định tuyến ngôn ngữ theo đoạn (`vi`, `en`, `mixed`). Trong đoạn tiếng Việt bỏ span PERSON của model tiếng Anh; trong đoạn trộn chỉ giữ tên không có chữ cái tiếng Việt.
- Quy tắc tiếng Việt (`backend/app/nlp/rules_vi.py`): tên theo họ phổ biến, nhãn trường, danh xưng, câu tự giới thiệu, tên viết hoa toàn bộ, tên không dấu với họ đặc trưng; loại trừ tên đường, trường, công ty, địa danh. Số điện thoại theo đầu số Việt Nam hợp lệ hoặc từ gợi ý. CCCD/CMND (kiểm tra mã tỉnh), mã số thuế, hộ chiếu, số tài khoản chỉ khi có nhãn trường; một dãy số đứng riêng không bị báo.
- Sửa ranh giới khi tokenizer tiếng Anh gộp nhãn trường vào giá trị (`email:a@b.vn`).

**Dữ liệu đánh giá tiếng Việt.** Chưa có bộ dữ liệu PII tiếng Việt công khai phù hợp với giấy phép và ràng buộc tự train, nên Claude soạn và gán nhãn thủ công ba tập (tên và số đều giả): dev 40 văn bản (chỉ dùng để phát triển quy tắc), test tiếng Việt 127 văn bản (165 thực thể) và test trộn 40 văn bản (71 thực thể). Manifest được khóa trước khi chấm. Hạn chế: tập nhỏ, cùng tác giả với quy tắc, nên kết quả có thể lạc quan.

**Model tiếng Việt thử nghiệm.** Một model PERSON nhỏ (spaCy `xx`, CNN + transition-based, không vectors) được train từ đầu trên 21.600 văn bản tổng hợp từ danh sách họ, tên đệm, tên và mẫu câu. F1 trên tập tổng hợp đạt 99,95% nhưng trên tập dev viết tay chỉ 85,7% (so với 96,6% của quy tắc), do sai ranh giới ("Đức theo", "Hà (") và nhận nhầm. Theo quy tắc khai báo trước, model không được dùng ([kết quả](../reports/vi/model_experiment.json)). Nguyên nhân có thể là mẫu câu tổng hợp quá đều.

**Kết quả v4 (Cân bằng):**

| Tập | Precision | Recall | F1 | CI 95% F1 | Chưa che hết |
|---|---:|---:|---:|---:|---:|
| Tiếng Anh · holdout v3 (kiểm tra hồi quy) | 98,69% | 98,53% | 98,61% | 98,30–98,89% | 77/5.433 |
| Tiếng Việt | 96,75% | 90,30% | 93,42% | 90,13–96,32% | 14/165 |
| Trộn Việt – Anh | 98,08% | 71,83% | 82,93% | 74,22–90,23% | 20/71 |

Trên tập tiếng Việt: tên người F1 93,5%, số điện thoại 88,5%, email 96,6%, CCCD/CMND, mã số thuế và hộ chiếu 100%, số tài khoản 92,3%. Trên tập trộn, recall tên người chỉ 59%: tên tiếng Anh trong đoạn tiếng Việt bị bỏ (do quyết định bỏ PERSON của model tiếng Anh ở đoạn tiếng Việt) và tên không dấu trong đoạn được nhận là tiếng Anh không đi qua quy tắc tiếng Việt. Lớp tiếng Anh giảm 0,03 điểm F1 so với v3 trên cùng holdout, trong khoảng tin cậy; trên validation hai phiên bản bằng nhau.

**Tài liệu tải lên.** `/extract` nhận TXT (UTF-8/UTF-16), DOCX (python-docx: đoạn, bảng, header/footer theo thứ tự) và PDF có lớp chữ (pypdf, theo trang), tối đa 10 MB, 50 trang, 200.000 ký tự. Định dạng được nhận dạng bằng magic bytes. Tệp có mật khẩu, hỏng, `.doc` đời cũ, PDF không có chữ bị từ chối kèm lý do. Khi so ba thư viện trên PDF tiếng Việt, pypdf giữ hàng của bảng tốt nhất; cả ba đều tách rời dấu khi font của PDF thiếu ký tự dựng sẵn, nên ứng dụng phát hiện và cảnh báo trường hợp này. Ở v4, phạm vi là che trên văn bản trích xuất; xuất lại DOCX/PDF và OCR được thêm ở v4.1 (mục 11).

## 11. Bổ sung v4.1: văn bản trộn, địa chỉ, xuất tệp gốc, OCR

**Quy trình.** Vì tập test v1 đã được xem sau khi chấm v4, v4.1 bắt đầu bằng việc viết dữ liệu mới **trước** khi sửa quy tắc: hai tập dev (`mixed_dev_v1` 30 văn bản, `vi_dev_v2` 20 văn bản có địa chỉ) và hai tập test lớn hơn (`vi_test_v2` 380 văn bản, 398 thực thể; `mixed_test_v2` 160 văn bản, 250 thực thể). Cả bốn được khóa bằng manifest (`build_eval_sets.py --check`). Quy tắc chỉ chỉnh trên ba tập dev; tập test v2 chấm một lần ở cuối. Tổng dữ liệu đánh giá viết tay: 507 văn bản tiếng Việt và 200 văn bản trộn.

**Thay đổi trong engine.**

- *Văn bản trộn:* quy tắc tên tiếng Việt chạy trên mọi đoạn (ở đoạn tiếng Anh chỉ mẫu chắc chắn: nhãn trường, họ phổ biến, tên viết hoa toàn bộ); thêm tên sau lời chào và tag (`Hi`, `Thanks`, `Gửi`, `Cảm ơn`, `@tên`); giữ tên nước ngoài của model tiếng Anh trong đoạn tiếng Việt nếu tên không có âm tiết tiếng Việt; email được bắt bằng regex trong đoạn không phải tiếng Anh.
- *Địa chỉ (`ADDRESS`, nhãn thứ tám):* `addresses.py` bắt đầu từ từ gợi ý ("Địa chỉ:", "giao tới", "ở") hoặc từ đơn vị (số, tầng, phòng, ngõ, hẻm, chung cư, block…), nối các phần cách bởi dấu phẩy khi mỗi phần có dạng địa chỉ, cần từ hành chính hoặc tên đường, và loại ngày tháng ("15 Oct 2024", "3 tháng 2" chỉ hợp lệ khi là tên đường). Ưu tiên trong giải quyết chồng lấn: sau PHONE, trước PERSON. Kiểu che một phần giữ lại thành phần cuối (tỉnh/quận).
- *Họ không dấu trùng từ thường* ("La", "Ly") chỉ được tính khi tên có dấu, để "La Romana" không bị nhận là tên.
- Lớp tiếng Anh không đổi; trên validation, F1 Cân bằng 98,57% so với 98,58% của v3.

**Kết quả trên tập test v2 (chấm một lần, Cân bằng, bootstrap 1.000 lần theo văn bản):**

| Tập | v4 | v4.1 | CI 95% v4.1 | Tên người v4 → v4.1 | Chưa che hết (v4.1) |
|---|---:|---:|---:|---:|---:|
| Tiếng Việt · test v2 | 85,24% | **91,26%** | 88,40–93,49% | 87,20% → 89,22% | 47/398 |
| Trộn Việt – Anh · test v2 | 58,98% | **82,30%** | 77,27–86,75% | 53,29% → 82,25% | 58/250 |
| Tiếng Anh · holdout v3 (hồi quy) | 98,61% | 98,64% | 98,32–98,92% | – | 76/5.433 |

Precision giữ cao (94,9% tiếng Việt, 92,1% trộn); lỗi chủ yếu là bỏ sót. Địa chỉ đạt F1 84,6% trên tiếng Việt nhưng chỉ 44,4% trên văn bản trộn, nơi địa chỉ thường không có số nhà hoặc từ gợi ý. Trên ba tập dev, F1 đạt 97,5–97,9%; khoảng cách 6–15 điểm so với test cho thấy quy tắc khớp với tập dev hơn mức tổng quát, và đó là lý do cần tập test viết trước. Số liệu so sánh: [`reports/vi/v4_1_test_v2.json`](../reports/vi/v4_1_test_v2.json).

**Model tiếng Việt, lần thử thứ hai.** Bộ sinh dữ liệu thêm mẫu tên trước dấu câu và trợ từ, tên không danh xưng và từ viết hoa không phải tên; model train lại 30.000 văn bản, 4 epoch. F1 trên tập tổng hợp 99,9% nhưng trên dev vẫn thấp hơn quy tắc (tên người: 0,935 so với 0,966; 0,889 so với 0,941; 0,879 so với 0,969). Lỗi điển hình: giữ lời chào trong tên ("Hey Trang"), coi từ mở câu là tên ("Lưu ý"), coi tên đường là tên người. Model tiếp tục không được dùng ([kết quả](../reports/vi/model_experiment.json)).

**Xuất tệp gốc đã che.** `/export` nhận văn bản đã rà soát kèm tệp gốc, trích xuất lại để chắc hai bên khớp, rồi:

- DOCX: thay mọi lần xuất hiện của giá trị đã chọn ngay trong các run của đoạn văn, bảng, header, footer, chú thích và text box, giữ định dạng; xóa metadata; từ chối tệp còn track changes hoặc bình luận.
- PDF: vẽ từng trang thành ảnh 150 DPI, tô đen vị trí tìm được qua lớp chữ PDFium, ghép thành PDF chỉ có ảnh. Cách này loại bỏ toàn bộ lớp chữ, metadata, liên kết và đính kèm, đổi lại tệp không tìm kiếm được. So sánh với redaction trên content stream (PyMuPDF, giấy phép AGPL) và ô đen vẽ đè (không an toàn) có trong [ghi chú nghiên cứu](research/pdf_redaction.md).
- Sau khi tạo, server đọc lại kết quả; còn sót giá trị thì trả `EXPORT_INCOMPLETE` thay vì tệp.

**OCR.** PDF không có lớp chữ được vẽ ở 300 DPI và đọc bằng Tesseract (`vie+eng`) nếu máy đã cài; OCR là tùy chọn, tối đa 20 trang, kèm cảnh báo rằng chữ có thể bị đọc sai. Bản scan chỉ xuất được `.txt`.

**Giao diện.** Nhãn "Địa chỉ" có màu riêng; nút tải DOCX/PDF đã che; trên màn hình hẹp, danh sách vùng thành bảng trượt từ dưới lên với nút mở/thu gọn. Kiểm thử E2E chạy axe-core với chuẩn WCAG 2.1 A/AA trên trang trống, trang rà soát, bản đã che, màn hình điện thoại và trang Đánh giá; lỗi tương phản của nhãn tên người và số điện thoại đã được sửa (màu chữ đậm hơn, tỉ lệ ≥ 5:1).

## 12. Bổ sung v4.2: tên không có họ, địa chỉ kiểu tiếng Anh, tập test v3

**Quy trình.** Tập test v2 đã được chấm cho v4.1, nên trước khi chỉnh v4.2 Claude viết và khóa tập test v3 mới (commit `480f4fc`): 248 văn bản tiếng Việt (318 thực thể) và 191 văn bản trộn (287 thực thể), với thể loại chưa có trong các tập trước (nhóm Zalo, phiếu giao hàng, hóa đơn, hợp đồng, CV, SMS ngân hàng, Slack, code review, chat hỗ trợ khách hàng, tên không dấu và viết thường). Sau đó các tập đã xem (dev, test v1, test v2; 797 văn bản) trở thành dữ liệu phát triển. Engine được chốt (commit `d6d1d04`) rồi mới chấm test v3, một lần.

**Phân tích lỗi trên dữ liệu phát triển.** 135 lần bỏ sót và 43 nhận nhầm. Phần lớn bỏ sót là tên không có họ: sau danh xưng viết hoa đầu câu ("Chị Hải Yến"), sau vai trò ("shipper", "tổng đài viên", "Driver"), trong danh sách, tên hai âm tiết không có họ ("Bảo Long đi học"), tên không dấu trong câu tiếng Anh ("Hoai Nam"), họ ít gặp (Bế, Cầm, Lò, Mã, Phó). Địa chỉ kiểu tiếng Anh bị cắt sai vì một biểu thức tìm "anh", "em", "nha" ngay bên trong "Thanh", "Kiem", "Nha Trang".

**Thay đổi.**

- Tên: danh xưng và vai trò (tiếng Việt và tiếng Anh, kể cả Mr./Ms.); hai–ba âm tiết đều là tên phổ biến (danh sách ~250 âm tiết) và không thuộc danh sách địa danh (~250 tỉnh, quận, phường, địa điểm); tên cạnh một tên đã biết trong danh sách hoặc sau "gồm", "members", "cc"; lặp lại tên đã thấy (tên một âm tiết không lặp ở đầu câu); tên sau "cho", "của", "nhà", "tên", "từ" nếu là tên phổ biến hoặc tên nước ngoài; tên viết thường khi gọi ("bạn hoàng ơi"). Các luật này chỉ chạy trong đoạn tiếng Việt và đoạn trộn; trên validation tiếng Anh, chạy cả trong đoạn tiếng Anh làm thêm ~850 nhận nhầm nên đã bị giới hạn.
- Làm sạch tên: bỏ vai trò dính vào tên của model tiếng Anh ("Driver Sang" → "Sang"), bỏ tên trùng thương hiệu, phòng ban, địa danh.
- Địa chỉ: sửa lỗi cắt trong từ, nhận "5th floor", "Quốc lộ 1A", tên tòa nhà trước số nhà ("Dreamplex, 21 Nguyen Trung Ngan, District 1"), cắt phần đuôi viết thường ("Ha Noi truoc 18h").
- Số: tổng đài 1800/1900; số tài khoản sau "tài khoản", "TK", "account"; không coi số sau "mật khẩu", "wifi" là số điện thoại.
- Lớp tiếng Anh không đổi; trên validation, F1 Cân bằng 98,55% so với 98,58% của v3.

**Kết quả trên test v3 (chấm một lần, Cân bằng, bootstrap 1.000 lần):**

| Tập | v4.1 | v4.2 | CI 95% v4.2 | Tên người v4.1 → v4.2 | Địa chỉ v4.1 → v4.2 |
|---|---:|---:|---:|---:|---:|
| Tiếng Việt · test v3 | 79,29% | **91,47%** | 88,46–94,12% | 77,6% → 92,3% | 58,8% → 70,4% |
| Trộn Việt – Anh · test v3 | 78,28% | **85,60%** | 81,57–89,26% | 77,8% → 86,4% | 55,6% → 55,6% |
| Tiếng Anh · holdout v3 (hồi quy) | 98,64% | 98,64% | 98,32–98,92% | – | – |

Precision giữ cao (93,7% và 95,3%); lỗi chính vẫn là bỏ sót: 49 tên trong văn bản trộn (tên một âm tiết không có tín hiệu, tên nước ngoài model tiếng Anh không nhận) và địa chỉ không có số nhà. Trên dữ liệu phát triển F1 đạt 98,3%, cao hơn test 7–13 điểm: quy tắc vẫn khớp dữ liệu đã thấy hơn văn bản mới. Số liệu: [`reports/vi/v4_2_test_v3.json`](../reports/vi/v4_2_test_v3.json).

**Model tiếng Việt, lần thứ ba.** Lần này model học từ văn bản viết tay (các fold còn lại ×5) cộng 12.000 văn bản tổng hợp, đánh giá bằng kiểm định chéo 3 fold trên dữ liệu phát triển. Model thêm 40 nhận nhầm mà không giảm bỏ sót (F1 tên người 94,6% so với 97,6% của quy tắc), nên vẫn không dùng ([kết quả](../reports/vi/cv_experiment.json)). So sánh này thiên về quy tắc vì quy tắc đã chỉnh trên mọi fold, nhưng model cũng không tìm được các tên mà quy tắc bỏ sót.

## 13. Giới hạn và hướng phát triển

- Dữ liệu tiếng Anh là synthetic từ một nguồn; các tập tiếng Việt do một tác giả AI viết, cùng tác giả với quy tắc. Chưa đo trên văn bản thật.
- Tên người trong tin nhắn trộn (recall 77% trên test v3) và địa chỉ không có số nhà vẫn là lỗi chính. Chưa nhận diện ngày sinh, mật khẩu, mã OTP; địa chỉ nước ngoài chỉ nhận được khi giống dạng địa chỉ Việt Nam.
- PDF xuất dạng ảnh không che được chữ nằm sẵn trong ảnh; bản scan chỉ xuất được `.txt`.
- Lớp tiếng Anh chỉ 2 seed; PERSON vẫn là nguồn lỗi chính.

Hướng phát triển: gán nhãn văn bản tiếng Việt thật để có tập đánh giá độc lập với tác giả quy tắc; model tiếng Việt học từ dữ liệu thật thay vì mẫu tổng hợp; dùng vị trí chữ của OCR để xuất PDF scan đã che. Tập test v3 nay cũng đã được xem, nên cải tiến tiếp theo cần tập test mới. Người dùng vẫn cần tự rà soát kết quả trước khi chia sẻ.
