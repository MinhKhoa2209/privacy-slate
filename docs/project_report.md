# Privacy Slate — Báo cáo đồ án NLP

Ngày cập nhật sau rà soát: 03/12/2026. Model: `ner-6e39eb3b0f24`. Phạm vi: web app local, UI tiếng Việt, xử lý văn bản tiếng Anh cho PERSON/EMAIL/PHONE.

## 1. Bài toán và đầu ra

Người dùng cần rà soát thông tin cá nhân trước khi chia sẻ một đoạn văn bản. App phát hiện tên, email và điện thoại, cho người dùng chọn các lần xuất hiện cần che, rồi thay bằng placeholder như `[PERSON_1]`. Output là text để copy hoặc tải TXT, không kèm mapping hay metadata phát hiện.

Đây là bài toán information extraction ở mức span. Input được giữ nguyên để offsets và nội dung ngoài vùng chọn không đổi. App không thực hiện coreference, không phục hồi danh tính, không phát hiện toàn bộ PII/PHI.

## 2. Kiến thức NLP được áp dụng

| Kiến thức | Áp dụng trong sản phẩm |
|---|---|
| Tokenization và preprocessing | Tokenizer English; kiểm tra span strict alignment; giữ text gốc khi inference |
| Supervised learning | Train NER từ văn bản có span/label; chia train, validation, test |
| Biểu diễn/ngữ cảnh | HashEmbedCNN tok2vec học từ đầu để hỗ trợ NER |
| Named entity recognition | Trả start/end/label cho PERSON/EMAIL/PHONE |
| Regex | Bổ sung EMAIL/PHONE, có nguồn rule và version |
| Evaluation | Exact span Precision/Recall/F1; phân tích FP/FN/boundary |

Không áp dụng LDA hoặc document classification vì đầu ra cần vị trí cụ thể để thay thế, thay vì một nhãn/chủ đề cho cả document.

## 3. Dataset và chuẩn bị dữ liệu

Nguồn chính là [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), văn bản English synthetic; card ghi CC BY 4.0. Revision `b70ffaf5ff39e079776134c5bf4381f00a9fd1ed` được pin và các Parquet được kiểm tra SHA-256. Mỗi file thực tế có 100.000 bản ghi, tổng 200.000, khác con số 100.000 total trong README nguồn.

Cột dùng làm feature là `text`; target từ `spans`. `uid` dùng định danh/dedup/split; `domain/locale` là metadata. `text_tagged` không đưa vào input vì có thể lộ nhãn. `spans` thực tế là chuỗi Python literal; parser dùng JSON rồi `ast.literal_eval`, không dùng `eval`.

Kiểm tra toàn nguồn: offset hợp lệ, substring khớp text; mapping first_name/last_name → PERSON, email → EMAIL, phone_number → PHONE. Ghép phần tên liền nhau nếu chỉ ngăn bằng whitespace. Loại toàn document có annotation sai theo policy strict. Dedup UID và hash văn bản casefold/gộp whitespace, nhưng không chỉnh text gốc dùng để học. Các nhãn khác vẫn ngoài phạm vi P0.

| Sau audit | Official train | Official test |
|---|---:|---:|
| Raw | 100.000 | 100.000 |
| Annotation không hợp lệ | 9.128 | 9.973 |
| Bản trùng bị loại | 41.723 | 40.774 |
| Bản giữ lại | 49.149 | 49.253 |

Tập con seed 42: 6.000 train, 1.000 validation, 1.000 test. Train/validation từ official train; test từ official test. Các nhóm dedup không giao nhau. Lấy mẫu hash-ranked, loại document không strict-align với tokenizer, giữ cả mẫu âm tính. Chưa stratify hoặc loại mọi near-duplicate theo template/persona. Chi tiết: [dataset card](reports/dataset_card.md).

## 4. Huấn luyện model

Khởi tạo `spacy.blank('en')` + NER ba nhãn; không tải pretrained weights. Model học embedding/tok2vec và NER từ đầu. GPU RTX 3050 Laptop 4 GB; Thinc/CuPy; batch 4.000 token, dropout 0,2, learning rate 0,001, seed 42. Tối đa 30 epoch; early stopping patience 5, min delta 0,001. Batch được chọn sau đo thông lượng trên dữ liệu train, không dựa vào test.

Run chính thức dừng sau 12 epoch, khoảng 17,36 phút cho vòng training/validation/lưu checkpoint. Epoch 7 có validation exact micro F1 tốt nhất 93,97%. `model-best` dùng cho app; `model-last` giữ để đối chiếu. Hyperparameter thực của custom loop nằm trong training manifest; các default CLI trong checkpoint config không điều khiển custom loop này.

## 5. Pipeline phục vụ

Original text → NER + regex → hợp nhất span → metadata/highlight → chọn occurrence → render bằng original slices. Resolver ưu tiên EMAIL > PHONE > PERSON, ưu tiên span dài hơn trong cùng nhãn, gộp nguồn cho cùng boundary/label.

Offsets dùng Unicode code point, nửa mở `[start,end)`. Frontend chuyển sang UTF-16 trước khi slice. Không lowercase/xóa số/normalize Unicode trước inference. Placeholder được gán trước thao tác chọn; cùng giá trị chuẩn hóa có cùng placeholder trong một document, dành số cho placeholder đã có sẵn. Điều này không xác nhận danh tính hay giải quyết alias.

Backend render stateless: xác thực hash text, ID, label, boundary, non-overlap và selected IDs. Input đổi làm kết quả cũ hết hiệu lực. Frontend dùng AbortController/request generation để bỏ response cũ. API load checkpoint một lần, kiểm tra manifest/checksum và chạy CPU; model thiếu thì trả 503 rõ ràng.

