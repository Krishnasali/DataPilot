# ModelOps

[![Verify](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml/badge.svg?branch=ModelOps)](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml) · Python 3.12 · FastAPI · React · TypeScript

Select regularization on validation data and evaluate the winner on an untouched test split.

![ModelOps desktop dashboard](docs/desktop.png)

[Mobile screenshot](docs/mobile.png) · [Sample metrics](preview.svg)

## Try the workflow

Compare six strengths of regularization on a seeded binary dataset or provide a CSV with numeric predictors and a binary 0/1 target. Use at least 100 rows with 20 examples of each class. The engine splits records into stratified training, validation and test subsets. Standardization is fitted inside each training pipeline. The winner is refitted on training and validation before one final evaluation.

### Serve a model

1. Choose **Register winner** and run the experiment. The dashboard displays an immutable version ID.
2. Inspect **GET /api/models** in the interactive API docs. Activate a specific version with **POST /api/models/{version}/activate**. Reactivate a previous ID to roll back.
3. Use **POST /api/models/predict** with the example below. Supply an optional version field to test a candidate before promotion.

    {"records": [{"x0": 0, "x1": 1, "x2": 0, "x3": 1, "x4": 0, "x5": 1}]}

Predictions use JSON coefficients and scaler statistics. A parity test compares these outputs with scikit-learn. Batches of at least 30 rows flag features whose absolute sample mean shifts by more than one training standard deviation. This is a diagnostic for mean drift only.

The version registry is a separate SQLite database in MODEL_DIR (default registry). Compose persists the registry in a named volume. When running a standalone container, mount a writable volume at /app/registry to retain models. The optional MLflow mode requires **python -m pip install -r tracking.txt**. It logs the hyperparameter, test metrics and portable model to the configured tracking instance. Keep the API on a trusted local network.

## How it works

```mermaid
flowchart LR
  A["Fit six pipelines"] --> B["Select by validation F1"] --> C["Register and activate"]
```

[Analysis engine](engine.py) · [HTTP API](app.py) · [Dashboard](web/src/main.tsx) · [Domain tests](test_engine.py)

## Get this project

This project lives on its own branch. Clone just that branch to a separate directory.

```sh
git clone --single-branch --branch ModelOps https://github.com/Krishnasali/DataPilot.git ModelOps
cd ModelOps
```

## Start with Docker

Run from the project root. Open [the dashboard](http://127.0.0.1:8000) and use the sample input first.

```sh
docker build -t modelops .
docker run --rm -p 127.0.0.1:8000:8000 modelops
```

The single container uses SQLite for recent activity. For persistent PostgreSQL history, set a local, URL-safe `DB_PASSWORD` in your environment or an untracked `.env` file and run `docker compose up --build`. Remember to stop the standalone container first. The activity table stores mode and timestamp only.

## Native development

 Use Python 3.12 and Node.js 22. Create and activate a virtual environment before installing dependencies.

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux and macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix web install
npm --prefix web run build
python -m uvicorn app:app --reload
```

Open [interactive API docs](http://127.0.0.1:8000/docs). Try `GET /api/demo`, then submit a multipart request to `POST /api/analyze`. The fields are `mode`, `query` and optional `files`. The allowed modes are **Evaluate only**, **Register winner**, **Log to MLflow**. The upload limit is 16 MiB total. Reset restores the sample. Download JSON for analysis or print the report to PDF.

## Verification

Run `python -m unittest -v` from the repository root. GitHub Actions checks the Python suite, compiles the frontend, submits the sample in Chrome at desktop and mobile sizes and tests the JSON export. Download **dashboard-previews** from a successful [workflow run](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml?query=branch%3AModelOps) for browser screenshots. The screenshots show the synthetic example in Chrome.

This is a single-user portfolio project. Run it locally with trusted inputs. It has no user authentication or multi-tenant isolation. The demo is for learning and evaluation.

Maintained by [Krishna Sali](https://github.com/Krishnasali) · Developed with AI assistance.
