"""역색인을 조회하고 TF-IDF 또는 BM25로 순위를 계산한다."""

import math
from collections import Counter

from indexer import database, forms, words


def snippet(body, terms):
    lower = body.lower()
    hits = [pos for term in terms if (pos := lower.find(term)) >= 0]
    start = max(0, min(hits, default=0) - 35)
    return ("…" if start else "") + body[start:start + 160] + ("…" if start + 160 < len(body) else "")


def search(path, query, mode="AND", limit=10, offset=0, *, rank="tfidf"):
    mode = mode.upper()
    terms = list(dict.fromkeys(words(query)))
    if not terms or len(query) > 256:
        raise ValueError("검색어는 한글·영문·숫자를 포함한 1~256자여야 합니다.")
    if mode not in {"AND", "OR"} or not 1 <= limit <= 100 or offset < 0:
        raise ValueError("mode는 AND/OR, limit은 1~100, offset은 0 이상이어야 합니다.")
    if rank not in {"tfidf", "bm25"}:
        raise ValueError("rank는 tfidf 또는 bm25여야 합니다.")
    hits = Counter()
    scores = Counter()
    with database(path) as conn:
        conn.execute("BEGIN")
        total_docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        if rank == "bm25":
            average = conn.execute("SELECT AVG(length) FROM documents").fetchone()[0] or 1
            k1, b = 1.2, 0.75
        for term in terms:
            variants = forms(term)
            marks = ",".join("?" for _ in variants)
            rows = conn.execute(f"""
                SELECT doc_id, MAX(frequency) AS freq, length
                FROM postings JOIN documents ON doc_id=id
                WHERE term IN ({marks}) GROUP BY doc_id
            """, variants).fetchall()
            idf = 1 + math.log((1 + total_docs) / (1 + len(rows)))
            if rank == "bm25":
                idf = math.log1p((total_docs - len(rows) + 0.5) / (len(rows) + 0.5))
            for row in rows:
                doc_id = row["doc_id"]
                hits[doc_id] += 1
                freq, length = row["freq"], row["length"]
                if rank == "bm25":
                    norm = k1 * (1 - b + b * length / average)
                    scores[doc_id] += idf * freq * (k1 + 1) / (freq + norm)
                else:
                    scores[doc_id] += freq / length * idf
        candidates = [i for i in scores if mode == "OR" or hits[i] == len(terms)]
        candidates.sort(key=lambda i: (-scores[i], i))
        results = []
        variants = {v for term in terms for v in forms(term)}
        for i in candidates[offset:offset + limit]:
            row = conn.execute("SELECT url, title, body FROM documents WHERE id=?", (i,)).fetchone()
            results.append({"id": i, "url": row["url"], "title": row["title"],
                            "snippet": snippet(row["body"], variants), "score": round(scores[i], 8)})
    return {"query": query, "mode": mode, "total": len(candidates), "limit": limit,
            "offset": offset, "results": results}
