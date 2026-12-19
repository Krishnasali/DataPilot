"""Local registry with atomic activation and append-only model versions."""
import json
import os
from pathlib import Path
from datetime import datetime,timezone
import sqlite3
from contextlib import contextmanager
from uuid import uuid4


@contextmanager
def connection():
    folder=Path(os.getenv('MODEL_DIR','registry'))
    folder.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(folder/'models.db')
    try:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS models (version TEXT PRIMARY KEY, created TEXT, spec TEXT)')
            db.execute('CREATE TABLE IF NOT EXISTS releases (id INTEGER PRIMARY KEY, version TEXT, stamp TEXT)')
            yield db
    finally:
        db.close()


def now():
    return datetime.now(timezone.utc).isoformat()


def register(spec):
    key=uuid4().hex
    with connection() as db:
        db.execute('INSERT INTO models VALUES (?,?,?)',(key,now(),json.dumps(spec,allow_nan=False)))
    return key


def versions():
    with connection() as db:
        rows=db.execute('SELECT version,created,spec FROM models ORDER BY created DESC').fetchall()
        releases=db.execute('SELECT version,stamp FROM releases ORDER BY id DESC LIMIT 20').fetchall()
    return dict(models=[dict(version=k,created=t,features=json.loads(s)['features'],
                             evaluation=json.loads(s)['evaluation']) for k,t,s in rows],
                active=releases[0][0] if releases else None,releases=releases)


def activate(version):
    with connection() as db:
        if not db.execute('SELECT 1 FROM models WHERE version=?',(version,)).fetchone():
            raise KeyError('Version missing')
        db.execute('INSERT INTO releases(version,stamp) VALUES (?,?)',(version,now()))
    return version


def load(version=None):
    with connection() as db:
        if version is None:
            row=db.execute('SELECT version FROM releases ORDER BY id DESC LIMIT 1').fetchone()
            if not row:
                raise KeyError('No active version')
            version=row[0]
        entry=db.execute('SELECT spec FROM models WHERE version=?',(version,)).fetchone()
    if not entry:
        raise KeyError('Version missing')
    return version,json.loads(entry[0])
