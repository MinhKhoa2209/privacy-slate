# Training and evaluation of v5

Nine types, one model trained from scratch. Every choice was made on validation v5. Holdout v5 was locked before training and scored once, after the model and rules were frozen (`artifacts/v5/freeze_manifest.json`).

## Model

- **Input:** hash embeddings of the normalized form, prefix, suffix and shape of each token, plus 128-dimensional FastText vectors trained for this project.
- **Encoder:** 4 convolutional layers of width 96, seeing four words on either side.
- **Output:** a transition-based parser that marks entity boundaries and types.
- **Training:** Adam, dropout 0.2, learning rate with warm-up and linear decay, 20,000 steps, about 97 minutes per run on an RTX 3050 Laptop GPU. No pretrained weights.

The recipe comes from the [v3 experiments](training_evaluation_v3.md) on three types.

## Experiments (validation v5, mean of 2 seeds)

| ID | Change | F1 | Decision |
|---|---|---:|---|
| N1 | Nine types, 10,000 steps | 97.89% | baseline |
| N2 | N1 + contrast labels for other dates and other IDs | 97.75% | dropped (-0.14) |
| N3 | N1 with 20,000 steps | 98.26% | **kept** (+0.37) |

The rule was declared first: keep a change only if mean F1 rises by at least 0.1 points. The shipped run is N3 with seed 42. Its two seeds differ by 0.03 points.

| Type | N1 | N2 | N3 |
|---|---:|---:|---:|
| Name | 96.56% | 96.56% | 97.43% |
| E-mail | 99.66% | 99.71% | 99.72% |
| Phone | 99.29% | 99.02% | 99.58% |
| Address | 97.59% | 97.27% | 97.70% |
| Date of birth | 99.00% | 99.06% | 99.33% |
| Government ID | 93.57% | 93.74% | 94.74% |
| Credit card | 99.63% | 99.63% | 99.63% |
| Bank account | 95.73% | 95.28% | 95.74% |
| IP address | 98.70% | 97.81% | 98.59% |
| **All** | **97.89%** | **97.75%** | **98.26%** |

**Shipping rules, also declared first:** a new type needs at least 85% validation F1, and the three old types together may lose at most 0.5 points against the v3 model. All six new types passed. The old types went from 98.57% to 98.69%.

## Rules around the model

| Setup (validation v5) | Precision | Recall | F1 | Not fully masked |
|---|---:|---:|---:|---:|
| Model only | 98.33% | 98.23% | 98.28% | 107 |
| Balanced: + dates after "born on", "date of birth" | 98.31% | 98.27% | 98.29% | 104 |
| Catch more: + e-mail pattern, typed numbers, cued phones, repeated names | 97.97% | 98.47% | 98.22% | 89 |

A rule that read names after "Name:" was removed. It covered one more item and added about 70 false names.

## Result: holdout v5 (3,000 documents, 8,459 items)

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

Table for types: Balanced mode. An item counts only if start, end and type all match.

## Did six more types hurt the first three?

| Same documents, model output only | v3 (3 types) | v5 (9 types) |
|---|---:|---:|
| Holdout v5: name, e-mail, phone | 98.20% | 98.21% |

The difference is +0.01 points (95% CI -0.18 to +0.20), so there is no measurable loss. On the older holdout v3, the running system scores 98.76%; v3 scored 98.64%.

## Speed

p95 on a two-core Linux test machine, CPU only: 14 ms for 1,000 characters and 40 ms for 3,000 characters (limits: 150 and 300 ms). It was not measured again on the demo laptop. Source: `reports/current/latency.json`.

## Errors and limits

- Names are the largest group of errors: 91 missed and 63 false alarms.
- Government IDs have the lowest F1. On validation, 15 of 23 false alarms are social security numbers that the dataset left unlabelled.
- The test documents come from the same synthetic source as training. There is no measurement on real documents.
- Two seeds per setup, so small differences should be read with care.
