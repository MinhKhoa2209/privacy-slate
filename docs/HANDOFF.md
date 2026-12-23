# Privacy Slate — Bàn giao công việc

Cập nhật: 22/12/2026, 17:00 (giờ Việt Nam)
Repo: https://github.com/MinhKhoa2209/privacy-slate (nhánh `main`, commit merge PR #7 `fb082c4`)
Thư mục trên máy: `D:\Documents\NLP\privacy-slate`
Kế hoạch UX/UI (whiteboard): https://claude.ai/artifact/AVeqiWTsyYYn3BFLaJkZ9u

---

## 1. Dự án là gì

Ứng dụng web chạy cục bộ để tìm và che thông tin cá nhân trong văn bản **tiếng Việt và tiếng Anh**, kể cả tệp TXT, DOCX, PDF. Giao diện tiếng Việt. Người dùng rà soát từng vùng trước khi xuất.

- **Backend:** FastAPI. Model NER tiếng Anh là spaCy, train từ đầu, không dùng trọng số có sẵn. Lớp tiếng Việt là quy tắc.
- **Frontend:** React + Vite. Font đóng gói qua Fontsource, không dùng Tailwind.
- **Tám loại thông tin:** tên người, email, số điện thoại, địa chỉ, CCCD/CMND, mã số thuế, hộ chiếu, số tài khoản.
- **Chạy offline trên CPU.** Văn bản và tệp chỉ nằm trong RAM, server không lưu và không ghi log nội dung.

## 2. Trạng thái hiện tại

| Hạng mục | Trạng thái |
|---|---|
| Code | Đã merge vào `main` qua PR #7, CI 4/4 xanh (Windows + Ubuntu) |
| Engine | `privacy-slate-rules-v4.2`, model tiếng Anh `ner-745f3e7a2fae` (v3) |
| Server trên máy | Đang chạy v4.2 tại http://127.0.0.1:8000/workspace; trang Đánh giá báo "Báo cáo khớp" |
| Kiểm thử | 117 test backend, 10 test frontend, 7 test E2E Playwright (gồm kiểm tra truy cập axe), quality gate |
| Whiteboard | Mục 10 "Tiến độ triển khai": mọi việc T1–T19 đã xong |
| Project doc | `privacy-slate/ux_ui_rework_plan.md` đã có tiến độ v4 → v4.2 |

### Kết quả chính (chế độ Cân bằng)

| Tập đánh giá | Văn bản | F1 | CI 95% | Ghi chú |
|---|---:|---:|---:|---|
| Tiếng Anh · holdout v3 | 3.000 | 98,64% | 98,32–98,92% | kiểm tra hồi quy, lớp tiếng Anh không đổi từ v3 |
| Tiếng Việt · test v3 | 248 | **91,47%** | 88,46–94,12% | v4.1 trên cùng tập: 79,29% |
| Trộn Việt–Anh · test v3 | 191 | **85,60%** | 81,57–89,26% | v4.1 trên cùng tập: 78,28% |

- So với v2 trên cùng holdout, v3 tăng +6,84 điểm F1 (CI 95% +6,14 đến +7,55).
- Precision trên tập tiếng Việt và tập trộn đạt trên 93%; lỗi còn lại chủ yếu là bỏ sót.
- Trên dữ liệu phát triển, F1 đạt khoảng 98%, cao hơn tập test 7–13 điểm. Nghĩa là quy tắc khớp dữ liệu đã thấy hơn văn bản mới.

## 3. Lịch sử công việc

| Bước | Nội dung | PR |
|---|---|---|
| v3 | Model NER tiếng Anh tự train (FastText tự train + hash embedding, CNN, transition-based); thí nghiệm E0–E7 trên GPU; holdout khóa trước và chấm một lần | — |
| Dọn và tài liệu | Viết lại README, xóa code và file không dùng, báo cáo v3, script thuyết trình Việt/Anh | #1–#4 |
| v4 | Hỗ trợ tiếng Việt: chuẩn hóa NFC với bảng ánh xạ offset, định tuyến ngôn ngữ theo đoạn, quy tắc cho tên, số điện thoại, định danh. Tải tệp TXT/DOCX/PDF. Giao diện "Bàn rà soát" mới. Một nguồn báo cáo đánh giá duy nhất | #5 |
| v4.1 | Tên trong văn bản trộn, nhãn `ADDRESS`, xuất DOCX đã che (giữ định dạng), xuất PDF đã che dạng ảnh, OCR Tesseract tùy chọn, bảng trượt trên điện thoại, kiểm tra axe | #6 |
| v4.2 | Tên không có họ (sau danh xưng hoặc vai trò, tên phổ biến 2–3 âm tiết, danh sách, lặp lại, tên viết thường khi gọi), địa chỉ kiểu tiếng Anh, tổng đài 1800/1900, số tài khoản; tập test v3 mới | #7 |
| Dọn thư mục | Xóa ~2,2 GB file cục bộ không dùng (chi tiết ở mục 8) | — (không đổi git) |

