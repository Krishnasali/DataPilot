# VisionOCR

[![Verify](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml/badge.svg?branch=VisionOCR)](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml) · Python 3.12 · FastAPI · React · TypeScript

Read invoices, inspect source lines and reconcile subtotal, tax and total.

![VisionOCR desktop dashboard](docs/desktop.png)

[Mobile screenshot](docs/mobile.png) · [Sample metrics](preview.svg)

## Try the workflow

The sample is editable text. Try changing the grand total by one unit. For real OCR, submit a clear PNG, JPEG or single-invoice PDF with up to six pages. The local Tesseract engine reads English using page segmentation mode 6. High contrast mode applies a fixed threshold. The image test renders synthetic amounts and checks Tesseract output.

The parser recognizes common English labels, dates with numeric separators, decimal points and optional comma grouping. Multiple lines matching one field are marked ambiguous. Decimal arithmetic checks the stated total against subtotal plus one tax amount. Use the JSON output and the source evidence together. This template does not cover split GST, discounts or international number formats. Verify extracted values before bookkeeping.

## How it works

```mermaid
flowchart LR
  A["Rasterize and normalize"] --> B["Extract labeled fields"] --> C["Reconcile decimal amounts"]
```

[Analysis engine](engine.py) · [HTTP API](app.py) · [Dashboard](web/src/main.tsx) · [Domain tests](test_engine.py)

## Get this project

This project lives on its own branch. Clone just that branch to a separate directory.

```sh
git clone --single-branch --branch VisionOCR https://github.com/Krishnasali/DataPilot.git VisionOCR
cd VisionOCR
```

## Start with Docker

Run from the project root. Open [the dashboard](http://127.0.0.1:8000) and use the sample input first.

```sh
docker build -t visionocr .
docker run --rm -p 127.0.0.1:8000:8000 visionocr
```

The single container uses SQLite for recent activity. For persistent PostgreSQL history, set a local, URL-safe `DB_PASSWORD` in your environment or an untracked `.env` file and run `docker compose up --build`. Remember to stop the standalone container first. The activity table stores mode and timestamp only.

## Native development

On a native installation, first install **tesseract-ocr fonts-dejavu-core** or its equivalent for your OS. Docker includes these utilities. Use Python 3.12 and Node.js 22. Create and activate a virtual environment before installing dependencies.

```sh
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux and macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix web install
npm --prefix web run build
python -m uvicorn app:app --reload
```

Open [interactive API docs](http://127.0.0.1:8000/docs). Try `GET /api/demo`, then submit a multipart request to `POST /api/analyze`. The fields are `mode`, `query` and optional `files`. The allowed modes are **Automatic**, **High contrast**. The upload limit is 16 MiB total. Reset restores the sample. Download JSON for analysis or print the report to PDF.

## Verification

Run `python -m unittest -v` from the repository root. GitHub Actions checks the Python suite, compiles the frontend, submits the sample in Chrome at desktop and mobile sizes and tests the JSON export. Download **dashboard-previews** from a successful [workflow run](https://github.com/Krishnasali/DataPilot/actions/workflows/verify.yml?query=branch%3AVisionOCR) for browser screenshots. The screenshots show the synthetic example in Chrome.

This is a single-user portfolio project. Run it locally with trusted inputs. It has no user authentication or multi-tenant isolation. The demo is for learning and evaluation.

Maintained by [Krishna Sali](https://github.com/Krishnasali) · Developed with AI assistance.
