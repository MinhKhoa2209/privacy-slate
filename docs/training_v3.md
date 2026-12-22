# Huấn luyện và đánh giá v3 (tự train)

Ràng buộc: mọi trọng số do nhóm tự học trên Nemotron-PII đã pin. Không dùng transformer, word vectors hay pipeline `en_core_web_*` có sẵn. Cấu hình và quy tắc chọn: `configs/v3/`. Phần tiếng Việt và tài liệu (v4) xem [báo cáo đồ án](project_report.md).

## Thứ tự chạy

| Bước | Lệnh | Đầu ra |
|---|---|---|
| 0. Khóa holdout (đã làm, không chạy lại) | `python backend/scripts/v3/reserve_holdout.py --verify` | `artifacts/v3/holdout_manifest.json` |
| 1. Dữ liệu train/validation | `python backend/scripts/v3/prepare_data.py` | `artifacts/v3/split_manifest.json` |
| 2a. Corpus không nhãn | `python backend/scripts/v3/build_pretrain_corpus.py --format tokens` | `artifacts/v3/vectors_corpus_manifest.json` |
| 2b. Word vectors tự train | `python backend/scripts/v3/train_vectors.py` (cần `gensim`) | `artifacts/v3/vectors/` |
| 3. Thí nghiệm E0–E8 trên GPU | `.venv\Scripts\python.exe backend\scripts\v3\run_experiments.py` | `artifacts/v3/experiments/`, `artifacts/v3/runs/` |
| 4. Chọn hậu xử lý | `python backend/scripts/v3/select_policy.py <run>/val_predictions.json` | `reports/v3/policy_selection.json` |
| 5. Đưa model vào app | `python backend/scripts/v3/promote_model.py <run> reports/v3/policy_selection.json` | `artifacts/ner/`, `configs/rules.json` |
| 6. Chấm holdout một lần | `python backend/scripts/v3/evaluate_holdout.py --e0 <E0 run> --ablation <runs...>` | `reports/v3/final_report.json` |

Runner chạy tiếp được nếu bị ngắt: run nào đã có `result.json` thì được bỏ qua, run dở dang thì chạy lại. Trên Windows, runner giữ máy không ngủ trong lúc chạy. Kiểm tra nhanh toàn bộ chuỗi bằng CPU: `run_experiments.py --smoke`.

## Quy tắc chọn

`configs/v3/selection_rule.json`, khai báo trước khi chạy:

- Chỉ dùng validation v3 (3.000 document, mỗi UID một document).
- Một thành phần được giữ nếu F1 micro trung bình qua 3 seed (42, 43, 44) tăng ít nhất 0,1 điểm và Recall giảm không quá 0,1 điểm.
- Hậu xử lý được chọn theo kiểu tham lam từng bước với cùng quy tắc.
- Holdout v3 chỉ được đọc bởi `evaluate_holdout.py`, sau khi đã đóng băng model, rule và policy. Script từ chối chấm lại nếu hệ thống đóng băng đã thay đổi.

## Thứ tự thí nghiệm

E0 (công thức v2 trên 6k document v3) → E1 (learning curve 6k/12k/25k/50k/full) → E2 (nhãn phụ) → E5 (sàng lọc kiến trúc trên 25k, rồi chạy full) → E3 (vectors) → E4 (tự pretrain tok2vec) → E6 (warmup + giảm LR, batch tăng dần, averaging) → E7 (augmentation) → E8 (huấn luyện beam). Mỗi bước so với cấu hình tốt nhất hiện tại.

## Lưu ý đã kiểm chứng

- Mỗi UID trong nguồn có hai biến thể (us/intl). Mọi split đều rời nhau theo UID.
- Official test có mật độ PERSON khoảng 0,98/document, so với khoảng 0,65 ở official train. Vì vậy validation (lấy từ train) và holdout (lấy từ test) có phân bố khác nhau.
- Giải mã beam trên model train greedy cho xác suất sai lệch, nên không dùng làm confidence.
- `spacy pretrain` bỏ qua tham số `limit` của reader.
