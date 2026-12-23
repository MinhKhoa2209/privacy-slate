# Bàn giao

Cập nhật 24/12/2026. Repo: https://github.com/MinhKhoa2209/privacy-slate. Thư mục trên máy: `D:\Documents\NLP\privacy-slate`.

## Trạng thái

- Engine `privacy-slate-rules-v5.1`, model `ner-dc8a91bbf473`, chín loại thông tin, chỉ tiếng Anh.
- F1 97,83% trên holdout v5 (chấm một lần). Holdout này **đã được xem**, nên từ nay chỉ dùng để kiểm tra hồi quy.
- Bản song ngữ Việt – Anh: tag `v4.2.1-bilingual`.

## Chạy trên máy

| Việc | Cách làm |
|---|---|
| Mở ứng dụng | Nhấp đúp `run_local\start_app.bat` |
| Khởi động lại sau khi đổi code | Nhấp đúp `run_local\restart_app.bat` |
| Kiểm tra nhanh các tệp mẫu | `.\.venv\Scripts\python.exe backend\scripts\check_samples.py` |

## Quy tắc cần giữ

1. Đổi bất cứ gì trong `backend/app/nlp` hoặc `configs/rules.json` thì phải chạy lại `evaluate_current.py`. Nếu không, trang Evaluation ẩn số liệu và CI báo lỗi.
2. Chỉ chỉnh model và luật trên validation. Muốn công bố kết quả mới phải tạo và khóa một tập kiểm tra mới trước.
3. `artifacts/ner/model-best` phải khớp với `training_manifest.json`; sửa một byte là ứng dụng từ chối nạp.

## Không có trong Git

Dataset gốc, các tệp train/validation/holdout, vector từ, trọng số của các lần train không được chọn. Tất cả tạo lại được theo [development](development.md). Thư viện GPU trong `.venv` chỉ cần khi train.

## Tài liệu

- [Báo cáo đồ án](project_report.md), [kịch bản tiếng Việt](presentation_script.md), [kịch bản tiếng Anh](presentation_script_en.md), [hỏi đáp bảo vệ](defense_qa.md)
- [Kết quả v5](reports/training_evaluation_v5.md), [model card](reports/model_card.md), [dataset card](reports/dataset_card.md)
