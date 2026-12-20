# Privacy Slate — Kế hoạch nâng cấp v3

> ✅ **Trạng thái 20/12/2026: đã hoàn thành theo phương án tối giản** (điều chỉnh 19/12, ghi trong `configs/v3/selection_rule.json`): E5 (lưới kiến trúc), E8 (beam), E9 (ensemble), nhãn mở rộng trên UI (P7.2) và phím tắt điều hướng span không thực hiện. Kết quả: [README](README.md), [training_evaluation_v3.md](reports/training_evaluation_v3.md).

> **Ràng buộc chốt:** model phải do nhóm **tự train**. Không dùng trọng số pretrained bên ngoài (transformer, word vectors, `en_core_web_*`). Mọi bước "pretrain" trong kế hoạch này đều tự học trên corpus Nemotron-PII đã pin.
>
> **Ngày lập:** 18/12/2026 · **Baseline:** `ner-6e39eb3b0f24` + policy `phone_context` (rules v2)
>
> **Mục tiêu:**
> 1. Tăng exact micro F1 và Recall một cách **có thể chứng minh**, kèm khoảng tin cậy.
> 2. Mở rộng sản phẩm thành công cụ rà soát PII toàn diện hơn.
> 3. Giữ đầy đủ tính tái lập, provenance và quyền riêng tư như v2.

---

## Mục lục

