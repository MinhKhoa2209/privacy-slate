# Sample files

Files for trying the app by hand. **Every name, number and address is fake**, and the ID card is a drawing.

| File | What it shows |
|---|---|
| `txt/01_customer_form.txt` | A form with labelled fields |
| `txt/02_team_chat.txt` | Chat with first names and repeated people |
| `txt/03_support_email.txt` | A support e-mail with a card, an account and an IP address |
| `txt/04_rental_agreement.txt` | A contract with two parties |
| `txt/05_nothing_sensitive.txt` | Dates, versions, places and prices that must **not** be masked |
| `txt/06_combining_accents.txt` | Accents stored as separate characters |
| `txt/07_utf16.txt` | A UTF-16 file |
| `txt/08_not_english.txt` | Vietnamese text: the app must warn |
| `docx/01_employment_contract.docx` | Names split across bold runs, a table, a header and a footer. DOCX export works |
| `docx/02_tracked_changes.docx` | Tracked changes. DOCX export is refused |
| `pdf/01_invoice_text_layer.pdf` | A two-page PDF with selectable text |
| `pdf/02_id_card_scan_rotated.pdf` | A rotated scan of a fake ID card. Needs OCR |
| `pdf/03_invoice_scan.pdf` | A tilted scan of the invoice. Needs OCR |

[`expected.json`](expected.json) lists what a careful reader would mark in each file. Compare the app with it:

```powershell
.\.venv\Scripts\python.exe backend\scripts\check_samples.py
```

This is a quick check, not an accuracy measurement. Do not re-save files 06 and 07 in an editor, because that can change their encoding.
