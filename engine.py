"""Translate a constrained set of analytical intents into inspectable SQLite queries."""
import io
import json
import re
import sqlite3
import zipfile

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from llm import complete

CONFIG = dict(name="DataPilot", title="Explore your data", action="Run analysis",
              description="Group records, inspect generated SQL or project a numeric trend.",
              accept=".csv,.xlsx", prompt="Question", query="Total revenue by city",
              modes=["Ask data", "Profile columns", "Forecast", "AI question"])
SAMPLE = """city,week,revenue,orders
Pune,1,12800,90
Nagpur,1,9900,76
Latur,1,7300,55
Pune,2,14100,93
Nagpur,2,11000,81
Latur,2,8500,68
Pune,3,16900,114
Nagpur,3,12400,87
Latur,3,9200,74
Pune,4,19100,121
Nagpur,4,12900,89
Latur,4,10800,80
"""


def load(files):
    name, content = files[0] if files else ('demo.csv', SAMPLE.encode())
    if name.lower().endswith('.xlsx'):
        with zipfile.ZipFile(io.BytesIO(content)) as book:
            if sum(z.file_size for z in book.infolist()) > 40_000_000:
                raise ValueError("Workbook expands beyond 40 MB.")
        frame = pd.read_excel(io.BytesIO(content), nrows=20001)
    else:
        frame = pd.read_csv(io.BytesIO(content), nrows=20001)
    if frame.empty or len(frame) > 20000 or len(frame.columns) > 80:
        raise ValueError("Choose 1–20,000 records with at most 80 columns.")
    frame.columns = [re.sub(r'\W+', '_', str(c).lower()).strip('_') for c in frame]
    if frame.columns.duplicated().any() or '' in frame.columns:
        raise ValueError("Use unique headers containing letters or numbers.")
    return frame.replace([np.inf, -np.inf], np.nan).drop_duplicates()


def plan(frame, query, ai=False):
    cols = frame.columns.tolist()
    numbers = frame.select_dtypes('number').columns.tolist()
    if ai:
        output = complete('Return only JSON with fields op (SUM, AVG, MIN, MAX, COUNT), '
                          'column and group. Use exact column names or null for no group.',
                          json.dumps(dict(columns=cols, numeric=numbers, question=query)))
        result = json.loads(output)
        op, col, group = result['op'], result.get('column'), result.get('group')
    else:
        q = query.lower()
        op = next((v for k, v in [('count|how many', 'COUNT'), ('average|mean|avg', 'AVG'),
                                  ('minimum|min', 'MIN'), ('maximum|max', 'MAX'), ('sum|total', 'SUM')]
                   if re.search(r'\b(' + k + r')\b', q)), None)
        metric, sep, grouping = q.partition(' by ')
        def find(options, text):
            return next((c for c in sorted(options, key=len, reverse=True)
                         if re.search(r'\b'+re.escape(c).replace('_', '[_ ]')+r'\b', text)), None)
        col, group = find(numbers, metric), find(cols, grouping)
        if sep and not group:
            raise ValueError('Unknown grouping column. Use Profile columns to inspect headers.')
    if op not in ('SUM', 'AVG', 'MIN', 'MAX', 'COUNT') or (op != 'COUNT' and col not in numbers):
        raise ValueError("Try 'average revenue by city' or 'count by city'.")
    if group is not None and group not in cols:
        raise ValueError('Invalid grouping field.')
    # Only normalized identifiers from the actual table and allowlisted operations reach SQL.
    value = '*' if op == 'COUNT' else f'"{col}"'
    key = f'"{group}"' if group else "'All rows'"
    return f'SELECT {key}, {op}({value}) AS result FROM dataset GROUP BY 1 ORDER BY 2 DESC LIMIT 100'


def analyze(files, query, mode):
    frame = load(files)
    nulls = int(frame.isna().sum().sum())
    metrics = {"Unique rows": len(frame), "Columns": len(frame.columns), "Missing cells": nulls}
    if mode == 'Profile columns':
        rows = [[c, str(frame[c].dtype), int(frame[c].nunique()), int(frame[c].isna().sum())] for c in frame]
        return dict(metrics=metrics, heading="Distinct values by column",
                    summary="Exact duplicate rows are removed before profiling.",
                    chart=[[r[0], r[2]] for r in rows], columns=['Column','Type','Distinct','Missing'], rows=rows)
    if mode == "Forecast":
        col = next((c for c in frame.select_dtypes('number') if c in query.lower()), None)
        if not col:
            raise ValueError('Enter the numeric target name.')
        series = frame[col].dropna().to_numpy()
        if len(series) < 8:
            raise ValueError('At least eight observations are needed.')
        x = np.arange(len(series)).reshape(-1, 1)
        train = int(.75 * len(x))
        fit = LinearRegression().fit(x[:train], series[:train])
        mae = abs(fit.predict(x[train:]) - series[train:]).mean()
        values = fit.fit(x, series).predict(np.arange(len(x), len(x)+5).reshape(-1, 1))
        rows = [[f'Row {i+len(x)+1}', round(float(v), 2)] for i,v in enumerate(values)]
        return dict(metrics=metrics, heading="Five-step linear projection", rows=rows, chart=rows,
                    columns=['Position', col], summary=f"Holdout MAE {mae:,.2f}. Input rows must be equally spaced in time.")
    sql = plan(frame, query, mode=='AI question')
    with sqlite3.connect(':memory:') as db:
        frame.to_sql('dataset', db, index=False)
        rows = [['(missing)' if a is None else str(a), round(b, 3) if b is not None else None]
                for a,b in db.execute(sql)]
    return dict(metrics=metrics, heading="Groups ranked by result",
                summary=f"{rows[0][0]} leads the result with {rows[0][1]}. Showing up to 100 groups.",
                chart=[r for r in rows if r[1] is not None][:20], detail=sql,
                columns=['Group','Result'], rows=rows, note='Duplicates removed. Aggregates skip missing measures. COUNT counts rows.')
