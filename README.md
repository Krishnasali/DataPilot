# CodeSense

[![Verify](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml/badge.svg?branch=CodeSense)](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml) · Python 3.12 · FastAPI · React · TypeScript

Find complex branches, repeated function bodies and common Python maintenance pitfalls.

![CodeSense desktop dashboard](docs/desktop.png)

[Mobile screenshot](docs/mobile.png) · [Sample metrics](preview.svg)

## Try the workflow

Paste Python or upload up to ten modules. The Python AST is inspected without running the uploaded code. The analyzer flags bare exception handlers, equality comparisons with None, mutable literal defaults, functions with complexity of at least eight, long bodies and exact body duplicates. Nested function complexity is counted separately.

Run **python review.py engine.py app.py** for GitHub Actions warning annotations. Add **--fail-on-findings** to use the rules as a local quality gate. The included verification workflow runs this adapter on repository modules. The optional AI mode shares the submitted source and findings with the configured endpoint.

Counts are heuristics. Aliases and dynamic behavior are outside this review. A repeated implementation may be intentional.

### Optional language model

Choose the AI mode only when you intend to share the relevant text with a configured endpoint. Set `LLM_URL` to the complete OpenAI-compatible chat completions URL and `LLM_MODEL` to a model served there. Supply `LLM_KEY` through the process environment if required. A local endpoint such as `http://127.0.0.1:11434/v1/chat/completions` can keep inference on your machine. Do not commit credentials. The default mode works without these settings.

## How it works

```mermaid
flowchart LR
  A["Parse Python"] --> B["Count decisions"] --> C["Emit line-level guidance"]
```

[Analysis engine](engine.py) · [HTTP API](app.py) · [Dashboard](web/src/main.tsx) · [Domain tests](test_engine.py)

## Get this project

This project lives on its own branch. Clone just that branch to a separate directory.

```sh
git clone --single-branch --branch CodeSense https://github.com/Krishnasali/DataPilot.git CodeSense
cd CodeSense
```

## Start with Docker

Run from the project root. Open [the dashboard](http://127.0.0.1:8000) and use the sample input first.

```sh
docker build -t codesense .
docker run --rm -p 127.0.0.1:8000:8000 codesense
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

Open [interactive API docs](http://127.0.0.1:8000/docs). Try `GET /api/demo`, then submit a multipart request to `POST /api/analyze`. The fields are `mode`, `query` and optional `files`. The allowed modes are **Static review**, **AI suggestions**. The upload limit is 16 MiB total. Reset restores the sample. Download JSON for analysis or print the report to PDF.

## Verification

Run `python -m unittest -v` from the repository root. GitHub Actions checks the Python suite, compiles the frontend, submits the sample in Chrome at desktop and mobile sizes and tests the JSON export. Download **dashboard-previews** from a successful [workflow run](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml?query=branch%3ACodeSense) for browser screenshots. The screenshots show the synthetic example in Chrome.

This is a single-user portfolio project. Run it locally with trusted inputs. It has no user authentication or multi-tenant isolation. The demo is for learning and evaluation.

Maintained by [Krishna Sali](https://github.com/Krishnasali) · Developed with AI assistance.
