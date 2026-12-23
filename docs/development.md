# Development

Run every command from the project root.

```powershell
.\.venv\Scripts\python.exe -m pytest                                  # backend tests
.\.venv\Scripts\python.exe backend\scripts\evaluate_current.py        # score the running engine
.\.venv\Scripts\python.exe backend\scripts\check_quality_gate.py      # report matches the engine, no regression
.\.venv\Scripts\python.exe backend\scripts\check_samples.py           # data/samples against expected.json
cd frontend; npm test; npm run build; npm run test:e2e
```

## Layout

| Path | Content |
|---|---|
| `backend/app/` | API, document reading and export, NLP engine, model loading |
| `backend/app/nlp/` | `engine.py` (pipeline), `postprocess.py` (Catch more rules), `language.py` (non-English warning), `pseudonymizer.py` (masking) |
| `backend/v3/`, `backend/scripts/v3/` | v3 training and the config builder that v5 reuses |
| `backend/v5/`, `backend/scripts/v5/` | v5 data, vectors, experiments and promotion |
| `configs/` | `rules.json` (served types and modes), label policies and selection rules |
| `artifacts/ner/` | The model the app loads, with its training manifest |
| `artifacts/v3/`, `artifacts/v5/` | Locked manifests and the result of every run |
| `reports/current/` | The report shown on the Evaluation page |
| `data/samples/` | Fake documents for trying the app |
| `frontend/src/` | React interface; `app/useWorkspace.ts` holds the whole session state |

The raw dataset, benchmark files, word vectors and unselected checkpoints are not in Git. They are rebuilt from pinned sources.

## Changing the engine

1. Develop on training or validation data. Never read the locked holdout.
2. After any change in `backend/app/nlp` or `configs/rules.json`, run `evaluate_current.py`. The app and CI reject a report that does not match the code.
3. A holdout that has been scored is only a regression check from then on. A new claim needs a new locked set.

## Training v5 again

You need the GPU packages in `requirements-gpu.lock.txt` and `gensim`.

```powershell
.\.venv\Scripts\python.exe backend\scripts\fetch_dataset.py
.\.venv\Scripts\python.exe backend\scripts\v5\prepare_data.py holdout --verify
.\.venv\Scripts\python.exe backend\scripts\v5\run_experiments.py
.\.venv\Scripts\python.exe backend\scripts\v5\promote_model.py
```

The runner skips finished seeds, so it can be stopped and started again.
