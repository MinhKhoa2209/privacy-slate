# Privacy Slate

A local web app that finds and masks personal data in **English** text and documents (TXT, DOCX, PDF) before you share them. You review every detected item before anything is exported.

- **Trained from scratch.** The named-entity model and its word vectors were trained for this project. No pretrained weights are used.
- **Runs offline on a CPU.** Text and files stay in memory. Nothing is saved, logged or sent anywhere.
- **Measured honestly.** Choices are made on a validation set. The test set is locked before training and scored once. The Evaluation page shows numbers only when the report matches the running system.

## Results

One scoring on 3,000 documents that were locked before training (8,459 items):

| Mode | Precision | Recall | F1 | 95% CI | Not fully masked |
|---|---:|---:|---:|---:|---:|
| Balanced | 98.00% | 97.67% | **97.83%** | 97.44% – 98.20% | 154 |
| Catch more | 97.53% | 98.06% | **97.80%** | 97.36% – 98.19% | 120 |

| Type | Items | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Name | 2,915 | 97.82% | 96.88% | 97.35% |
| E-mail | 1,626 | 99.45% | 99.26% | 99.35% |
| Phone | 911 | 98.48% | 99.34% | 98.91% |
| Address | 716 | 97.04% | 96.09% | 96.56% |
| Date of birth | 580 | 97.96% | 99.48% | 98.72% |
| Government ID | 282 | 92.54% | 96.81% | 94.63% |
| Credit card | 392 | 98.98% | 98.72% | 98.85% |
| Bank account | 784 | 97.67% | 96.43% | 97.05% |
| IP address | 253 | 97.54% | 94.07% | 95.77% |

The documents are synthetic (NVIDIA Nemotron-PII), so real files can be harder. [Full report](reports/training_evaluation_v5.md)

## What it does

- **Finds** nine types: names, e-mails, phone numbers, addresses, birth dates, government IDs, credit cards, bank accounts and IP addresses.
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

A small rule adds dates right after "born on" or "date of birth". "Catch more" adds more: e-mail patterns, card and SSN formats, numbers after "account" or "phone", and repeats of a detected name.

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

More: [user guide](user_guide.md) · [architecture](architecture.md) · [API](api.md) · [model card](reports/model_card.md) · [dataset card](reports/dataset_card.md) · [development](development.md)

The last version that also handled Vietnamese is tagged [`v4.2.1-bilingual`](https://github.com/MinhKhoa2209/privacy-slate/tree/v4.2.1-bilingual).
