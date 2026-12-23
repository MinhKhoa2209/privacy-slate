# Dataset card

**Source:** [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII), license CC BY 4.0, revision `b70ffaf5ff39e079776134c5bf4381f00a9fd1ed`. URLs, sizes and SHA-256 values are in `artifacts/dataset_manifest.json`.

Synthetic English documents with character-level annotations for 55 kinds of personal data. The pinned files hold **100,000 training and 100,000 test documents**; the dataset's own README says 50,000 each. Every `uid` has two variants of the same scenario, `us` and `intl`.

| Column | Use |
|---|---|
| `text` | Model input, never changed |
| `spans` | Labels: start, end, text and type |
| `uid` | Keeps both variants of a document in the same split |
| `domain`, `locale`, `document_type`, `document_description`, `document_format` | Metadata, not given to the model |
| `text_tagged` | Not used: it contains the answers |

## Labels

Set in `configs/v5/label_policy.json` before any training. Counts are from the raw training file.

| Type | Source labels | Items |
|---|---|---:|
| `PERSON` | first_name, last_name | 103,353 |
| `EMAIL` | email | 49,934 |
| `PHONE` | phone_number, fax_number | 32,369 |
| `ADDRESS` | street_address, postcode | 24,860 |
| `BANK_ACCOUNT` | account_number, bank_routing_number | 16,757 |
| `IP_ADDRESS` | ipv4, ipv6 | 13,748 |
| `DATE_OF_BIRTH` | date_of_birth | 12,710 |
| `GOV_ID` | ssn, tax_id, national_id | 10,671 |
| `CREDIT_CARD` | credit_debit_card | 9,049 |

Adjacent first and last names become one `PERSON`. Social security, tax and national numbers share one type because they often share one format. Cities, states and countries are not masked.

## Splits

| Set | Source file | Documents | Items | Without items |
|---|---|---:|---:|---:|
| Train | train | 92,394 | 217,197 | 17,275 |
| Validation v5 | train | 2,996 | 7,112 | 580 |
| Holdout v5 | test | 3,000 | 8,459 | 366 |

- **From 100,000 to 92,394:** 494 documents had a misplaced label, 1,197 had a label that does not line up with the tokenizer, 2,996 went to validation, and 2,919 are the other variants of validation documents.
- **Cleaning (train and validation only):** 276 "e-mails" without @ and 2 phone numbers under 7 digits lost their label; a title was cut from 20 names.
- **Holdout v5** has one document per `uid`. It shares no `uid` or text with training or any earlier test set, and near-duplicates (Jaccard ≥ 0.8) were removed. Its gold labels are unchanged. 70 of its items cannot be represented by the tokenizer; they stay in and count as errors.
- **Word vectors** were trained on 181,999 unlabelled documents, without any validation or holdout document.

## Limits

- One synthetic source. Real documents can be harder.
- Some items are unlabelled in the source. On validation, 15 of 23 `GOV_ID` false alarms are social security numbers without a label.
- Most card numbers fail the Luhn check, so that check cannot be used on this data.
