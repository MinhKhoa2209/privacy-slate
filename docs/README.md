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

## Kết quả đã rà soát ngày 03/12/2026

Checkpoint NER giữ nguyên: `ner-6e39eb3b0f24`, train GPU 6.000 document; 12 epoch, chọn epoch 7 bằng validation F1 93,97%. V2 chọn policy kết hợp trên **validation**: F1 hybrid 94,44% so với v1 83,98% trên cùng validation.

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