## 6. Đánh giá chất lượng sau rà soát v2

Exact match yêu cầu đúng start/end/label. Model không đổi; policy kết hợp được chọn trên 1.000 validation: legacy 83,98%, NER 93,97%, phone_context v2 94,44%. Sau đó reserve holdout mới 1.000 document, loại UID/group của mọi train/validation/test v1. Holdout mới có 1781 gold: 1054 PERSON, 471 EMAIL, 256 PHONE.

| Engine | Precision | Recall | F1 |
|---|---:|---:|---:|
| Regex v2 | 99,03% | 34,36% | 51,02% |
| NER gốc | 96,16% | 91,30% | 93,66% |
| Hybrid v2 | 96,46% | 91,80% | 94,07% |
| Hybrid v1 đối chiếu | 82,29% | 92,87% | 87,26% |

Trên cùng holdout mới, FP hybrid giảm 356 → 60, F1 tăng 87,26% → 94,07%; Recall giảm 92,87% → 91,80%. V2 kiểm tra định dạng NER EMAIL/PHONE, loại IP/date/SSN và yêu cầu cue trước khi thêm PHONE bằng rule. Đây là kết quả tốt nhất trong các policy đã thử theo tiêu chí F1 validation, chưa chứng minh tốt nhất trong mọi model hoặc dữ liệu.

Test v1 cũ có NER 94,18%, hybrid 87,13%; các số đó được giữ trong lịch sử. Không so trực tiếp F1 giữa hai tập test khác nhau để kết luận cải thiện. V1 đã gợi ý giả thuyết cải tiến; v2 được chọn trên validation và chỉ đo holdout mới sau khi khóa policy. Cần holdout khác nếu tiếp tục dùng lỗi v2 để tối ưu.

Chi tiết theo nhãn, coverage, biểu đồ và ví dụ lỗi: [training_evaluation.md](reports/training_evaluation.md), [review v2](review_2026-12-03.md).

## 7. Giao diện, quyền riêng tư và kiểm thử

Workspace cho nhập/ví dụ, highlight, nhóm và chọn từng occurrence, preview, copy/TXT và Reset. Mobile xếp input → review → preview. Evaluation đọc report thật, hiện rõ thiếu/stale artifact và so sánh NER/hybrid. Bàn phím, skip link, checkbox và thông báo aria-live đã có kiểm thử.

Không database, analytics, localStorage/sessionStorage hay gọi AI ngoài. Payload không đưa vào log lỗi; response no-store. Nội dung giữ trong memory khi chuyển hai trang; reset xóa trạng thái app. Clipboard hoặc memory hệ điều hành không được hứa xóa an toàn.

Test correctness gồm resolver, mapping, pseudonymizer, API, Unicode/CRLF, chống response cũ, clipboard/TXT, giới hạn input, 503/500 và trạng thái chưa có report. Browser happy path dùng checkpoint thật; fault injection chỉ tái hiện lỗi. Kết quả kiểm chứng cuối nằm trong [final_verification.json](../reports/final_verification.json).

## 8. CPU, hiệu năng và kết nối

CPU/GPU cho cùng ordered spans trên 1.000 validation và bốn ví dụ demo: **1.004/1.004 khớp**, trên môi trường đã kiểm tra. Đây là parity của dự đoán trên tập kiểm tra, không bảo đảm bit-identical floating-point ở mọi máy.

Độ trễ CPU qua loopback trên AMD Ryzen 5 5600H, một client, 30 request mỗi endpoint/kích thước sau 3 warm-up: analyze 1.000 ký tự p50/p95 24,46/48,29 ms; 3.000 ký tự 58,80/76,79 ms. Hai đoạn synthetic lặp chưa đại diện tải concurrent hoặc phân phối text thực tế. [latency.md](reports/latency.md) lưu điều kiện và [latency.json](../reports/latency.json) lưu từng lần đo.

Bản production dùng FastAPI phục vụ cả React build, chạy bằng Python runtime trên CPU. Đã kiểm chứng trong env không có CuPy, với network guard chặn DNS/connect ngoài loopback ở backend và route guard tương ứng trong browser. Đây là mô phỏng thiếu Internet ở phạm vi app/process; không tắt adapter Windows. Cài dependency ban đầu vẫn cần nguồn package/cached wheel.

## 9. Bàn giao và tái lập

Source, build frontend, model-best/model-last, training logs/config, manifests, metrics, cards, screenshots, ví dụ synthetic và tài liệu nằm trong bộ ZIP demo. Dataset lớn, virtualenv và node_modules được loại. ZIP có file inventory/checksum và SHA-256 bên ngoài. Đọc [handoff.md](handoff.md) để cài runtime và khởi chạy từ bản giải nén.

## 10. Giới hạn và hướng phát triển

MVP phục vụ ba loại thông tin English trên máy local. Kết quả synthetic, một seed và một nguồn chưa chứng minh generalization ngoài miền. PERSON/PHONE vẫn có lỗi; rule làm Recall/Precision thay đổi. Mọi cải tiến cần quyết định trên development và đánh giá bằng holdout mới nếu đã dùng test cũ để định hướng.

TXT import, đánh dấu span thủ công, mask một phần, batch nhiều document, tiếng Việt hoặc model khác là backlog P1. Public hosting, đăng nhập, database và phát hiện toàn bộ PII/PHI nằm ngoài phạm vi đã chốt. Người dùng vẫn cần tự rà soát output.
