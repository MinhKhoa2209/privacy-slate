# Privacy Slate — Presentation Script (~8 minutes)

Text in [square brackets] is an action, not spoken. Timings include actions. Rehearse once on the presentation machine.

The app UI is in Vietnamese, so stage directions give the on-screen label followed by its English meaning.

**Before you start:**
- Double-click `run_local\start_app.bat` (or run `run_app.py --production --open`) and check that the top-right corner shows "Model sẵn sàng" (Model ready).
- Open the folder `backend\tests\fixtures\documents\` so you can drag `sample.pdf` into the app.
- Keep the [v3 Q&A](defense_qa_v3.md) open for questions.

## 0:00–0:40 — Problem and goal

Think about the last time you pasted an email or a contract into an AI chatbot to rewrite it. It almost certainly contained someone's name, phone number or ID number, and all of it went to a server you don't control.

Privacy Slate catches that information before you share the text. It works on Vietnamese and English text, including Word and PDF files. You review what it finds, decide what to mask, and copy a clean version. Everything runs locally, so your text never leaves your machine.

## 0:40–2:00 — Demo with Vietnamese text

[In the right column, pick the "Biểu mẫu tiếng Việt" (Vietnamese form) example, then click "Phát hiện" (Detect).]

On the left is the original text. Each detected span is highlighted and labelled with its type. On the right is the list of spans, grouped by type. The app found the name, the national ID, the phone number, the email and the bank account number.

[Point to the line "mã đơn hàng 0981234567" (order number 0981234567).]

This number has ten digits and a valid mobile prefix, but it follows the words "order number", so it is not treated as a phone number. ID numbers and bank accounts are only reported when a field label comes with them. A bare string of digits is never flagged on its own.

[Click into the text, press J a few times, then press Space on one span.]

Review works from the keyboard: J and K move between spans, Space turns masking on or off, Delete removes a wrong span. A span you keep is shown struck through, and the list on the right stays in sync.

[Open the "Đã che" (Masked) tab.]

The Masked tab shows the final result, ready to copy or download.

## 2:00–3:00 — Uploaded documents

[Drag `sample.pdf` into the text area.]

For a document, the app reads the file in memory and shows the extracted text before analysing it. It warns about pages with no text or Vietnamese accents that came apart, and it rejects password-protected, corrupted or scanned files with a clear reason.

[Click "Phân tích" (Analyse). Point to "Trang 1" (Page 1) in the list.]

Every span records its page or paragraph. And the interface states one thing plainly: the app masks the extracted text. The original file is never modified.

## 3:00–4:20 — NLP techniques

[Open the "Đánh giá" (Evaluation) page, or show the diagram from the README.]

This is named entity recognition at the character-span level. The pipeline has four steps:

- Unicode NFC normalisation on a copy, with an offset map back to the original, so Vietnamese typed with combining accents is still masked in the right place.
- Language detection per paragraph: Vietnamese, English or mixed.
- The English layer is an NER model we trained from scratch: hash embeddings plus our own FastText vectors, a 4-layer CNN encoder and a transition-based decoder.
- The Vietnamese layer is rule-based: common surnames, field labels and titles, with exclusions for streets, schools and companies named after people, and Vietnamese phone prefixes.

We also trained a Vietnamese model on synthetic data. It scored almost 100% on synthetic text but only 86% on our hand-written dev set, against 97% for the rules, so we left it out.

## 4:20–5:20 — Data and trustworthy evaluation

For English we used NVIDIA Nemotron-PII, split by document ID, with near-duplicates removed using MinHash LSH. The 3,000-document holdout set was locked before the first experiment and scored exactly once.

There was no suitable Vietnamese dataset, so we wrote and labelled our own: dev sets used only to build the rules, and the newest test sets with 248 Vietnamese and 191 mixed Vietnamese–English documents, in genres we never developed on: Zalo groups, shipping labels, invoices, Slack. Each test set was written and locked before we touched the rules, and scored once. Only after that did an old test set become development data.

[Point to the status line at the top of the Evaluation page.]

This page only shows numbers when the report matches the model, rules and code that are running. If anything changes, it says the report is out of date instead of showing old numbers.

## 5:20–6:40 — Results

[Switch between the English, Vietnamese test v3 and Mixed test v3 tabs.]

English: an F1 of 98.6%, practically unchanged from 98.64% for v3 on the same holdout. Compared with v2, v3 gained 6.84 F1 points, with a 95% confidence interval of 6.14 to 7.55.

Vietnamese: an F1 of 91.5%, addresses included, up from 79% for the previous version on the same set. Person names went from 78% to 92%.

Mixed text: 85.6% F1, up from 78%. Precision is above 93% on both sets; what is left is mostly missed names in mixed chat messages and addresses without a house number. On development data we reach about 98%; that gap tells us the rules still fit the data we have seen better than new text, and we report the test number as it is.

## 6:40–7:50 — Limitations and conclusion

[Upload a DOCX file, click the masked .docx download, open the result.]

For Word files, the app exports the same file with the values replaced and the formatting kept. For PDFs, every page is redrawn as an image with black boxes, so no original text is left in the file. Scanned PDFs are read with OCR when Tesseract is installed.

Limitations: the Vietnamese sets were written by the same author as the rules, so the results may be optimistic. Names in mixed chat messages and addresses without a house number are still often missed. Users should still read the masked text before sharing it.

To sum up, we built an NER model trained from scratch, a Vietnamese layer that keeps false alarms in check, a safe document workflow and an honest evaluation process, all running locally on CPU. Thank you for listening.
