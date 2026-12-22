# Dataset card — Privacy Slate

Ngày kiểm tra: 02/12/2026. Nguồn: [NVIDIA Nemotron-PII trên Hugging Face](https://huggingface.co/datasets/nvidia/Nemotron-PII). Chủ sở hữu: NVIDIA. License theo card: **CC BY 4.0**; giữ attribution khi phân phối bản dẫn xuất.

Revision cố định: `b70ffaf5ff39e079776134c5bf4381f00a9fd1ed`. File gốc và README đã tải về `data/raw/nemotron-pii/`; URL, SHA-256 và dung lượng kiểm chứng trong `artifacts/dataset_manifest.json`.

Theo card của chủ nguồn, đây là văn bản **tiếng Anh synthetic**, có persona và nhãn span cho nhiều loại PII/PHI. `locale` là quy ước định dạng `us/intl`, không phải nhãn ngôn ngữ. Mỗi split thực tế có 50.000 `us` và 50.000 `intl`.

**Khác biệt đã đo:** README nguồn ghi 100.000 total (50k/50k), nhưng hai Parquet của revision đã pin thực sự có **100.000 train + 100.000 test = 200.000 bản ghi**. Không thay số đo bằng số mô tả. Ngoài ra cột `spans` thực tế là string chứa Python literal list, không phải native nested Arrow list như có thể suy ra từ bảng mô tả.

| Cột | Dùng trong dự án |
|---|---|
| `uid` | Định danh, dedup và lưu split manifest |
| `text` | Input nguyên gốc; không lower/strip trước khi dùng offsets |
| `spans` | Target nguồn: start/end/text/label; kiểm tra substring đúng tuyệt đối |
| `domain` | Metadata lĩnh vực, chưa dùng làm feature |
| `locale` | Metadata định dạng; US và international |
| `document_type`, `document_description`, `document_format` | Metadata nguồn, chưa dùng làm feature |
| `text_tagged` | Chỉ giữ ở raw; không đưa vào input để tránh lộ nhãn |

Target P0: `first_name/last_name → PERSON`, `email → EMAIL`, `phone_number → PHONE`. Ghép phần tên liền nhau nếu chỉ ngăn bởi whitespace. Không ghép các tên cách bởi dấu câu. Các loại như address, SSN, fax, password vẫn ngoài phạm vi, không được gọi là không nhạy cảm.

| Kết quả audit toàn nguồn | Official train | Official test |
|---|---:|---:|
| Raw | 100.000 | 100.000 |
| Loại vì substring span không khớp text | 9.128 | 9.973 |
| Loại vì UID hoặc văn bản trùng | 41.723 | 40.774 |
| Giữ sau kiểm tra và dedup | 49.149 | 49.253 |
| Trong số giữ, không có entity thuộc P0 | 21.347 | 16.366 |

Đếm duplicate áp dụng sau kiểm tra annotation, across/within split, train được ưu tiên trước. Hash dedup dùng casefold và gộp whitespace **chỉ để so trùng**, không chỉnh text huấn luyện. Đây không phải phát hiện near-duplicate theo ngữ nghĩa/template/persona; không thể khẳng định đã loại mọi kiểu leakage.

Quarantine chỉ lưu uid/split/reason trong processed; không sửa offset hoặc đoán nhãn. Bản ghi có một annotation sai ở nhãn ngoài P0 cũng bị loại toàn bộ theo policy strict. Việc loại dữ liệu có thể thay đổi phân bố; nên trình bày rõ khi báo cáo kết quả.

| Tập con sử dụng | Document | PERSON | EMAIL | PHONE |
|---|---:|---:|---:|---:|
| Train | 6.000 | 4.111 | 2.485 | 1.504 |
| Validation | 1.000 | 622 | 421 | 253 |
| Test | 1.000 | 986 | 467 | 271 |

Seed 42, hash-ranked sampling. Trong prefix mẫu kiểm tra, strict alignment loại 18 document nguồn train và 4 nguồn test. Số này chỉ thuộc quá trình lấy mẫu, không phải toàn bộ nguồn. Train/validation lấy từ official train; test giữ nguồn official test. Có kiểm tra group ID không giao nhau. Dữ liệu không stratify; các tập có phân bố nhãn khác nhau như bảng.

Chất lượng synthetic và nhãn nguồn không đại diện đầy đủ văn bản thực tế người dùng. Benchmark ba nhãn không đo khả năng loại bỏ toàn bộ thông tin cá nhân. UI không được tuyên bố văn bản đã an toàn tuyệt đối sau masking.

Sau khi khóa checkpoint và đánh giá test, quan sát được một số annotation đáng nghi về ngữ nghĩa, như gold EMAIL cho chuỗi `email provided`. Kiểm tra substring/offset trước đó không phát hiện được loại vấn đề này. Không sửa hoặc loại các mẫu đó sau khi đã xem kết quả để tăng metric. Các số benchmark giữ nguyên gold đã khóa; ví dụ lỗi và giới hạn được trình bày trong `training_evaluation.md`.

## Holdout bổ sung v2

Ngày 03/12/2026: reserve thêm 1.000 document cho policy v2, loại UID/group của mọi train/validation/test v1. Tập test trong bảng cũ là test v1, không bị thay đổi. UID và checksum mới: `artifacts/evaluation_manifest.json`; protocol tại `docs/review_2026-12-03.md`.

## Tập đánh giá tiếng Việt (v4 – v4.2)

| Tập | Văn bản | Thực thể | Vai trò |
|---|---:|---:|---|
| `data/eval/vi_dev_v1` | 40 | 45 | Dev v4: phát triển quy tắc, quyết định có dùng model tiếng Việt |
| `data/eval/vi_dev_v2` | 20 | 23 | Dev v4.1, có nhãn địa chỉ |
| `data/eval/mixed_dev_v1` | 30 | 41 | Dev v4.1 cho văn bản trộn |
| `data/eval/vi_test_v3` | 248 | 318 | Test v4.2, thể loại mới, viết và khóa trước khi chỉnh, chấm một lần |
| `data/eval/mixed_test_v3` | 191 | 287 | Test v4.2 cho văn bản trộn, cùng quy trình |
| `data/eval/vi_test_v2` | 380 | 398 | Test v4.1; sau khi chấm thành dữ liệu phát triển của v4.2 |
| `data/eval/mixed_test_v2` | 160 | 250 | Test trộn v4.1; sau khi chấm thành dữ liệu phát triển của v4.2 |
| `data/eval/vi_test_v1` | 127 | 165 | Test v4; đã xem sau khi chấm, nay là kiểm tra hồi quy (không có nhãn địa chỉ) |
| `data/eval/mixed_test_v1` | 40 | 71 | Test trộn v4; đã xem, nay là kiểm tra hồi quy |

Tổng tập đánh giá viết tay: 755 văn bản tiếng Việt (127 + 380 + 248) và 391 văn bản trộn (40 + 160 + 191), cộng 90 văn bản dev. Số điện thoại khẩn cấp ba chữ số (113, 114, 115) không được gán nhãn trong test v3. Nhãn `ADDRESS` (đánh dấu `[A:…]` trong `.src.txt`) có ở các tập v2, v3 và dev v4.1: địa chỉ cụ thể đến số nhà, đơn vị, đường hoặc phường/xã; tên tỉnh, thành phố đứng riêng không được gán nhãn.

Nguồn: Claude soạn và gán nhãn thủ công ngày 22/12/2026; mọi tên, số và địa chỉ đều giả. Gồm biểu mẫu, tin nhắn, email, hợp đồng, thông báo, có cả văn bản không dấu, tên viết hoa toàn bộ, tên viết thường và các mồi nhử (tên đường, trường, công ty mang tên người; mã đơn hàng, mã OTP, mật khẩu dạng số). Quy ước nhãn: danh xưng không thuộc PERSON; mọi số điện thoại (cá nhân, cơ quan, hotline) là PHONE; mã, OTP, số đơn hàng không được gán nhãn. Nguồn đánh dấu nằm trong các tệp `.src.txt`; `backend/scripts/vi/build_eval_sets.py --check` kiểm tra JSONL khớp manifest đã khóa.

Hạn chế: tập nhỏ và cùng tác giả với quy tắc, nên kết quả có thể lạc quan; không thay thế được văn bản tiếng Việt thật có gán nhãn.

Dữ liệu tổng hợp để thử model tiếng Việt (`data/vi/`, không đưa lên Git) được tạo bằng `backend/scripts/vi/generate_training.py` từ danh sách họ, tên đệm, tên và mẫu câu do dự án tự viết.