Model PERSON tiếng Việt tự train đã thử **ba lần** và đều không được dùng:
1. Chỉ dữ liệu tổng hợp: F1 tên người trên dev 85,7%, quy tắc đạt 96,6%.
2. Dữ liệu tổng hợp đa dạng hơn: thua quy tắc trên cả ba tập dev.
3. Văn bản viết tay, kiểm định chéo 3 fold: model thêm 40 nhận nhầm mà không giảm bỏ sót.

Kết quả lưu ở `reports/vi/model_experiment.json` và `reports/vi/cv_experiment.json`.

## 4. Quy trình đánh giá (quan trọng)

1. **Tập test được viết và khóa manifest trước khi chỉnh.** Lệnh khóa là `backend/scripts/vi/build_eval_sets.py`; lệnh `--check` xác nhận file không bị sửa.
2. **Chỉ chỉnh trên dữ liệu phát triển.** Engine được chốt bằng một commit riêng rồi mới chấm test, và chỉ chấm một lần.
3. **Sau khi chấm, tập test thành dữ liệu phát triển.** Báo cáo đánh dấu tập đó là "đã xem", không còn là ước lượng độc lập.

| Tập | Văn bản | Vai trò hiện tại |
|---|---:|---|
| `vi_dev_v1`, `vi_dev_v2`, `mixed_dev_v1` | 40 / 20 / 30 | dữ liệu phát triển |
| `vi_test_v1`, `mixed_test_v1` | 127 / 40 | đã xem (test v4) |
| `vi_test_v2`, `mixed_test_v2` | 380 / 160 | đã xem (test v4.1), thành dữ liệu phát triển cho v4.2 |
| `vi_test_v3`, `mixed_test_v3` | 248 / 191 | test v4.2, khóa ở commit `480f4fc`, **nay cũng đã xem** |
| Holdout tiếng Anh v3 | 3.000 | chỉ dùng kiểm tra hồi quy |

**Lần cải tiến tiếp theo cần một tập test mới.** Tốt nhất là văn bản tiếng Việt thật, đã bỏ thông tin thật và gán nhãn tay.

Trang Đánh giá chỉ hiện số liệu khi `reports/current/evaluation.json` khớp phiên bản quy tắc, hash mã nguồn engine, model và manifest dữ liệu. CI chặn khi báo cáo không khớp, hoặc khi F1 tiếng Anh giảm quá 0,5 điểm so với v3.

## 5. Kiến trúc và file chính

```
backend/app/
  main.py               API: /health /analyze /extract /annotate /render /export /evaluation /examples
  documents.py          trích xuất TXT/DOCX/PDF trong RAM, OCR Tesseract tùy chọn
  export.py             DOCX đã che (thay theo run) và PDF đã che dạng ảnh (pypdfium2)
  evaluation_report.py  trả báo cáo chỉ khi khớp engine
  nlp/engine.py         NFC → định tuyến ngôn ngữ → model EN + quy tắc VI → sửa ranh giới → làm sạch tên → danh sách, lặp lại
  nlp/rules_vi.py       tên, số điện thoại, định danh tiếng Việt
  nlp/addresses.py      địa chỉ
  nlp/span_resolver.py  ưu tiên EMAIL > định danh > PHONE > ADDRESS > PERSON
  nlp/pseudonymizer.py  nhãn thay thế, che một phần, giá trị giả
backend/scripts/
  evaluate_current.py   chấm engine đang chạy, ghi reports/current/evaluation.json
  vi/                   build_eval_sets, generate_training, train_vi, cv_experiment
  v3/                   pipeline train tiếng Anh v3, check_quality_gate.py
frontend/src/           Workspace, DocumentView, Inspector, Evaluation
data/eval/              tập đánh giá viết tay (.src.txt, .jsonl, manifest)
reports/                current/, v3/, vi/, screenshots/
docs/                   README, project_report, user_guide, api, architecture, script thuyết trình, research/pdf_redaction.md
```

## 6. Cách chạy

```powershell
# Chạy app (build giao diện rồi mở server)
run_local\start_app.bat
# hoặc
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open

# Khởi động lại server đang chạy
run_local\restart_app.bat

# Chấm lại engine (cần data/benchmark/v3/holdout.jsonl)
.\.venv\Scripts\python.exe backend\scripts\evaluate_current.py
.\.venv\Scripts\python.exe backend\scripts\v3\check_quality_gate.py

# Kiểm thử
.\.venv\Scripts\python.exe -m pytest
cd frontend; npm test; npx playwright test
```

**OCR là tùy chọn.** Máy chưa cài Tesseract nên PDF scan chưa đọc được. Hướng dẫn cài nằm trong `docs/user_guide.md`, mục "PDF scan và OCR".

## 7. Quy trình làm việc đã dùng