1. [Hiện trạng và chẩn đoán](#1-hiện-trạng-và-chẩn-đoán)
2. [Nguyên tắc bắt buộc](#2-nguyên-tắc-bắt-buộc)
3. [Phase 0 — Giao thức đánh giá v3](#phase-0--giao-thức-đánh-giá-v3)
4. [Phase 1 — Dữ liệu](#phase-1--dữ-liệu)
5. [Phase 2 — Tự pretrain trên corpus của mình](#phase-2--tự-pretrain-trên-corpus-của-mình)
6. [Phase 3 — Kiến trúc và quy trình train](#phase-3--kiến-trúc-và-quy-trình-train)
7. [Phase 4 — Hậu xử lý và rule](#phase-4--hậu-xử-lý-và-rule)
8. [Phase 5 — Chọn model, ensemble, confidence, đánh giá cuối](#phase-5--chọn-model-ensemble-confidence-đánh-giá-cuối)
9. [Phase 6 — Backend, API và refactor code](#phase-6--backend-api-và-refactor-code)
10. [Phase 7 — Frontend và tính năng sản phẩm](#phase-7--frontend-và-tính-năng-sản-phẩm)
11. [Phase 8 — Kiểm thử, CI và quality gate](#phase-8--kiểm-thử-ci-và-quality-gate)
12. [Phase 9 — Đóng gói, tài liệu, bảo vệ](#phase-9--đóng-gói-tài-liệu-bảo-vệ)
13. [Lộ trình, phụ thuộc và ước lượng](#13-lộ-trình-phụ-thuộc-và-ước-lượng)
14. [Rủi ro và cách giảm](#14-rủi-ro-và-cách-giảm)
15. [Definition of Done v3](#15-definition-of-done-v3)
16. [Phụ lục](#16-phụ-lục)

---

## 1. Hiện trạng và chẩn đoán

### 1.1. Baseline (holdout v2: 1.000 document, 1.781 gold)

| Engine | Precision | Recall | F1 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| Regex v2 | 99,03% | 34,36% | 51,02% | 612 | 6 | 1.169 |
| NER | 96,16% | 91,30% | 93,66% | 1.626 | 65 | 155 |
| **Hybrid v2** | **96,46%** | **91,80%** | **94,07%** | 1.635 | 60 | 146 |

Trên validation (1.000 document), hybrid `phone_context` đạt P 95,14% / R 93,75% / F1 94,44%.

### 1.2. Lỗi theo nhãn (hybrid v2, holdout v2)

| Nhãn | TP | FP | FN | Precision | Recall | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| PERSON | 933 | 45 | 121 | 95,40% | 88,52% | FN gồm 112 bỏ sót + 9 sai biên |
| EMAIL | 468 | 0 | 3 | 100% | 99,36% | Gần trần; vài FN là gold đáng ngờ ("via email") |
| PHONE | 234 | 15 | 22 | 93,98% | 91,41% | Một phần FP là **số fax**, gold không gán là PHONE |

**Kết luận:** PERSON chiếm 166/206 lỗi (khoảng 80%) — 121 FN và 45 FP. Mọi cải tiến phải ưu tiên PERSON.

### 1.3. Dạng lỗi lặp lại (quan sát từ `artifacts/error_examples.json`)

| Dạng lỗi | Ví dụ | Hướng xử lý |
|---|---|---|
| Bỏ sót tên trong form/bảng | `Print Name: Simone Ellerman`, `Member Name: Tumur Tumen` | Thêm dữ liệu, nhãn phụ, rule theo nhãn trường (P4.2) |
| Bỏ sót lần nhắc lại | "Tumur had a great workout…" | Lan truyền tên trong tài liệu (P4.1) |
| FP từ viết hoa đầu câu | "Tomorrow", "Deliverables" | Thêm dữ liệu, feature SHAPE, hard negative (P3.4) |
| FP địa danh | "Minneapolis", "Berkeley" | Train nhãn phụ CITY/STATE (P1.3) |
| Lệch quy ước biên | gold "Dr. Smith", "Nurse Lee" | Đã chốt: danh xưng nằm ngoài tên (P0.2); đo thêm metric overlap |
| PHONE quốc tế bị sót | `+33 2 41 35 82 24`, `+18033966611` | Augmentation (P3.4), rule v3 (P4.4) |
| Số fax | `Fax Number: 448-519-8772` | Đã chốt: gộp fax vào PHONE (P0.2) |

> ⚠️ Các ví dụ trên lấy từ holdout v2. Vì đã xem chúng, **holdout v2 không còn dùng để báo cáo kết quả cuối của v3**. Xem Phase 0.

### 1.4. Tài nguyên chưa khai thác

- **Dữ liệu có nhãn:** mới dùng 6.000/49.149 document sạch của official train (khoảng 12%). Trong số đó có 21.347 document không chứa entity P0 — nguồn negative tốt cho Precision.
- **Nhãn phụ:** nguồn có hơn 55 nhãn, ví dụ ở official train: `company_name` 85.441, `date` 77.130, `city` 19.313, `street_address` 16.830, `fax_number` 7.357. Hiện tất cả bị bỏ trong `backend/data.py`.
- **Văn bản không nhãn:** khoảng 200.000 bản ghi raw dùng được cho self-supervised pretraining.
- **Bản ghi bị loại:** 9.128 bản ghi train bị loại toàn bộ chỉ vì **một** span sai substring, kể cả khi span sai thuộc nhãn ngoài P0.
- **Độ ổn định:** validation F1 dao động 92,1–94,0% giữa các epoch 2–12 với learning rate cố định. Validation 1.000 document còn nhiễu và chưa có LR decay.

---

## 2. Nguyên tắc bắt buộc

1. **Không tối ưu trên tập dùng để báo cáo.** Mọi lựa chọn (siêu tham số, policy, rule, ngưỡng, epoch) chỉ dựa trên **train/validation**. Holdout v3 chỉ chấm **một lần** sau khi khóa toàn bộ.
2. **Không dùng trọng số bên ngoài.** Mọi checkpoint, vector và tok2vec pretrain phải có manifest ghi `initialization` và corpus nguồn.
3. **Mọi so sánh dùng nhiều seed** (tối thiểu 3) và **paired bootstrap CI**. Không kết luận "tốt hơn" khi CI của chênh lệch chứa 0.
4. **Ablation tích lũy:** mỗi thay đổi là một thí nghiệm có ID, đo riêng phần đóng góp.
5. **Provenance như v2:** hash của split, source, rules và checkpoint. Report bị đánh dấu stale khi bất kỳ hash nào đổi.
6. **Không sửa gold của holdout.** Được phép làm sạch **train** bằng quy tắc khai báo trước (P1.5).
7. **Quyền riêng tư không đổi:** không log văn bản, không gọi dịch vụ ngoài, inference CPU offline.

---

## Phase 0 — Giao thức đánh giá v3

### P0.1. Tạo và khóa holdout v3

> ✅ **Đã khóa 18/12/2026.** `artifacts/v3/holdout_manifest.json`, SHA-256 `fac01442…c00f`, 3.000 document / 3.000 UID, 5.433 gold (PERSON 2.939, EMAIL 1.581, PHONE 913, trong đó 199 fax đã map sang PHONE), 819 document không có entity chính, us 1.527 / intl 1.473. Script: `backend/scripts/v3/reserve_holdout.py` (`--verify` để dựng lại và đối chiếu). Phát hiện khi tạo:
> - **Mỗi UID có 2 biến thể** (us/intl) với văn bản khác nhau nhưng cùng kịch bản và mã định danh. Audit v1 tính bản thứ hai là "trùng". Holdout lấy tối đa 1 document mỗi UID. **Hệ quả cho P1.6: train/validation phải chia theo UID** (hai biến thể luôn nằm cùng phía).
> - Không có document trùng group hay gần trùng (Jaccard ≥ 0,8) giữa official test và official train. Đối chứng dương bắt đủ 17/17 ca. Jaccard lớn nhất trong 500 mẫu so với train là 0,42.
> - Policy v3 chỉ loại 260 bản ghi official test vì span chính sai, so với 9.973 bản ghi bị loại theo policy v1.

- **Nguồn:** pool sạch của official test (49.253 document).
- **Loại trừ:** UID và group của test v1, holdout v2, train/validation v1 và mọi split mới của v3.
- **Kích thước:** **3.000 document** (thay vì 1.000) để CI hẹp hơn. Giữ tỷ lệ document không có entity P0 tự nhiên.
- **Chống near-duplicate:** tính MinHash trên shingle 5-gram từ đã chuẩn hóa. Loại document holdout có Jaccard ≥ 0,8 với bất kỳ document train/validation nào. Ghi số bị loại vào manifest.
- **Strict alignment:** giữ như v2 với tokenizer **cuối cùng** của v3. Nếu tokenizer đổi ở P1.4, phải tạo lại holdout bằng cùng seed rồi khóa lại **trước** khi chạy thí nghiệm.
- **Seed:** `fresh-v3-20261218`.
- **Đầu ra:**
  - `data/benchmark_v3/holdout.jsonl`
  - `artifacts/v3/holdout_manifest.json` (UID, group, SHA-256, số bị loại theo lý do, thời điểm khóa)
- **Script mới:** `backend/scripts/v3/reserve_holdout.py`. Script từ chối ghi đè nếu manifest đã tồn tại.

**Tiêu chí nghiệm thu:**
- [ ] Không giao UID/group với mọi tập khác (assert trong script và có test).
- [ ] Manifest commit **trước** mọi thí nghiệm train v3 (kiểm tra bằng thứ tự commit/thời điểm).

### P0.2. Chốt quy ước nhãn (`configs/v3/label_policy.json`)

| Quyết định | Phương án **đã chốt** (18/12/2026) | Lý do (số liệu từ official train raw và split train/validation v1; không dùng holdout) |
|---|---|---|
| `fax_number` | **Gộp vào PHONE** (mapping v2) | Fax cũng là số liên lạc cần che. 7.357 span fax (so với 25.012 phone), 100% có ≥ 7 chữ số, cùng định dạng với phone. Ranh giới fax/phone trong nguồn không phân biệt được bằng hình thức: 1.287 span fax không có cue nào trong 30 ký tự trước, 446 span fax chỉ có cue kiểu phone, 219 span phone có cue "fax" ngay trước. Gộp lại sẽ bỏ một ranh giới nhiễu và thêm khoảng 7k ví dụ PHONE |
| Danh xưng (Dr., Mr., Ms., Nurse…) | **Không tính là một phần của tên** | Quy ước nguồn gần như luôn để danh xưng ngoài span: train v1 có 73 PERSON có danh xưng đứng ngay trước nhưng nằm ngoài span, chỉ 2 span có danh xưng bên trong; validation v1 là 5 và 0. Các gold kiểu "Dr. Smith" là ngoại lệ hiếm. Về riêng tư, danh xưng không định danh người; output `Dr. [PERSON_1]` còn giữ ngữ cảnh vai trò |

Hệ quả:
- Không mở rộng span sang danh xưng (P4.3 chỉ còn cắt dấu câu ở biên).
- P1.5 thêm quy tắc: cắt danh xưng ở đầu gold PERSON trong train/validation (khoảng 2 span).
- Holdout v3 giữ nguyên gold. Các ca gold có danh xưng được tính là lỗi biên trong exact metric và được phản ánh qua metric overlap.
- Tùy chọn sản phẩm sau này (P7): checkbox "che cả danh xưng", chỉ là tùy chọn render, không thay đổi model.
| Nhãn phụ khi train | Xem P1.3 | Giúp phân biệt PERSON với địa danh/công ty |
| Nhãn phục vụ (serving) | PERSON, EMAIL, PHONE (+ nhãn mở rộng ở P7, nếu đạt ngưỡng) | Giữ contract API cũ, mở rộng có kiểm soát |

> Gộp fax làm thay đổi định nghĩa bài toán, nên **kết quả v3 không so trực tiếp với v2** nếu không tính lại baseline theo mapping mới. Phải chạy lại baseline (E0) với mapping v2 trên holdout v3.

### P0.3. Bộ metric v3 (`backend/evaluation_v3.py`)

| Metric | Mục đích |
|---|---|
| Exact micro/per-label P/R/F1 | Giữ tương thích v1/v2 |
| **F2** (β=2) | Ưu tiên Recall cho bài toán riêng tư |
| Overlap/token-level P/R/F1 | Tách lỗi biên khỏi lỗi bỏ sót |
| Masking leakage: % entity gold không được che hết, % ký tự gold còn lộ, % document còn PII | Metric hướng sản phẩm (đã có trong v2, đưa lên chính) |
| **Bootstrap 95% CI** theo document (1.000 lần lấy mẫu) | Độ bất định |
| **Paired bootstrap** cho chênh lệch giữa hai engine | Kiểm định cải tiến |
| Lát cắt: `locale` (us/intl), structured/unstructured (`document_format`), `domain`, độ dài, document có/không có entity | Tìm điểm yếu |
| Mean ± std qua seed | Độ ổn định train |

**Quy tắc chọn (khai báo trước, ghi vào `configs/v3/selection_rule.json`):**
> Chọn cấu hình có **validation exact micro F1 trung bình qua seed cao nhất** trong số cấu hình có **Recall trung bình ≥ Recall của baseline E0 trên validation**. Hòa thì chọn latency CPU thấp hơn.

### P0.4. Tái lập baseline đa seed (E0)

- Train lại config hiện tại (6.000 document, seed 42/43/44) với mapping v2.
- Đo trên validation v3 và lưu kết quả. Chưa chấm holdout.
- Mục đích: có mean ± std thật của baseline, để biết chênh lệch bao nhiêu là nhiễu.

---

## Phase 1 — Dữ liệu

### P1.1. Xử lý lại raw, giữ toàn bộ nhãn (`processed v2`)

- Sửa `backend/data.py` → `normalize_record_v2`. Dữ liệu ra gồm:
  - `entities`: nhãn chính (PERSON/EMAIL/PHONE theo mapping v2)
  - `aux_entities`: nhãn phụ đã map
  - `dropped_spans`: span không hợp lệ kèm lý do
- **Không ghi đè** `data/processed/nemotron-pii/` của v2. Ghi vào `data/processed/nemotron-pii-v2/`.
- Cập nhật `artifacts/v3/preprocessing_audit.json` để đếm theo lý do.

### P1.2. Cứu bản ghi bị loại (policy khai báo trước)

| Trường hợp | Xử lý |
|---|---|
| Span sai thuộc nhãn chính (first/last name, email, phone, fax) | **Loại cả bản ghi** (giữ như v2, tránh dạy model coi PII là O) |
| Span sai chỉ thuộc nhãn ngoài phạm vi train | Giữ bản ghi, bỏ span sai |
| Span sai thuộc nhãn phụ đang train | Giữ bản ghi, bỏ span đó. Đánh dấu `aux_incomplete=true` và loại document khỏi loss nhãn phụ nếu cần |

**Tiêu chí nghiệm thu:** audit ghi rõ số bản ghi cứu được. Có test cho từng trường hợp.

### P1.3. Nhãn phụ (multi-label training, serve 3 nhãn)

Đề xuất nhóm nhãn phụ (`configs/v3/entity_mapping_v2.json`):

| Nhãn phụ | Gộp từ | Mục đích |
|---|---|---|
| `LOC` | city, county, state, country | Giảm FP PERSON với địa danh |
| `ORG` | company_name | Giảm FP PERSON với tên công ty |
| `ADDRESS` | street_address, postcode | Mở rộng sản phẩm (P7) |
| `DATE` | date, date_of_birth, date_time | Phân biệt ngày/số với PHONE |
| `ID` | ssn, account_number, customer_id, employee_id, medical_record_number, … | Phân biệt ID dạng số với PHONE |
| `USERNAME` | user_name | Phân biệt với PERSON/EMAIL |

- spaCy NER không cho span chồng nhau. Khi nhãn nguồn chồng nhau thì resolve theo ưu tiên: nhãn chính > nhãn phụ, span dài hơn trước. Đếm số span bị bỏ.
- Thí nghiệm **E2a** (chỉ LOC + ORG) và **E2b** (đầy đủ) để đo riêng tác động.
- `candidates_from_doc` đã lọc 3 nhãn khi serve, nhưng `ModelRegistry` hiện yêu cầu **đúng** 3 nhãn → sửa ở P6.1.

### P1.4. Tokenizer (ưu tiên thấp)

- Dữ liệu v2 cho thấy strict alignment chỉ loại 18 document train và 4 document test trong prefix mẫu, nên **tác động nhỏ**.
- Chỉ thêm infix/special case (`|`, `**`, `:` dính chữ) nếu audit trên dữ liệu đầy đủ cho thấy tỷ lệ loại > 1%.
- Nếu đổi tokenizer thì phải làm **trước** P0.1 (holdout phụ thuộc tokenizer).

### P1.5. Làm sạch train (chỉ train/validation, không đụng holdout)

Quy tắc khai báo trước:
- Gold EMAIL không có `@` → bỏ span (ví dụ "email provided", "via email").
- Gold PHONE có < 7 chữ số → bỏ span.
- Gold PERSON bắt đầu bằng danh xưng (Dr., Mr., Mrs., Ms., Miss, Prof., Nurse…) → cắt danh xưng khỏi span (theo P0.2).
- Ghi số span bị bỏ theo quy tắc vào manifest.

> Validation được làm sạch cùng quy tắc, và báo cáo cả bản sạch lẫn bản gốc. Holdout v3 **giữ nguyên gold**.

### P1.6. Split v3 (`backend/scripts/v3/prepare_splits.py`)

| Split | Nguồn | Kích thước |
|---|---|---|
| train_full | official train sạch, trừ validation | khoảng 45.000 |
| validation | official train sạch | **3.000** (tăng từ 1.000) |
| holdout v3 | official test sạch (P0.1) | 3.000 |

- **UID-disjoint** (mỗi UID có 2 biến thể us/intl; giữ cả hai biến thể cho train nhưng luôn cùng một split) và group-disjoint giữa các split.
- Tạo thêm các tập con lồng nhau 6k ⊂ 12k ⊂ 25k ⊂ full (cùng thứ tự hash-rank) cho learning curve.
- Manifest: `artifacts/v3/split_manifest.json`.

### P1.7. Learning curve (E1)

- Config baseline, 3 seed, train trên 6k/12k/25k/full. Đo validation F1/Recall.
- **Ước lượng thời gian:** v2 mất khoảng 80–92 giây/epoch với 6.000 document trên RTX 3050, nên toàn bộ dữ liệu (khoảng 7,5 lần) cần khoảng 10–12 phút/epoch với cùng kiến trúc.
- **Kết quả cần có:** biểu đồ `reports/v3/learning_curve.svg`. Nếu đường còn dốc ở full thì ưu tiên augmentation (P3.4).

---

## Phase 2 — Tự pretrain trên corpus của mình

### P2.1. Corpus không nhãn

- Lấy `text` từ toàn bộ 200.000 bản ghi raw, dedup.
- **Loại** mọi văn bản thuộc group của validation v3 và holdout v3 (kể cả near-duplicate theo MinHash).
- Lưu `data/pretrain/corpus.jsonl` (`{"text": ...}`) và `artifacts/v3/pretrain_corpus_manifest.json` (số document, số token, SHA-256, danh sách loại trừ).

### P2.2. Tự train static vectors (floret)

- Dùng thư viện `floret` (mã nguồn mở, không có trọng số sẵn). Train trên corpus P2.1, ví dụ mode floret, dim 100–300, minn 3, maxn 5, khoảng 50k–200k bucket.
- Chuyển sang spaCy: `python -m spacy init vectors en vectors.floret artifacts/v3/vectors --mode floret`.
- Manifest ghi `initialization: self_trained_on_nemotron_corpus`, kèm siêu tham số và SHA-256.
- Thí nghiệm **E3**: bật `include_static_vectors = true` trong `MultiHashEmbed`.

### P2.3. Self-supervised pretraining tok2vec (`spacy pretrain`)

- Objective `characters` (dự đoán ký tự đầu/cuối của từ), dùng chính kiến trúc tok2vec dự định dùng ở P3.2.
- Lệnh mẫu:
  ```powershell
  python -m spacy pretrain configs/v3/pretrain.cfg artifacts/v3/pretrain --gpu-id 0
  ```
- Dùng checkpoint `model{N}.bin` có loss validation pretrain tốt nhất. Nạp qua `[initialize] init_tok2vec`.
- Thí nghiệm **E4**.
- Lưu ý: kiến trúc tok2vec lúc pretrain phải **trùng** lúc train NER. Nên chốt width/depth (P3.2) trước khi pretrain, hoặc pretrain cho tối đa 2 cấu hình ứng viên.

---

## Phase 3 — Kiến trúc và quy trình train

### P3.1. Chuyển sang `spacy train` với config chuẩn

- Giữ `backend/scripts/train_ner.py` (custom loop) để tái lập v2.
- Thêm `backend/scripts/v3/train.py`: wrapper gọi `spacy train configs/v3/ner.cfg` rồi ghi `training_manifest.json` giống v2 (checksum, seed, split hash, versions, `initialization`).
- Lợi ích: hỗ trợ sẵn `init_tok2vec`, static vectors, LR schedule, batcher, `beam_ner`, parameter averaging, đánh giá theo bước.
- Scorer tùy chỉnh: đăng ký scorer exact-span micro F1 như v2 để `spacy train` chọn `model-best` theo đúng metric dự án.

### P3.2. Kiến trúc (lưới thí nghiệm E5)

```ini
[components.tok2vec.model]
@architectures = "spacy.Tok2Vec.v2"

[components.tok2vec.model.embed]
@architectures = "spacy.MultiHashEmbed.v2"
width = ${components.tok2vec.model.encode.width}
attrs = ["NORM", "PREFIX", "SUFFIX", "SHAPE"]
rows = [5000, 2500, 2500, 2500]
include_static_vectors = false   # E3: true

[components.tok2vec.model.encode]
@architectures = "spacy.MaxoutWindowEncoder.v2"
width = 96        # lưới: 96 / 192 / 256
depth = 4         # lưới: 4 / 6 / 8
window_size = 1
maxout_pieces = 3

[components.ner.model]
@architectures = "spacy.TransitionBasedParser.v2"
state_type = "ner"
hidden_width = 64   # lưới: 64 / 128
maxout_pieces = 2
use_upper = true
```

- Chạy lưới tối đa 6 cấu hình (không chạy full factorial), mỗi cấu hình 1 seed trên 25k document để sàng lọc. Hai cấu hình tốt nhất chạy lại 3 seed trên toàn bộ dữ liệu.
- Ghi cả latency CPU mỗi cấu hình (P5.4), vì width/depth lớn làm chậm inference.

### P3.3. Optimizer và lịch train

```ini
[training]
dropout = 0.2              # lưới: 0.1 / 0.2 / 0.3
patience = 3000            # theo bước
max_steps = 40000
eval_frequency = 500
accumulate_gradient = 1

[training.optimizer]
@optimizers = "Adam.v1"
grad_clip = 1.0
use_averages = true        # parameter averaging

[training.optimizer.learn_rate]
@schedules = "warmup_linear.v1"
warmup_steps = 500
total_steps = 40000
initial_rate = 0.001       # lưới: 0.0005 / 0.001 / 0.002

[training.batcher]
@batchers = "spacy.batch_by_words.v1"
discard_oversize = false
tolerance = 0.2

[training.batcher.size]
@schedules = "compounding.v1"
start = 1000
stop = 4000
compound = 1.001
```

Thí nghiệm **E6**: so LR cố định với warmup + linear decay. Kỳ vọng giảm dao động F1 giữa các lần đánh giá.

### P3.4. Augmentation và hard negative (chỉ trên train)

`backend/scripts/v3/augment.py` sinh **bản sao biến đổi** của document train, có seed và tỷ lệ cố định (ví dụ +20–30% dữ liệu):

| Kỹ thuật | Cách làm | Nhắm vào |
|---|---|---|
| Hoán đổi tên | Thay span PERSON bằng tên lấy từ **chính các span PERSON khác trong train** (tránh nguồn ngoài), cập nhật offset | Tên hiếm, tên nước ngoài |
| Lặp tên | Chèn câu ngắn nhắc lại first name đã có trong document | Bỏ sót lần nhắc lại |
| Định dạng PHONE | Viết lại số theo nhiều mẫu: `+CC x xx xx xx xx`, `+1XXXXXXXXXX`, `(xxx) xxx-xxxx`, `xxx.xxx.xxxx` | PHONE quốc tế |
| Biến đổi chữ hoa/thường | Một tỷ lệ nhỏ tên viết thường hoặc HOA toàn bộ | Độ bền với định dạng |
| Hard negative | Tăng trọng số lấy mẫu cho document chứa LOC/ORG/DATE gần đầu câu và document không có entity P0 | FP PERSON/PHONE |

- Thí nghiệm **E7**: có/không augmentation, 3 seed.
- **Quy tắc:** augmentation không bao giờ dùng văn bản từ validation/holdout.

### P3.5. Confidence cho span

Chọn một trong hai, quyết định bằng thí nghiệm **E8**:
- **`beam_ner`** (thay factory `ner`): beam search cho phép ước lượng xác suất span. Cần kiểm tra API lấy điểm của spaCy 3.8 đang khóa trước khi tích hợp.
- **`spancat`** song song với NER: trả điểm trong `doc.spans[key].attrs["scores"]`. Chỉ dùng làm điểm tin cậy, không thay NER.

**Tiêu chí:** F1 không giảm quá CI so với `ner` thường; có reliability diagram trên validation; latency trong ngân sách P5.4.

### P3.6. (Tùy chọn, thí nghiệm phụ) Transformer nhỏ train từ đầu

- BERT 4–6 lớp, hidden 256–384, MLM trên corpus P2.1, sau đó fine-tune token classification.
- Chỉ làm khi đã xong E1–E7 và còn thời gian. Kỳ vọng lợi ích không chắc chắn với khoảng 200k document và GPU 4 GB.
- Nếu làm thì báo cáo như một dòng ablation riêng.

---

## Phase 4 — Hậu xử lý và rule

Tất cả nằm trong `backend/app/nlp/postprocess.py`. Mỗi bước bật/tắt qua `configs/v3/rules.json`, có version, có test, và **chỉ chọn trên validation** (policy selection như v2, mở rộng).

### P4.1. Lan truyền tên trong tài liệu
- Gom các PERSON đã nhận diện (≥ 2 ký tự chữ, viết hoa chữ đầu).
- Tách thành full name và các thành phần (first/last), bỏ thành phần thuộc stoplist (Dr, Mr, The…) hoặc dài < 3 ký tự.
- Tìm mọi occurrence nguyên từ (word boundary, phân biệt hoa thường) chưa có span. Thêm span PERSON với detector `postprocess:propagation`.
- Không thêm nếu chuỗi trùng với span nhãn phụ LOC/ORG trong tài liệu.

### P4.2. Rule theo nhãn trường (form/bảng)
- Mẫu: `(Full |Print |Patient |Member |Employee |Client |Customer )?Name\s*[:|]\s*` theo sau là 1–4 token viết hoa → PERSON.
- Bảng Markdown: cột có header chứa "Name" → ô tương ứng là PERSON nếu là 1–4 token chữ.
- Chỉ thêm khi NER không có span nhãn khác ở vị trí đó.

### P4.3. Chuẩn hóa biên
- **Không** mở rộng PERSON sang danh xưng (đã chốt ở P0.2). Nếu model đôi khi đưa danh xưng vào span, cắt danh xưng ở đầu span.
- Cắt dấu câu thừa ở biên span.

### P4.4. Rules v3 cho PHONE/EMAIL
- PHONE: cue thêm `fax`, `fax number`, `facsimile`; định dạng quốc tế có khoảng trắng nhóm 1–4 chữ số; E.164 liền `+\d{10,15}`.
- Gộp `PHONE_CONTEXT` (detectors v1) và `PHONE_CUE` (policies v2) thành một nguồn duy nhất. Rule v1 chuyển sang `backend/app/nlp/legacy/` chỉ để tái lập.
- EMAIL: giữ guard v2.

### P4.5. Denylist FP (học từ train, không từ holdout)
- Tạo danh sách từ hay bị dự đoán nhầm PERSON **trên validation** (ví dụ từ viết hoa đầu câu). Chỉ dùng để chặn khi span là 1 token và không xuất hiện như PERSON trong gold train.
- Đây là bước dễ overfit nhất. Bắt buộc so có/không trên validation với paired bootstrap.

### P4.6. Policy selection v3
- Mở rộng `backend/scripts/select_policy.py` → `v3/select_policy.py`: thử tổ hợp các bước P4.1–P4.5 (tối đa khoảng 16 tổ hợp) trên validation, chọn theo `selection_rule.json`.
- Ghi `reports/v3/policy_selection.json`.

---

## Phase 5 — Chọn model, ensemble, confidence, đánh giá cuối

### P5.1. Ensemble seed (thí nghiệm E9)
- N = 3 (hoặc 5) model cùng cấu hình, khác seed. Vote theo span exact (start, end, label): giữ nếu ≥ k/N đồng ý.
- k là núm Precision/Recall: chọn trên validation theo quy tắc P0.3.
- Tỷ lệ vote k/N có thể dùng làm confidence nếu không dùng P3.5.
- Đổi lại latency tăng khoảng N lần → chỉ chọn nếu vẫn trong ngân sách P5.4.

### P5.2. Distillation (tùy chọn)
- Nếu ensemble tốt hơn rõ rệt nhưng quá chậm: dùng ensemble gán nhãn **phần document train chưa có nhãn phụ đầy đủ** hoặc augmentation, rồi train một model đơn trên nhãn mềm.

### P5.3. Hiệu chỉnh ngưỡng confidence
- Trên validation: vẽ đường P/R theo ngưỡng. Chọn 3 mức cho UI (Cân bằng / Ưu tiên che đủ / Ưu tiên chính xác).
- Đo Expected Calibration Error (ECE). Nếu lệch nhiều thì dùng temperature/isotonic fitting trên validation.

### P5.4. Ngân sách latency (CPU, Ryzen 5 5600H, như v2)
| Đầu vào | v2 p95 | Ngân sách v3 p95 |
|---|---:|---:|
| 1.000 ký tự | 48,29 ms | ≤ 150 ms |
| 3.000 ký tự | 76,79 ms | ≤ 300 ms |

Cấu hình vượt ngân sách bị loại hoặc phải distill.

### P5.5. Khóa và chấm holdout v3 một lần
1. Khóa: checkpoint (hash), vectors (hash), rules/postprocess (hash), policy, ngưỡng.
2. Ghi `artifacts/v3/freeze_manifest.json`.
3. Chạy `backend/scripts/v3/evaluate_holdout.py`. Script từ chối chạy lần hai nếu đã có kết quả với freeze hash khác.
4. Chấm **mọi dòng ablation** (E0 → final) trên holdout v3 trong cùng lần chạy, kèm CI và paired bootstrap so với E0.
5. Không chỉnh gì sau bước này. Nếu cần chỉnh thì phải tạo holdout v4.

---

## Phase 6 — Backend, API và refactor code

### P6.1. ModelRegistry
- Chấp nhận `initialization ∈ {"from_scratch", "self_pretrained"}`. `self_pretrained` bắt buộc có `pretrain_corpus_manifest_sha256` và không có tham chiếu trọng số ngoài.
- Kiểm tra label: **tập nhãn model ⊇ {PERSON, EMAIL, PHONE}** thay vì bằng đúng 3 nhãn.
- Kiểm tra checksum vectors nếu có. Ensemble: registry load danh sách N checkpoint từ `ensemble_manifest.json`.

### P6.2. Engine và pipeline
- `engine.py`: chuỗi bước rõ ràng: `ner → guards → rules → postprocess → resolve`, mỗi bước khai báo trong config.
- Hash source gồm cả `postprocess.py` và các config v3 (mở rộng `source_hashes()`).
- `detectors.VERSION` stale (v1) → đọc version từ config, xóa hằng trùng lặp.
- Evaluation dùng `nlp.pipe(texts, batch_size=…)` thay vì gọi từng document.

### P6.3. API
- `confidence`: trả số thật (0–1) khi model hỗ trợ; vẫn cho phép `null`.
- `analyze` nhận tham số tùy chọn `sensitivity ∈ {balanced, recall, precision}`, map sang ngưỡng đã hiệu chỉnh ở P5.3.
- `health` trả thêm `pipeline_version`, `serving_labels`, `experimental_labels`.
- Nhãn mở rộng (ADDRESS, ID…) chỉ bật khi đạt ngưỡng chất lượng (P7.2), đánh dấu `experimental: true`.
- Cập nhật `docs/openapi.json` và `docs/api.md`. Giữ tương thích ngược với frontend v2.

### P6.4. Hiệu năng và độ bền
- Đo lại latency (`benchmark_latency.py`) cho model v3.
- Văn bản gần giới hạn 10.000 ký tự: kiểm tra thời gian và bộ nhớ. Nếu cần, chia đoạn theo câu/đoạn có chồng lấn, ghép span và dedup ở biên.
- Cân nhắc nhiều worker Uvicorn cho ensemble (mỗi worker một bản model).

### P6.5. Chất lượng code
- Thêm `ruff` (lint + format) và `mypy` (ít nhất cho `backend/app`). Type hints cho các hàm public.
- Docstring cho mọi bước pipeline. Cấu trúc thư mục `backend/scripts/v3/` tách khỏi script v2.

---

## Phase 7 — Frontend và tính năng sản phẩm

### P7.1. Tính năng chính
| Tính năng | Mô tả | Ưu tiên |
|---|---|---|
| Thanh chỉnh độ nhạy | 3 mức từ P5.3; hiển thị confidence trên từng highlight | Cao |
| Thêm/sửa span thủ công | Bôi đen text → chọn nhãn; sửa biên span; backend render đã nhận span từ client và kiểm tra boundary/overlap | Cao |
| Che một phần | `j***@gmail.com`, `***-***-1234`, `J. S.` — tùy chọn theo nhãn | Trung bình |
| Thay bằng giá trị giả nhất quán | Tên/email/số giả, nhất quán trong tài liệu, sinh offline | Trung bình |
| Lọc theo nhãn và theo confidence | Bỏ chọn nhanh mọi span dưới ngưỡng | Trung bình |
| Xem diff trước/sau | Hai cột, đồng bộ cuộn | Thấp |

### P7.2. Nhãn mở rộng (tùy chọn, có ngưỡng)
- Hiển thị ADDRESS, ID (SSN/số tài khoản), DATE_OF_BIRTH… nếu **validation F1 ≥ 85%** và holdout v3 xác nhận.
- Rule có checksum cho số thẻ (Luhn) và SSN (định dạng hợp lệ) — Precision cao, dễ giải thích.
- UI tách nhóm "Thử nghiệm", mặc định **không** chọn sẵn.

### P7.3. Nhập/xuất
- Nhập TXT (UTF-8, phát hiện BOM, CRLF). DOCX/PDF chỉ trích text và ghi rõ giới hạn định dạng.
- Xử lý nhiều tài liệu trong một phiên (memory only), xuất ZIP các TXT.

### P7.4. Ngôn ngữ
- Phát hiện văn bản không phải tiếng Anh (heuristic tỷ lệ ký tự có dấu tiếng Việt) → cảnh báo "model chỉ hỗ trợ tiếng Anh".
- Regex PHONE Việt Nam (`+84`, `0[3|5|7|8|9]xxxxxxxx`) làm rule diagnostic, có ghi chú.

### P7.5. Trang Evaluation
- Bảng ablation E0 → final kèm CI.
- Learning curve, biểu đồ P/R theo ngưỡng, kết quả theo lát cắt (locale, format).
- Hiển thị stale khi hash không khớp (giữ cơ chế v2).

### P7.6. Accessibility và UX
- Giữ chuẩn bàn phím/aria của v2. Thêm phím tắt chọn/bỏ chọn, chuyển span kế tiếp.
- Kiểm tra tương phản màu highlight cho nhãn mới.

---

## Phase 8 — Kiểm thử, CI và quality gate

### P8.1. Test mới (backend)
- Data: `normalize_record_v2` cho từng nhánh của P1.2; mapping fax; nhãn phụ chồng nhau.
- Holdout: không giao nhau, chống ghi đè, MinHash loại near-duplicate.
- Postprocess: mỗi bước P4.1–P4.5 có test dương và âm (ví dụ không lan truyền "Paris" khi có LOC).
- Registry: chấp nhận `self_pretrained` hợp lệ, từ chối thiếu manifest corpus, chấp nhận tập nhãn ⊇.
- API: `sensitivity`, `confidence` trong [0,1], tương thích ngược.
- Evaluation: bootstrap CI tái lập theo seed; paired bootstrap trả CI đúng chiều.

### P8.2. Test mới (frontend)
- Unit: span thủ công (offset UTF-16 ↔ code point), che một phần, thanh độ nhạy.
- E2E Playwright: luồng thêm span thủ công → render → copy/TXT; production offline với model v3.

### P8.3. CI (`.github/workflows/ci.yml`)
- Thêm job: `ruff check`, `mypy`, `pytest --cov` (ngưỡng coverage cho `backend/app`), Playwright e2e (cache browser).
- Ma trận Windows + Ubuntu.
- **Quality gate** `backend/scripts/v3/check_quality_gate.py`: đọc metric validation trong manifest, fail nếu F1 hoặc Recall thấp hơn ngưỡng khai báo, hoặc report stale.

### P8.4. Kiểm chứng cuối v3
- Mở rộng `verify_handoff.py` → `reports/v3/final_verification.json`. Thêm các check: holdout v3 khóa trước train, freeze manifest, ablation đủ dòng, CI có mặt, latency trong ngân sách, parity CPU/GPU cho model v3.

---

## Phase 9 — Đóng gói, tài liệu, bảo vệ

### P9.1. Đóng gói
- `package_demo.py`: thêm vectors và tok2vec pretrain (nếu cần cho inference), ensemble manifest, license floret/spaCy.
- Dung lượng ZIP tăng theo vectors: chọn dim/bucket hợp lý (P2.2) và ghi rõ dung lượng.
- (Tùy chọn) Launcher một chạm cho Windows: `start.bat` tạo venv và cài từ wheel cache đi kèm, hoặc bản PyInstaller. Ghi rõ giới hạn.

### P9.2. Tài liệu cần cập nhật
| File | Nội dung |
|---|---|
| `docs/reports/model_card.md` | Kiến trúc v3, `self_pretrained` trên corpus Nemotron, không trọng số ngoài, metric kèm CI, latency |
| `docs/reports/dataset_card.md` | Processed v2, cứu bản ghi, nhãn phụ, làm sạch train, holdout v3, MinHash |
| `docs/reports/training_evaluation_v3.md` | Learning curve, lưới E1–E9, ablation, lát cắt, lỗi còn lại |
| `docs/review_v3.md` | Protocol v3, các quyết định, giới hạn |
| `docs/project_report.md` | Mục 4, 6, 10 cập nhật |
| `docs/defense_qa.md` | Câu hỏi mới (P9.3) |
| `docs/api.md`, `docs/openapi.json`, `docs/user_guide.md` | API/UI mới |

### P9.3. Câu hỏi bảo vệ cần chuẩn bị
- "Pretrain trên corpus Nemotron có phải dùng model ngoài không?" → Không. Corpus đã pin, loại validation/holdout, manifest chứng minh.
- "Sao biết cải tiến là thật?" → 3 seed, paired bootstrap CI, holdout v3 khóa trước, chấm một lần.
- "Sao gộp fax vào PHONE?" → Định nghĩa bài toán theo mục tiêu riêng tư, quyết định trước khi xem holdout v3, dựa trên số liệu train (fax cùng định dạng với phone; nhãn nguồn không phân biệt được fax/phone bằng hình thức). Baseline tính lại cùng mapping.
- "Sao không tính danh xưng vào tên?" → Quy ước của nguồn (73/75 trường hợp trong train v1 để danh xưng ngoài span); danh xưng không định danh người.
- "Có overfit vào rule không?" → Rule chọn trên validation, ablation từng bước, holdout độc lập.
- "Kết quả có tổng quát ra dữ liệu thật không?" → Chưa chứng minh. Synthetic, một nguồn. Nêu rõ giới hạn.

---

## 13. Lộ trình, phụ thuộc và ước lượng

```
P0.2 quy ước nhãn ──► P1.1/P1.2 processed v2 ──► P1.4 tokenizer (nếu cần)
                                                     │
                                                     ▼
                       P0.1 holdout v3 (KHÓA) ──► P1.6 split v3 ──► P0.4/E0 baseline đa seed
                                                     │
                   ┌─────────────────────────────────┼─────────────────────────┐
                   ▼                                 ▼                         ▼
           P1.7/E1 learning curve          P2.1 corpus pretrain        P1.3 nhãn phụ (E2)
                   │                                 │                         │
                   └──────────────► P3.2/E5 kiến trúc ◄────────────────────────┘
                                             │
                               P2.2/E3 vectors, P2.3/E4 pretrain
                                             │
                                P3.3/E6 LR schedule, P3.4/E7 augmentation
                                             │
                                  P3.5/E8 confidence, P5.1/E9 ensemble
                                             │
                                P4 hậu xử lý + policy selection (validation)
                                             │
                              P5.5 KHÓA + chấm holdout v3 (một lần)
                                             │
                    P6 backend ──► P7 frontend ──► P8 test/CI ──► P9 đóng gói, tài liệu
```

> P6.5 (lint/type), P7.3–P7.6 và P8.3 (CI) không phụ thuộc model, có thể làm song song từ đầu.

| Giai đoạn | Công việc chính | Ước lượng công | Thời gian máy (RTX 3050) |
|---|---|---|---|
| 1 | P0 + P1.1–P1.6 | 3–4 ngày | Vài giờ (xử lý dữ liệu) |
| 2 | E0, E1 (learning curve) | 1–2 ngày | Khoảng 1–2 đêm |
| 3 | P2 (vectors + pretrain) | 1–2 ngày | Khoảng 1 đêm |
| 4 | E2–E7 | 3–5 ngày | 2–4 đêm |
| 5 | E8–E9, P4, P5 | 3–4 ngày | 1–2 đêm |
| 6 | P6 + P7 | 5–7 ngày | — |
| 7 | P8 + P9 | 3–4 ngày | Vài giờ |

Ước lượng thời gian máy dựa trên khoảng 85 giây/epoch ở 6.000 document của v2. Kiến trúc lớn hơn sẽ chậm hơn, cần đo lại ở E1/E5.

---

## 14. Rủi ro và cách giảm

| Rủi ro | Tác động | Cách giảm |
|---|---|---|
| Vô tình tối ưu theo holdout | Kết quả không đáng tin | Khóa holdout trước, script chặn chấm lại, mọi quyết định có log trên validation |
| Cải tiến nằm trong nhiễu | Kết luận sai | 3 seed, paired bootstrap, validation 3.000 document |
| Rule/denylist overfit validation | Giảm trên holdout | Ablation từng bước, giới hạn số tổ hợp, holdout chấm một lần |
| Gộp fax làm khó so sánh với v2 | Người chấm thắc mắc | Tính lại E0 cùng mapping; báo cáo thêm bảng theo mapping v1 |
| Model lớn vượt ngân sách latency | UX kém | Đo latency trong lưới E5; distill hoặc chọn model nhỏ hơn |
| GPU 4 GB thiếu bộ nhớ | Train lỗi | Batch theo từ, giảm width, accumulate gradient |
| Pretrain corpus chứa văn bản holdout | Nghi ngờ rò rỉ | Loại group + near-duplicate của validation/holdout, manifest chứng minh |
| Dữ liệu synthetic không đại diện | Kết quả không tổng quát | Ghi rõ giới hạn; tùy chọn tự gán nhãn 100–200 văn bản thật làm sanity check (không dùng để chọn) |
| Thay đổi tokenizer sau khi khóa holdout | Holdout không còn hợp lệ | Chốt tokenizer trước P0.1 |

---

## 15. Definition of Done v3

- [ ] Holdout v3 (3.000 document) khóa trước mọi thí nghiệm, có manifest và test.
- [ ] Toàn bộ thí nghiệm E0–E9 có ID, config, 3 seed (ngoài sàng lọc), kết quả validation.
- [ ] Model cuối `initialization ∈ {from_scratch, self_pretrained}`, không trọng số ngoài, manifest đầy đủ.
- [ ] Bảng ablation trên holdout v3 kèm 95% CI và paired bootstrap so với E0.
- [ ] Recall hybrid v3 ≥ Recall E0, và F1 tăng với CI của chênh lệch không chứa 0 (nếu không đạt, báo cáo trung thực).
- [ ] Latency p95 trong ngân sách P5.4; parity CPU/GPU đạt.
- [ ] API có confidence và `sensitivity`, tương thích ngược; frontend có span thủ công và thanh độ nhạy.
- [ ] CI: lint, type, test backend/frontend, e2e, quality gate đều xanh.
- [ ] Tài liệu P9.2 cập nhật; `final_verification.json` v3 `passed`.

---

## 16. Phụ lục

### 16.1. Danh sách thí nghiệm

| ID | Thay đổi so với dòng trước | Dữ liệu | Seed | Trạng thái |
|---|---|---|---|---|
| E0 | Baseline v2 (config cũ), mapping v2 | 6k | 3 | ☐ |
| E1 | Learning curve | 6k/12k/25k/full | 3 | ☐ |
| E2a | + nhãn phụ LOC, ORG | full | 3 | ☐ |
| E2b | + toàn bộ nhãn phụ | full | 3 | ☐ |
| E3 | + floret vectors tự train | full | 3 | ☐ |
| E4 | + tok2vec self-pretrain | full | 3 | ☐ |
| E5 | Lưới kiến trúc (sàng lọc 1 seed → top-2 × 3 seed) | 25k → full | 1 → 3 | ☐ |
| E6 | + warmup/linear decay, averaging | full | 3 | ☐ |
| E7 | + augmentation, hard negative | full + aug | 3 | ☐ |
| E8 | beam_ner / spancat confidence | full | 3 | ☐ |
| E9 | Ensemble N seed, chọn k | full | N | ☐ |
| P4 | + hậu xử lý (policy v3) | — | — | ☐ |

### 16.2. Mẫu ghi kết quả (mỗi thí nghiệm)

```json
{
  "experiment_id": "E4",
  "config_sha256": "...",
  "split_manifest_sha256": "...",
  "pretrain_manifest_sha256": "...",
  "seeds": [42, 43, 44],
  "validation": {
    "micro_f1": {"mean": 0.0, "std": 0.0, "ci95": [0.0, 0.0]},
    "micro_recall": {"mean": 0.0, "std": 0.0},
    "per_label": {"PERSON": {}, "EMAIL": {}, "PHONE": {}},
    "slices": {"locale": {}, "format": {}}
  },
  "paired_vs": {"E0": {"delta_f1_ci95": [0.0, 0.0]}},
  "cpu_latency_ms": {"p50_1k": 0.0, "p95_1k": 0.0},
  "notes": ""
}
```

### 16.3. File và script mới đề xuất

```
configs/v3/
  label_policy.json        entity_mapping_v2.json   selection_rule.json
  pretrain.cfg             ner.cfg                  rules.json
backend/
  evaluation_v3.py
  app/nlp/postprocess.py
  app/nlp/legacy/          (rule v1 để tái lập)
  scripts/v3/
    reserve_holdout.py     prepare_splits.py        build_pretrain_corpus.py
    train_vectors.py       train.py                 augment.py
    select_policy.py       evaluate_holdout.py      check_quality_gate.py
    report_v3.py
artifacts/v3/              manifests, checkpoints, vectors, pretrain
reports/v3/                learning_curve, ablation, policy_selection, final_verification
docs/reports/training_evaluation_v3.md
docs/review_v3.md
```

### 16.4. Nguồn số liệu baseline
`artifacts/metrics.json`, `reports/policy_selection.json`, `artifacts/ner/training_history.json`, `artifacts/ner/training_manifest.json`, `artifacts/preprocessing_audit.json`, `artifacts/error_examples.json`, `docs/reports/dataset_card.md`.
