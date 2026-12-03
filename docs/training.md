# Dataset và training GPU

Chạy tại `D:\Documents\NLP\privacy-slate`, dùng Python của `.venv`.

```powershell
.\.venv\Scripts\python.exe backend\scripts\fetch_dataset.py
.\.venv\Scripts\python.exe backend\scripts\audit_dataset.py
.\.venv\Scripts\python.exe backend\scripts\prepare_training.py
```

Các bước trên đã chạy thành công. Downloader bỏ qua file đã đúng checksum. Audit kiểm tra toàn bộ 200.000 bản ghi; giữ raw nguyên gốc. `spans` nguồn là chuỗi Python literal, đọc qua `ast.literal_eval` sau khi thử JSON; không dùng `eval`.

Chuẩn bị mặc định 6.000 train / 1.000 validation / 1.000 test, seed 42. Train/validation lấy từ official train, test từ official test. Dedup UID và hash văn bản chuẩn hóa case/whitespace xảy ra trước split; ưu tiên official train khi trùng. Bộ lấy mẫu hash-ranked có pool tối đa 3 lần số lượng cần. Loại toàn bộ document có span không strict-align với tokenizer; không mở rộng boundary để làm khớp gold. Giữ mẫu không có 3 loại entity để học âm tính.

Training chính thức:

```powershell
.\.venv\Scripts\python.exe backend\scripts\train_ner.py --device gpu
```

Mặc định từ `configs/ner_training.json`: blank English NER, 3 nhãn, batch 4.000 tokens, dropout 0,2, learning rate 0,001, tối đa 30 epoch, early stopping patience 5. Batch tăng từ 1.000 sau khi đo thông lượng trên 192 mẫu train; số đo thử nằm trong `reports/training_throughput.json`. Đây là lựa chọn theo thời gian chạy, không phải theo kết quả test. Chọn model-best theo exact-span micro F1 trên validation, không dùng test để chọn model. spaCy tạo representation/tok2vec và NER từ đầu, không tải pretrained weights. Mức tăng nhỏ dưới 0,001 vẫn lưu best nhưng tính vào patience; lịch sử giữ đủ loss/metric/thời gian từng epoch.

`model-best/config.cfg` lưu kiến trúc để load model. Các trường `[training]` trong đó là mặc định spaCy CLI, không phải thông số custom loop đang dùng. Đọc `training_manifest.json` để lấy seed/dropout/batch/early stopping thực tế; chạy `train_ner.py` để tái lập, không đưa config checkpoint trực tiếp vào `spacy train` rồi coi là cùng protocol.

Trên RTX 3050 4 GB, nếu OOM giảm batch:

```powershell
.\.venv\Scripts\python.exe backend\scripts\train_ner.py --device gpu --batch-tokens 500 --output artifacts/ner-run-02
```

Một document dài vẫn là batch riêng; token budget không tự cắt document hoặc annotation. Nếu một document vượt VRAM, cần thiết kế chunking giữ offset và audit lại, không sửa gold âm thầm. Khi đã có manifest run cũ, script yêu cầu output mới thay vì ghi đè. Run lỗi chưa có manifest có thể để lại partial checkpoint; API vẫn từ chối.

Sau training chính thức, benchmark riêng:

```powershell
.\.venv\Scripts\python.exe backend\scripts\evaluate.py
.\.venv\Scripts\python.exe backend\scripts\report_training.py
```

Đánh giá regex, NER, hybrid trên cùng 1.000 test, exact start/end/label, theo từng nhãn và micro. Checkpoint và split checksums phải khớp. Metric có mẫu số bằng 0 là `null`; không điền số giả.

Đánh giá còn ghi lỗi bỏ sót/boundary/nhãn, tỷ lệ gold chưa che hết khi chọn toàn bộ spans và ví dụ synthetic trong `artifacts/error_examples.json`. Script report tạo `reports/training_evaluation.md`, cập nhật model card và vẽ biểu đồ PNG/SVG. Sau khi đã xem test, không sửa rule từ những lỗi đó rồi coi kết quả trên cùng tập là đánh giá độc lập mới.

Nếu dùng output khác, truyền `--model artifacts/ner-run-02/model-best` cho evaluate, và đặt `$env:PRIVACY_SLATE_MODEL_PATH = 'D:\Documents\NLP\privacy-slate\artifacts\ner-run-02\model-best'` trước khi chạy API.

Đã chạy thử pipeline GPU trên **16 mẫu train thật, 8 validation, 1 epoch**, lưu riêng `artifacts/ner-smoke/`. Đây chỉ kiểm tra đọc DocBin → update GPU → lưu checkpoint; chưa đủ học model hay đánh giá chất lượng. API từ chối checkpoint có `purpose: environment_smoke`.

Có thể chạy lại smoke ở output mới:

```powershell
.\.venv\Scripts\python.exe backend\scripts\train_ner.py --device gpu --smoke --train-limit 16 --validation-limit 8 --max-epochs 1 --output artifacts/ner-smoke-02
```

GPU có thể không nhanh hơn CPU trên bộ dữ liệu/batch rất nhỏ. Cảnh báo CUDA_PATH hiện có không chặn smoke; dựa vào kết quả GPU ops, checkpoint và loss hữu hạn. Seed + pinned split hỗ trợ tái lập, nhưng không bảo đảm bit-identical giữa các GPU/runtime.
