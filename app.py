"""Single-user FastAPI service. Uploaded bytes are scoped to one analysis."""
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

from engine import analyze, CONFIG

app = FastAPI(title=CONFIG['name'], version='1.0.0')
LIMIT = 16 * 1024 * 1024


def activity(mode=None):
    """Store only timestamp and mode, never source data or report contents."""
    url = os.getenv('DATABASE_URL')
    if url:
        import psycopg
        db = psycopg.connect(url)
    else:
        db = sqlite3.connect(os.getenv('HISTORY_DB', 'activity.db'))
    try:
        db.execute('CREATE TABLE IF NOT EXISTS activity (stamp TEXT, mode TEXT)')
        if mode:
            placeholders = '%s, %s' if url else '?, ?'
            db.execute(f'INSERT INTO activity VALUES ({placeholders})',
                       (datetime.now(timezone.utc).isoformat(), mode))
        rows = db.execute('SELECT stamp, mode FROM activity ORDER BY stamp DESC LIMIT 12')
        result = rows.fetchall()
        db.commit()
        return result
    finally:
        db.close()


@app.get('/api/config')
def settings():
    return CONFIG


@app.get('/api/history')
def history():
    return activity()


@app.get('/api/demo')
def demo():
    return analyze([], CONFIG['query'], CONFIG['modes'][0])


@app.post('/api/analyze')
def run(query: str = Form('', max_length=30000), mode: str = Form(''),
        files: list[UploadFile] = File(default=[])):
    if mode and mode not in CONFIG['modes']:
        raise HTTPException(422, 'Unknown analysis mode.')
    if len(files) > CONFIG.get('max_files', 1):
        raise HTTPException(422, 'Too many files for this workspace.')
    uploads, left = [], LIMIT
    for item in files:
        content = item.file.read(left + 1)
        left -= len(content)
        if left < 0 or not content:
            raise HTTPException(422, 'Choose nonempty files totaling at most 16 MiB.')
        uploads.append((Path(item.filename or 'input').name, content))
    choice = mode or CONFIG['modes'][0]
    try:
        result = analyze(uploads, query.strip(), choice)
    except (ValueError, UnicodeError, SyntaxError, ImportError, RuntimeError, OSError) as exc:
        raise HTTPException(422, str(exc)[:250] or 'Check your input.') from exc
    except Exception as exc:
        raise HTTPException(422, 'Analysis failed. Check file format and model setup.') from exc
    activity(choice)
    return result


from routes import router
app.include_router(router)
dist = Path(__file__).parent / 'web/dist'
if dist.exists():
    app.mount('/', StaticFiles(directory=dist, html=True), name='dashboard')
