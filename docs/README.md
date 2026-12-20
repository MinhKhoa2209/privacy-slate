# Privacy Slate

[![Validate Privacy Slate](https://github.com/MinhKhoa2209/privacy-slate/actions/workflows/ci.yml/badge.svg)](https://github.com/MinhKhoa2209/privacy-slate/actions/workflows/ci.yml)

Ứng dụng web chạy cục bộ giúp phát hiện và che **tên người (PERSON), email (EMAIL) và số điện thoại (PHONE)** trong văn bản tiếng Anh trước khi chia sẻ. Giao diện tiếng Việt. Người dùng rà soát từng vị trí trước khi xuất kết quả.

- **Tự huấn luyện hoàn toàn:** model spaCy NER và word vectors đều train từ đầu, không dùng trọng số pretrained bên ngoài.
- **Chạy offline trên CPU:** không cần GPU, Internet, database hay dịch vụ bên ngoài. Văn bản chỉ nằm trong bộ nhớ của phiên làm việc.
- **Đánh giá chặt chẽ:** mọi lựa chọn được thực hiện trên validation; tập holdout bị khóa trước khi thí nghiệm và chỉ được chấm một lần.

## Kết quả

Đo trên **holdout v3**: 3.000 document, 5.433 entity gán nhãn, tách biệt theo UID với dữ liệu train/validation.

| Hệ thống | Precision | Recall | F1 | CI 95% của F1 |
|---|---:|---:|---:|---:|
| **v3, chế độ Cân bằng (mặc định)** | 98,75% | 98,53% | **98,64%** | 98,31–98,94% |
| v3, Ưu tiên chính xác | 98,85% | 98,45% | 98,65% | 98,33–98,96% |
| v3, Ưu tiên che đủ | 96,61% | 99,04% | 97,81% | 97,34–98,21% |
| v2 (bản trước) | 95,09% | 88,72% | 91,79% | 91,01–92,57% |
| Chỉ dùng regex | 99,70% | 37,27% | 54,26% | 52,65–55,62% |

- So với v2, F1 tăng **+6,84 điểm** (paired bootstrap, CI 95%: +6,14 đến +7,55); recall tăng +9,81 điểm.
- F1 theo nhãn: PERSON 97,85%, EMAIL 99,59%, PHONE 99,51%.
- Độ trễ p95 của API ≤ 30 ms với văn bản 3.000 ký tự trên CPU (ngân sách 150 ms).

Số liệu đo trên dữ liệu synthetic, nên chưa đảm bảo hiệu năng tương đương trên văn bản thực. Xem [báo cáo huấn luyện và đánh giá v3](reports/training_evaluation_v3.md) và [model card](reports/model_card.md).

## Tính năng

- Phát hiện PERSON, EMAIL, PHONE với ba mức độ nhạy: *Ưu tiên che đủ*, *Cân bằng*, *Ưu tiên chính xác*.
- Rà soát từng vị trí: chọn hoặc bỏ chọn theo nhóm hay từng lần xuất hiện, xóa vùng nhận nhầm, tự đánh dấu vùng bị bỏ sót.
- Ba kiểu che: placeholder (`[PERSON_1]`), che một phần (`j***@gmail.com`), hoặc giá trị giả nhất quán.
- Nhập file TXT, sao chép bản đã che, tải về dạng TXT.
- Trang *Đánh giá* hiển thị số liệu, ablation và kết quả holdout kèm khoảng tin cậy.

## Bắt đầu nhanh

Yêu cầu: Python 3.12 (x64). Node.js 22.12+ hoặc 24.x chỉ cần cho lần build giao diện đầu tiên.

```powershell
git clone https://github.com/MinhKhoa2209/privacy-slate.git
cd privacy-slate
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-runtime.lock.txt
cd frontend; npm ci; npm run build; cd ..
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

Ứng dụng mở tại http://127.0.0.1:8000/workspace. Checkpoint đã có sẵn trong `artifacts/ner/`. Nhấn Ctrl+C để dừng server.

Khi phát triển giao diện, chạy `run_app.py --open`: Vite phục vụ frontend ở cổng 5173, API ở cổng 8000. Cách dùng chi tiết có trong [hướng dẫn sử dụng](user_guide.md).

## Kiến trúc

```
Văn bản ─► FastAPI ─► spaCy NER (tự train) ─► rule theo độ nhạy ─► danh sách span
                                                                     │
React UI ◄── bản xem trước đã che ◄── pseudonymizer ◄── lựa chọn của người dùng
```

| Thư mục | Nội dung |
|---|---|
| `backend/` | API FastAPI, engine NLP, script train/đánh giá, test |
| `frontend/` | Giao diện React + Vite, unit test và E2E (Playwright) |
| `configs/` | Label policy, rule, quy tắc chọn thí nghiệm |
| `artifacts/` | Checkpoint đang dùng, manifest dữ liệu và thí nghiệm |
| `reports/` | Kết quả đánh giá dạng JSON |
| `docs/` | Tài liệu dự án |

Chi tiết: [kiến trúc](architecture.md), [API](api.md).

## Phương pháp huấn luyện và đánh giá

1. **Dữ liệu:** [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) (tiếng Anh, synthetic, CC BY 4.0). Train 93.248 document, validation 3.000, holdout 3.000. Các tập tách theo UID, group và near-duplicate.
2. **Quy ước nhãn:** số fax tính là PHONE; danh xưng ("Dr.", "Nurse") không thuộc PERSON.
3. **Khóa holdout** bằng manifest và commit trước mọi thí nghiệm.
4. **Thí nghiệm** trên validation, 2 seed, theo quy tắc khai báo trước trong `configs/v3/selection_rule.json`. Giữ lại: train toàn bộ dữ liệu, word vectors tự train, lịch learning rate warmup + linear decay. Loại bỏ: nhãn phụ, pretrain tok2vec, augmentation.
5. **Đóng băng** model `ner-745f3e7a2fae`, sau đó chấm holdout **một lần**.

Lệnh tái lập từng bước có trong [quy trình huấn luyện v3](training_v3.md).

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock.txt
.\.venv\Scripts\python.exe -m pytest
cd frontend
npm test
npx playwright install chromium
npm run test:e2e
```

CI chạy toàn bộ kiểm thử và quality gate trên Windows và Ubuntu cho mỗi push và pull request.

## Giới hạn

- Chỉ hỗ trợ ba nhãn và văn bản tiếng Anh. Địa chỉ, số tài khoản, mật khẩu hay ngữ cảnh nhận dạng khác sẽ không được che.
- Model đánh giá trên dữ liệu synthetic. Luôn rà soát kết quả trước khi chia sẻ.
- Cùng một chuỗi nhận cùng placeholder, nhưng điều đó không xác nhận chúng thuộc cùng một người.

## Tài liệu

| Chủ đề | Tài liệu |
|---|---|
| Sử dụng | [Hướng dẫn sử dụng](user_guide.md) · [API](api.md) |
| Kỹ thuật | [Kiến trúc](architecture.md) · [Quy trình huấn luyện v3](training_v3.md) · [Kế hoạch nâng cấp v3](enhancement_plan_v3.md) |
| Kết quả | [Báo cáo đánh giá v3](reports/training_evaluation_v3.md) · [Model card](reports/model_card.md) · [Dataset card](reports/dataset_card.md) |
| Bảo vệ đồ án | [Báo cáo đồ án](project_report.md) · [Kịch bản trình bày](presentation_script.md) · [Hỏi đáp v3](defense_qa_v3.md) |
| Lịch sử v2 | [Báo cáo đánh giá v2](reports/training_evaluation.md) · [Rà soát v2](review_2026-12-03.md) |

## Giấy phép và nguồn

Nguồn dữ liệu và thư viện bên thứ ba được liệt kê trong [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
