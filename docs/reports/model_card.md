# Model card: `ner-dc8a91bbf473`

| | |
|---|---|
| Task | Named-entity recognition for personal data in English text |
| Types | `PERSON`, `EMAIL`, `PHONE`, `ADDRESS`, `DATE_OF_BIRTH`, `GOV_ID`, `CREDIT_CARD`, `BANK_ACCOUNT`, `IP_ADDRESS` |
| Training | From scratch with spaCy 3.8 on 92,394 synthetic documents; no pretrained weights |
| Run | `artifacts/v5/runs/N3/seed42` |
| Size | 67 MB, runs on a CPU |
| Test F1 | 97.83% (95% CI 97.44% – 98.20%) on holdout v5, with the Balanced rules |

**Meant for:** helping a person find personal data before sharing a text. A person must review the result.

**Not meant for:** other languages, unattended anonymization, or proof that a document is safe.

**Known gaps**

- Names from under-represented origins are missed more often. In a quick check it missed "Tran Thi Mai" in an English sentence and found "Nguyen Van An".
- No confidence score. Probabilities from beam search proved unreliable, so the API returns `null`.
- Passwords, one-time codes, user names and URLs are not detected.
- Cities, states and countries are left visible by design.

Details: [training and evaluation](training_evaluation_v5.md), [dataset card](dataset_card.md).
