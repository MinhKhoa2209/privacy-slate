# Privacy Slate

Web app NLP local để rà soát và thay thế **PERSON / EMAIL / PHONE** trong văn bản tiếng Anh. UI tiếng Việt; chọn từng occurrence; preview, clipboard và TXT. Model spaCy NER **train từ đầu**, inference trên CPU.

## Chạy từ repo

Cần Python 3.12 x64; Node 22.12+ nhánh 22 hoặc 24.x để build frontend lần đầu.

```powershell
git clone https://github.com/MinhKhoa2209/privacy-slate.git
cd privacy-slate
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-runtime.lock.txt
cd frontend
npm ci
npm run build
cd ..
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

Mở http://127.0.0.1:8000/workspace. Checkpoint `artifacts/ner/model-best` được lưu trong repo. Sau setup/build, demo không cần Node, GPU hay tải model từ Internet. Ctrl+C dừng server do helper tạo.

Phát triển giao diện: `run_app.py --open` dùng Vite ở 5173 và API ở 8000. Không có database, analytics hoặc lưu text vào localStorage/sessionStorage.

## Kết quả v3 (20/12/2026)

Model `ner-745f3e7a2fae` tự train từ đầu (word vectors cũng tự train, không dùng trọng số ngoài) trên 93.248 document. Cấu hình và hậu xử lý được chọn **chỉ trên validation v3** theo quy tắc khai báo trước; holdout v3 được khóa trước mọi thí nghiệm và chấm **một lần** sau khi đóng băng.

Holdout v3: **3.000 document / 5.433 gold entity** (mỗi UID một document; fax tính là PHONE):

| Hệ thống | Precision | Recall | F1 | CI 95% F1 |
|---|---:|---:|---:|---:|
| **v3 (chế độ Cân bằng)** | 98,75% | 98,53% | **98,64%** | 98,31–98,94% |
| v3 Ưu tiên chính xác | 98,85% | 98,45% | 98,65% | 98,33–98,96% |
| v3 Ưu tiên che đủ | 96,61% | 99,04% | 97,81% | 97,34–98,21% |
| Hệ thống v2 cũ, cùng holdout | 95,09% | 88,72% | 91,79% | 91,01–92,57% |
| Regex | 99,70% | 37,27% | 54,26% | 52,65–55,62% |

v3 hơn v2 **+6,84 điểm F1** (paired bootstrap, CI 95% +6,14 đến +7,55 điểm). Chi tiết, ablation và giới hạn: [training_evaluation_v3.md](reports/training_evaluation_v3.md), [model card](reports/model_card.md), [quy trình v3](training_v3.md). Kết quả trên dữ liệu synthetic; output vẫn cần người rà soát.

## Kết quả v2 (lịch sử, 03/12/2026)

Checkpoint NER v2: `ner-6e39eb3b0f24` (lưu tại `artifacts/history/v2/`), train GPU 6.000 document; 12 epoch, chọn epoch 7 bằng validation F1 93,97%. V2 chọn policy kết hợp trên **validation**: F1 hybrid 94,44% so với v1 83,98% trên cùng validation.

Bảng dưới đo trên **holdout mới 1.000 document / 1781 gold entity**, loại toàn bộ UID/group của train/validation/test v1 trước khi lấy mẫu. V1 và v2 được so trên cùng holdout này:

| Phương pháp | Precision | Recall | Exact micro F1 |
|---|---:|---:|---:|
| Regex v2 | 99,03% | 34,36% | 51,02% |
| NER gốc | 96,16% | 91,30% | 93,66% |
| Hybrid v2 | 96,46% | 91,80% | 94,07% |
| Hybrid v1 đối chiếu | 82,29% | 92,87% | 87,26% |

V2 cải thiện Precision/F1 nhưng Recall thấp hơn v1. Đây là phương án tốt nhất trong các policy đã thử trên validation, chưa phải bằng chứng tối ưu toàn cục hoặc generalization trên dữ liệu thực. Điểm NER 94,18% và hybrid 87,13% của **test v1 cũ** nằm trong lịch sử; không so trực tiếp hai test khác nhau để kết luận cải thiện.

Dataset: [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), English synthetic, card CC BY 4.0. Raw Parquet thực tế có 200.000 records tại revision đã pin. [Dataset card](reports/dataset_card.md) và [nguồn/license](THIRD_PARTY_NOTICES.md).

## Tài liệu

- [Rà soát v2, đánh đổi và quy trình đánh giá](review_2026-12-03.md)
- [Báo cáo training/evaluation](reports/training_evaluation.md) · [model card](reports/model_card.md)
- [Báo cáo đồ án](project_report.md) · [kịch bản trình bày](presentation_script.md) · [Q&A](defense_qa.md)
- [Sử dụng](user_guide.md) · [training](training.md) · [API](api.md) · [kiến trúc](architecture.md)
- [Bàn giao](handoff.md) · [kế hoạch ban đầu](plan.md)

Toàn bộ tài liệu Markdown của dự án nằm trong `docs/`. GitHub nhận diện `docs/README.md` làm README. File gốc của dataset và thư viện được giữ nguyên trong các thư mục cài đặt/dữ liệu không đưa lên Git.

## Kiểm thử và tái lập

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock.txt
.\.venv\Scripts\python.exe -m pytest
cd frontend
npm test
npx playwright install chromium
npm run test:e2e
```

Kiểm chứng production/offline dùng config `frontend/playwright.production.config.ts` và env CPU-only theo [hướng dẫn bàn giao](handoff.md). Dữ liệu raw/processed/benchmark được tải/tạo lại bằng scripts, không push dataset lớn. Training GPU dùng `requirements-gpu.lock.txt`; không cần các gói GPU để chạy app.

## Cấu trúc và phạm vi

`backend/` API, engine, train/evaluation scripts và tests; `frontend/` React source; `configs/` policy/mapping; `artifacts/` checkpoint và manifests; `reports/` bằng chứng JSON/biểu đồ; `docs/` toàn bộ tài liệu.

Virtualenv, node_modules, cache, dataset lớn, smoke runs, model-last và ZIP được loại khỏi Git. Bản ZIP demo được tạo riêng bằng `package_demo.py`, bao gồm cả model-last và build sẵn.

App chỉ hỗ trợ ba nhãn English. Địa chỉ, tài khoản, mật khẩu và ngữ cảnh nhận dạng có thể vẫn còn. Cùng chuỗi dùng cùng placeholder, không xác nhận cùng danh tính. Hãy rà soát trước khi chia sẻ.
