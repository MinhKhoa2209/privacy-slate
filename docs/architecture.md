# Architecture

## Training (offline, GPU)

1. **Pinned data.** Two Nemotron-PII files, checked by SHA-256.
2. **Locked test set.** 3,000 documents, disjoint from training by document ID, text and near-duplicates (MinHash), locked before any training.
3. **Labels.** Source labels are mapped to the served types by `configs/v5/label_policy.json`.
4. **Self-trained vectors.** FastText on the unlabelled text, without any evaluation document.
5. **Model.** spaCy pipeline trained from scratch: hash embeddings + vectors → 4-layer CNN → transition-based parser.
6. **Selection.** Declared rules, validation data only. Then one scoring of the locked set.

## Serving (local, CPU)

1. **`/extract`** recognizes the format from the file's first bytes and reads it in memory. PDFs without text go to Tesseract OCR when it is installed.
2. **`/analyze`** makes a Unicode-normalized (NFC) copy with a map back to the original positions, runs the model on pieces of up to 10,000 characters, repairs boundaries and resolves overlaps. "Catch more" adds context rules. Text that is not English raises a warning.
3. **`/annotate`** gives IDs and placeholders to a reviewed list. Equal values share a placeholder.
4. **`/render`** replaces only the selected spans in the original text.
5. **`/export`** reads the original file again, checks that it matches the reviewed text, and writes a masked DOCX or an image-only PDF. It reads the result back and refuses to return a file that still contains a masked value. See [why PDFs are exported as images](research/pdf_redaction.md).

Positions are Unicode code points, `[start, end)`. The original text is never changed.

## Privacy

The server listens on the local machine only. Text and files stay in memory, responses are marked `no-store`, and errors never repeat the input.

## Trustworthy numbers

`evaluate_current.py` stores hashes of the engine code, rules, model and test-set manifest with the scores. The Evaluation page and CI compare them with what is running and reject a report that does not match.
