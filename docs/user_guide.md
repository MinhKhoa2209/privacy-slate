# User guide

## 1. Add a document

Open http://127.0.0.1:8000/workspace. Paste text, or choose **Upload file** and pick a TXT, DOCX or PDF file (up to 10 MB, 50 pages, 200,000 characters). For a file, check the extracted text first, then press **Search text**.

The app reads **English only**. If part of the text is in another language, it shows a warning. Check those parts yourself.

## 2. Review

Every detected item is listed on the left and underlined in the document.

- Clear a checkbox to keep a value visible. Open an item to decide on each occurrence.
- Press **Not sensitive** to remove a wrong item.
- To add something the app missed, select it in the document, choose its type and press **Mark as sensitive**.
- **Undo** reverses the last change.

| Key | Action (after clicking the document) |
|---|---|
| `J` / `K` | Next / previous item |
| `Space` | Mask or keep the current item |
| `Delete` | Remove the current item |
| `M` | Mark the selected text |

**Mode** sets how the app searches. *Balanced* is the default. *Catch more* misses less but raises more false alarms. Changing the mode keeps your manual decisions.

## 3. Export

Press **Preview and export**, choose a masking style and a format, then read the masked copy before you share it.

| Style | Example | Note |
|---|---|---|
| Placeholder | `[PERSON_1]` | The same person always gets the same number |
| Partial mask | `E. C.`, `***-***-9753` | Still shows part of the value |
| Fake value | `Alex Morgan` | Say clearly that the text was anonymized |

- **DOCX** keeps its formatting and loses its author details. Files with tracked changes or comments are refused.
- **PDF** is exported as images, so it has no hidden text. Text inside existing pictures is not masked.
- **TXT** contains the masked text only.

## Scanned PDFs and OCR

Scanned PDFs need [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) with its English data. The app finds `C:\Program Files\Tesseract-OCR\tesseract.exe` by itself; set `TESSERACT_CMD` for another location. OCR handles up to 20 pages, turns rotated pages and straightens small tilts. It can misread characters, and only TXT export is available.

## Limits

- The app can miss things. An empty result does not mean a document is safe.
- Passwords, one-time codes and information inside pictures are not detected.
- Names from under-represented origins are missed more often.