- Phiên Claude làm việc trên bản sao trong cloud, tạo bản patch (`git diff --binary`) rồi chép vào `run_local\` trên máy.
- File `.bat` trên máy áp patch, commit, push nhánh và cài thư viện. File này được chạy bằng cách bấm đúp trong File Explorer.
- PR được tạo, comment và merge trên GitHub qua trình duyệt tích hợp, sau khi CI xanh.
- Khi xóa file trên máy, Claude phải xin quyền xóa qua hộp hỏi của máy.

## 8. Tình trạng thư mục trên máy (sau khi dọn)

**Đã giữ:**
- Môi trường và model: `.venv`, `artifacts\ner` (model đang dùng), `artifacts\history` (model v2 để so sánh), các file manifest, kết quả thí nghiệm v3 (`result.json`).
- Dữ liệu: `data\raw\...\data` (Parquet gốc), `data\benchmark\v3\{holdout,train,validation}.jsonl`, `data\eval`, `data\demo`.
- Hai thư mục CSV dataset để demo: `data\raw\nemotron-pii\csv` và `data\benchmark\v3\csv`.
- `frontend` (gồm `node_modules`, `dist`), `docs`, `reports`.
- `run_local\start_app.bat`, `restart_app.bat`, `logs\`.

**Đã xóa** (không file nào git đang theo dõi):
- Thư mục và cache: `notices`, mọi `__pycache__`, `.pytest_cache`, `frontend\test-results`.
- Model cũ: model chạy thử, `model-best` của từng thí nghiệm v3, pretrain và vectors của v3.
- Dữ liệu tạm: `data\processed`, `data\pretrain`, shard train, dữ liệu benchmark v2.
- Bản đóng gói và môi trường phụ: `releases`, `.venv-cpu`.
- File trong `run_local`: snapshot `.tgz`, patch, script push/train cũ.

**Cần lưu ý:**
- Thư mục trên máy đang ở nhánh `feat/v4.2-names-test-v3`, nội dung giống `main`. Trước khi làm việc mới, chạy `git checkout main` rồi `git pull`.
- Muốn đóng gói lại file ZIP demo (`package_demo.py`) phải tạo lại `.venv-cpu`.
- Muốn train lại model tiếng Anh phải tạo lại shard, corpus pretrain và vectors bằng các script trong `backend/scripts/v3/` (xem `docs/training_v3.md`).

## 9. Giới hạn đã biết

- **Dữ liệu đánh giá:** dữ liệu tiếng Anh là synthetic từ một nguồn. Các tập tiếng Việt do cùng một tác giả AI viết, cũng là tác giả quy tắc, nên kết quả có thể lạc quan.
- **Tên người:** tên trong tin nhắn trộn bị sót khoảng 23% (tên một âm tiết không có tín hiệu, tên nước ngoài lạ).
- **Địa chỉ:** F1 70% trên tiếng Việt, 56% trên văn bản trộn; hay sót khi không có số nhà.
- **Chưa nhận diện:** ngày sinh, mật khẩu, mã OTP, biển số.
- **Xuất PDF:** PDF che dạng ảnh không tìm kiếm được chữ và không che được chữ nằm sẵn trong ảnh. Bản scan chỉ xuất được `.txt`.
- Người dùng vẫn cần tự đọc lại bản đã che trước khi chia sẻ.

## 10. Việc nên làm tiếp

1. Gán nhãn 200–300 đoạn văn bản tiếng Việt thật (đã bỏ thông tin thật) làm tập test độc lập.
2. Thử lại model tiếng Việt khi đã có dữ liệu thật.
3. Cải thiện địa chỉ không có số nhà và tên một âm tiết trong chat.
4. Dùng vị trí chữ của OCR để xuất PDF scan đã che.
5. Cập nhật `docs/defense_qa_v3.md` theo số liệu v4.2 nếu cần dùng khi bảo vệ.

## 11. Tài liệu tham khảo trong repo

- `docs/README.md`: tổng quan, kết quả, cách cài đặt.
- `docs/project_report.md`: báo cáo đồ án; mục 10 là v4, 11 là v4.1, 12 là v4.2, 13 là giới hạn.
- `docs/user_guide.md`, `docs/api.md`, `docs/architecture.md`.
- `docs/presentation_script.md`, `docs/presentation_script_en.md`: script thuyết trình.
- `reports/vi/v4_1_test_v2.json`, `reports/vi/v4_2_test_v3.json`: so sánh giữa các phiên bản.

## 12. Cập nhật giao diện — Mono Ink trắng và gọn

Người dùng đã duyệt thiết kế Mono Ink trắng và gọn. Frontend hiện áp dụng nền trắng, chữ/nút `#18181B`, chữ phụ `#52525B`, vùng chọn `#F5F5F5`, font Segoe UI/system và spacing chung trên mọi trang/lớp nổi. Danh sách rà soát chuyển sang trái; CTA xuất nằm ở header; giảm các hàng và khoảng đệm thừa. Trang đánh giá và luồng xuất dùng cùng hệ thị giác.

Chi tiết thiết kế và nghiệm thu nằm ở `docs/UI_UX_REDESIGN_PLAN.md`, mục 15; ảnh tại `reports/screenshots/mono-ink/`. Frontend unit 17/17 và E2E 17/17 qua, gồm responsive và axe. Hai gói font không dùng đã được gỡ. Đây là thay đổi frontend; không sửa các thay đổi engine/config/báo cáo hiện có trong worktree.
