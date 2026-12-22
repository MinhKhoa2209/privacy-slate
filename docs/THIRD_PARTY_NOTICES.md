# Nguồn và ghi nhận thành phần

## Dataset

Privacy Slate sử dụng **Nemotron-PII: Synthesized Data for Privacy-Preserving AI**, do NVIDIA công bố; tác giả theo card: Amy Steier, Andre Manoel, Alexa Haushalter, Maarten Van Segbroeck; năm 2025. Dataset card ghi license **CC BY 4.0**.

- Nguồn: https://huggingface.co/datasets/nvidia/Nemotron-PII
- Revision sử dụng: `b70ffaf5ff39e079776134c5bf4381f00a9fd1ed`.
- License được nguồn dẫn: https://creativecommons.org/licenses/by/4.0/
- Thay đổi cho đồ án: kiểm tra/loại annotation không hợp lệ; mapping first_name/last_name → PERSON, email → EMAIL, phone_number → PHONE; ghép phần tên liền nhau bằng whitespace; dedup; lấy subset và chuyển JSONL/DocBin.
- Attribution và số lượng thực đo: `reports/dataset_card.md`, `artifacts/dataset_manifest.json`.

```bibtex
@dataset{nemotron-pii,
  author = {Amy Steier and Andre Manoel and Alexa Haushalter and Maarten Van Segbroeck},
  title = {Nemotron-PII: Synthesized Data for Privacy-Preserving AI},
  year = {2025},
  publisher = {NVIDIA},
  url = {https://huggingface.co/datasets/nvidia/Nemotron-PII}
}
```

## Thư viện

Frontend sử dụng React, React DOM, React Router, Lucide và font Be Vietnam Pro, IBM Plex Mono (SIL Open Font License, đóng gói qua Fontsource, không tải từ CDN); build bằng Vite/TypeScript. File license của các dependency npm runtime được gom nguyên văn vào `notices/npm/` khi đóng gói, kèm metadata phiên bản. Backend dùng spaCy/Thinc, FastAPI/Pydantic, Uvicorn, python-docx (MIT), lxml (BSD), pypdf (BSD), pypdfium2 (BSD-3-Clause/Apache-2.0, đóng gói thư viện PDFium), Pillow (MIT-CMU) và pytesseract (Apache-2.0); môi trường training thêm CuPy. OCR dùng Tesseract (Apache-2.0) nếu người dùng tự cài; Tesseract không được đóng gói kèm. Kiểm thử E2E dùng Playwright (Apache-2.0) và axe-core (MPL-2.0), chỉ ở môi trường phát triển. Các phiên bản nằm trong lockfiles; thư viện Python được cài từ package gốc, không kèm trong ZIP demo.

Giữ các thông báo license của thư viện và dataset khi phân phối bộ bàn giao. Tài liệu này ghi nhận nguồn sử dụng; dự án chưa gán một license riêng cho toàn bộ mã nguồn của nhóm.
