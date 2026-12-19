# DataPilot

[![Verify](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml/badge.svg)](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml) · Python 3.12 · FastAPI · React · TypeScript

Group records, inspect generated SQL or project a numeric trend.

![DataPilot desktop dashboard](docs/desktop.png)

[Mobile screenshot](docs/mobile.png) · [Sample metrics](preview.svg)

## Try the workflow

Drop a CSV or XLSX workbook into the form. Start with **Profile columns**, then try **Ask data** with `average revenue by city`, `count by city` or `max orders`. Use **Forecast** with the name of one numeric column.

Exact duplicate records are removed. Column names are normalized, missing cells remain null and generated queries use a small allowlist of SQL operations. The rules parser understands a measure and an optional group. Inspect the SQL before relying on the result. It does not implement filters or joins. The five-step forecast fits a linear trend with a final-quarter holdout. Sort and aggregate your data to equally spaced observations first.

The optional AI planner receives the column names, numeric types and question. Its proposed plan must pass the same field and operation checks as a local question.

### Optional language model

Choose the AI mode only when you intend to share the relevant text with a configured endpoint. Set `LLM_URL` to the complete OpenAI-compatible chat completions URL and `LLM_MODEL` to a model served there. Supply `LLM_KEY` through the process environment if required. A local endpoint such as `http://127.0.0.1:11434/v1/chat/completions` can keep inference on your machine. Do not commit credentials. The default mode works without these settings.

## How it works

```mermaid
flowchart LR
  A["Clean CSV or Excel"] --> B["Plan a group or trend"] --> C["SQLite or regression"]
```

[Analysis engine](engine.py) · [HTTP API](app.py) · [Dashboard](web/src/main.tsx) · [Domain tests](test_engine.py)

## Start with Docker

Run from the project root. Open [the dashboard](http://127.0.0.1:8000) and use the sample input first.

```sh
docker build -t datapilot .
docker run --rm -p 127.0.0.1:8000:8000 datapilot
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

Open [interactive API docs](http://127.0.0.1:8000/docs). Try `GET /api/demo`, then submit a multipart request to `POST /api/analyze`. The fields are `mode`, `query` and optional `files`. The allowed modes are **Ask data**, **Profile columns**, **Forecast**, **AI question**. The upload limit is 16 MiB total. Reset restores the sample. Download JSON for analysis or print the report to PDF.

## Verification

Run `python -m unittest -v` from the repository root. GitHub Actions checks the Python suite, compiles the frontend, submits the sample in Chrome at desktop and mobile sizes and tests the JSON export. Download **dashboard-previews** from a successful [workflow run](https://github.com/Krishnasali/DataPilot/actions) for browser screenshots. The screenshots show the synthetic example in Chrome.

This is a single-user portfolio project. Run it locally with trusted inputs. It has no user authentication or multi-tenant isolation. The demo is for learning and evaluation.

Maintained by [Krishna Sali](https://github.com/Krishnasali) · Developed with AI assistance.
