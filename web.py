"""검색 전용 웹 앱. 수집과 색인은 운영자가 기존 CLI로 실행한다."""

import json
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from time import perf_counter

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from indexer import database, index_documents, initialize, words
from search import search

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"


def create_app(path, *, demo=False):
    @asynccontextmanager
    async def lifespan(app):
        initialize(path)
        if demo:
            with database(path) as conn:
                empty = not conn.execute("SELECT 1 FROM documents LIMIT 1").fetchone()
            if empty:
                samples = (ROOT / "examples" / "starter.json").read_text(encoding="utf-8")
                index_documents(path, json.loads(samples))
        yield

    app = FastAPI(title="Gnuvil Search", lifespan=lifespan, redoc_url=None)

    @app.exception_handler(sqlite3.Error)
    async def unavailable(request, exc):
        return JSONResponse({"error": "색인에 연결할 수 없습니다."}, status_code=503)

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC / "index.html")

    @app.get("/health")
    def health():
        with database(path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        return {"status": "ok", "documents": count}

    @app.get("/search")
    def results(q: str = "", mode: str = "AND", limit: int = 10, offset: int = 0,
                rank: str = "tfidf"):
        start = perf_counter()
        try:
            data = search(path, q, mode, limit, offset, rank=rank)
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        data["elapsed_ms"] = round((perf_counter() - start) * 1000, 2)
        return data

    @app.get("/topics")
    def topics():
        with database(path) as conn:
            rows = conn.execute("""
                SELECT term FROM postings JOIN documents ON documents.id = doc_id
                WHERE LENGTH(term) BETWEEN 2 AND 10 AND instr(lower(title), term) > 0
                GROUP BY term
                ORDER BY COUNT(*) DESC, LENGTH(term) DESC, term LIMIT 4
            """)
            return [row[0] for row in rows]

    @app.get("/suggest")
    def suggest(q: str = Query("", max_length=256)):
        tokens = words(q)
        if not tokens:
            return []
        prefix = tokens[-1]
        # 색인 토큰은 한글, 영문, 숫자로만 구성된다.
        with database(path) as conn:
            rows = conn.execute("""
                SELECT term FROM postings WHERE term GLOB ?
                GROUP BY term ORDER BY COUNT(*) DESC, LENGTH(term), term LIMIT 6
            """, (prefix + "*",))
            return [" ".join([*tokens[:-1], row[0]]) for row in rows]

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app(os.environ.get("GNUVIL_DB", "data/search.sqlite3"),
                 demo=os.environ.get("GNUVIL_DEMO", "0") == "1")
