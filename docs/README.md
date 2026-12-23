# Privacy Slate

A local web app that finds and masks personal data in **English** text and documents (TXT, DOCX, PDF) before you share them. You review every detected item before anything is exported.

- **Trained from scratch.** The named-entity model and its word vectors were trained for this project. No pretrained weights are used.
- **Runs offline on a CPU.** Text and files stay in memory. Nothing is saved, logged or sent anywhere.
- **Measured honestly.** Choices are made on a validation set. The test set is locked before training and scored once. The Evaluation page shows numbers only when the report matches the running system.

## Results

Engine `privacy-slate-rules-v5.0`, model `ner-745f3e7a2fae`, holdout v3 (3,000 documents, 5,433 items):

| Mode | Precision | Recall | F1 | Not fully masked |
|---|---:|---:|---:|---:|
| Balanced | 98.75% | 98.53% | **98.64%** | 77 |
| Catch more | 96.61% | 99.04% | 97.81% | 46 |

The documents are synthetic (NVIDIA Nemotron-PII), so real files can be harder.

## What it does

- **Finds** names, e-mail addresses and phone numbers.
- **Reads** pasted text, TXT, DOCX and PDF files up to 10 MB and 50 pages. Scanned PDFs need Tesseract OCR.
- **Warns** when part of the text is not in English, because the model would miss data there.
- **Lets you review**: keep or mask each occurrence, remove wrong items, mark missed ones, undo.
- **Masks** in three styles: placeholder (`[PERSON_1]`), partial (`E. C.`) or a consistent fake value.
- **Exports** TXT, a DOCX that keeps its formatting, or an image-only PDF with no hidden text layer.

## How it works

```mermaid
flowchart LR
    A["Paste or upload"] --> B["Extract text<br/>TXT · DOCX · PDF · OCR"]
    B --> C["Normalize Unicode (NFC)<br/>keep original offsets"]
    C --> D["Self-trained NER<br/>FastText + hash embeddings<br/>CNN · transition parser"]
    D --> E["Repair boundaries<br/>resolve overlaps"]
    E --> F["You review"]
    F --> G["Mask and export"]
```

"Catch more" adds context rules after the model: e-mail patterns, numbers after "phone" or "fax", names after "Name:", and repeats of a detected name.

## Quick start

You need Python 3.12 (x64), and Node.js 22.12+ or 24.x to build the interface once.

```powershell
git clone https://github.com/MinhKhoa2209/privacy-slate.git
cd privacy-slate
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-runtime.lock.txt
cd frontend; npm ci; npm run build; cd ..
.\.venv\Scripts\python.exe backend\scripts\run_app.py --production --open
```

The app opens at http://127.0.0.1:8000/workspace. The trained model is included in `artifacts/ner/`. Try the files in [`data/samples`](../data/samples/README.md).

More: [user guide](user_guide.md) · [API](api.md) · [architecture](architecture.md)

The last version that also handled Vietnamese is tagged [`v4.2.1-bilingual`](https://github.com/MinhKhoa2209/privacy-slate/tree/v4.2.1-bilingual).
