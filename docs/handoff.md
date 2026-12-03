# Bàn giao Privacy Slate

## File chính

| Nội dung | Vị trí |
|---|---|
| Bản demo đóng gói | `releases/privacy-slate-demo-2026-12-03.zip` |
| Checksum ZIP | Cùng tên, đuôi `.zip.sha256` |
| Kết quả kiểm tra cuối | `reports/final_verification.json` |
| Báo cáo đồ án | `docs/project_report.md` |
| Kịch bản nói 7–8 phút | `docs/presentation_script.md` |
| Câu hỏi bảo vệ | `docs/defense_qa.md` |
| Hướng dẫn người dùng | `docs/user_guide.md` |
| Dataset/model card | `docs/reports/dataset_card.md`, `docs/reports/model_card.md` |
| Biểu đồ và ảnh UI | `reports/figures/`, `reports/screenshots/` |

ZIP chứa source, build frontend, model-best/model-last, metadata và tài liệu. Không chứa raw/processed/benchmark data, virtualenv hoặc node_modules. License nguồn và npm notices được giữ; không tự gán license riêng cho mã nguồn của nhóm.

## Chạy trong workspace hiện tại

```powershell
cd D:\Documents\NLP\privacy-slate
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

Mở `http://127.0.0.1:8000/workspace`. Bản này không chạy Node; checkpoint inference bằng CPU. Giữ terminal mở, Ctrl+C để dừng. Chế độ dev vẫn là `run_app.py --open`, với Vite ở 5173.

## Chạy sau khi giải nén trên máy khác

Giải nén vào thư mục riêng, mở PowerShell tại thư mục `privacy-slate` bên trong ZIP. Cần Python 3.12 x64 tương thích spaCy và các dependency runtime đã khóa. Cài một lần bằng pip:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-runtime.lock.txt
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

Cài dependency cần Internet hoặc wheel cache phù hợp. Sau setup, demo không cần tải model/dataset và không cần Node/GPU. ZIP không phải file exe hay bản kèm toàn bộ Python. Không copy virtualenv giữa các máy.

## Chạy kiểm chứng

- Backend: `python -m pytest` trong env dev có pytest.
- Frontend: `npm ci`, `npm test`, `npm run build`, `npx playwright install chromium`, `npm run test:e2e` trong frontend.
- Bản production chặn Internet: tạo `.venv-cpu` bằng Python 3.12, cài `requirements-runtime.lock.txt`; trong frontend chạy `npx playwright test --config=playwright.production.config.ts`.
- Parity: dùng env GPU đã setup, `python backend/scripts/verify_parity.py`.
- Độ trễ: chạy worker `python backend/scripts/serve_offline_check.py --port 8010`, rồi `python backend/scripts/benchmark_latency.py`; dừng worker sau khi đo.
- Kiểm chứng hồ sơ: `python backend/scripts/verify_handoff.py` sau khi có các report.
- Đóng gói lại: `python backend/scripts/package_demo.py`; script gom license npm từ node_modules, nên cần `npm ci` trước nếu chưa có.

Trong các lệnh `python`, dùng interpreter đúng env, không mặc định Python hệ thống. Các report đã có cho biết chính xác môi trường/kết quả lần chạy hiện tại. Không chạy lại training để mở demo.

## Checklist trước buổi trình bày

1. Khởi động bản production; health trả 200, version `ner-6e39eb3b0f24`.
2. Chọn “Email hỗ trợ”, chạy phân tích, bỏ chọn một occurrence và thử TXT/copy.
3. Mở Evaluation, kiểm tra bảng và ảnh đường học tải đủ.
4. Mở script thuyết trình và phần Q&A trên máy trình chiếu.
5. Chỉ dùng ví dụ synthetic; tự rà soát trước khi copy/share.

P1 trong plan là hướng mở rộng, không phải phần còn thiếu của bản MVP bàn giao. Xem báo cáo về giới hạn thay vì diễn giải F1 thành tỷ lệ bảo mật.
