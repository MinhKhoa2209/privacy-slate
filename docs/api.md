# API

Base URL: `http://127.0.0.1:8000/api/v1`. The full schema is at `/docs` and in [`openapi.json`](openapi.json).

| Endpoint | Purpose |
|---|---|
| `GET /health` | 200 when the model is ready, otherwise 503 with a reason. Lists served types and limits |
| `POST /extract` | Raw file bytes in, extracted text and segments out |
| `POST /analyze` | Finds sensitive items in a text |
| `POST /annotate` | Gives IDs and placeholders to a reviewed list of items |
| `POST /render` | Returns the masked text |
| `POST /export` | Returns a masked copy of the original DOCX or PDF |
| `GET /evaluation` | The current report, if it matches the running engine |
| `GET /examples` | Example texts for the interface |

**Types:** `PERSON`, `EMAIL`, `PHONE`, `ADDRESS`, `DATE_OF_BIRTH`, `GOV_ID`, `CREDIT_CARD`, `BANK_ACCOUNT`, `IP_ADDRESS`. `/health` lists the ones the loaded model detects.

**Limits:** 200,000 characters, 5,000 items, 4 MiB of JSON, 10 MB and 50 pages per file, 20 pages for OCR.

## Analyze

```powershell
$body = @{ text = "Call Emily Carter at 707-859-9753."; sensitivity = "balanced" } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/api/v1/analyze -Method Post -ContentType application/json -Body $body
```

`sensitivity` is `balanced` (default) or `recall` ("Catch more" in the app). The answer holds `document_hash`, `engine_version`, `spans` and `warnings`. Each span has `id`, `start`, `end`, `label`, `detectors`, `group_id` and `placeholder`. Positions are Unicode code points. `confidence` is always `null`: the model gives no reliable probability.

## Render

Send `text`, `document_hash`, **all** `spans` (`id`, `start`, `end`, `label`), the `selected_ids` and a `style`: `placeholder`, `partial` or `surrogate`.

## Export

The body has three parts in a row: 4 bytes with the length of the JSON (big-endian), the JSON of a render request, and the original file.

## Warnings and errors

| Warning | Meaning |
|---|---|
| `NON_ENGLISH_TEXT` | Part of the text is not in English; items there will be missed |
| `NO_SUPPORTED_ENTITIES_DETECTED_NOT_A_SAFETY_GUARANTEE` | Nothing was found |
| `EMPTY_PAGES:3,7` | These pages have no text |
| `OCR_USED`, `OCR_LOW_CONFIDENCE:2` | The text comes from OCR; the listed pages were hard to read |
| `TEXT_BOXES_SKIPPED`, `GARBLED_TEXT` | Parts of the file could not be read well |

Errors have the form `{"error": {"code": "..."}}` and never repeat the input.

| Status | Example codes |
|---|---|
| 409 | `DOCUMENT_CHANGED`, `FILE_DOES_NOT_MATCH_TEXT` |
| 413 | `PAYLOAD_TOO_LARGE`, `FILE_TOO_LARGE`, `TOO_MANY_PAGES` |
| 422 | `INVALID_REQUEST`, `PASSWORD_PROTECTED`, `NO_TEXT_LAYER`, `TRACKED_CHANGES`, `EXPORT_INCOMPLETE` |
| 503 | `NER_CHECKPOINT_NOT_READY` |
