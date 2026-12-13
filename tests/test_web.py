import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from indexer import index_documents, initialize
from web import create_app


class WebTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "search.sqlite3"

    def test_search_only_and_input_errors(self):
        with TestClient(create_app(self.db)) as client:
            self.assertEqual(client.get("/health").json()["documents"], 0)
            self.assertEqual(client.post("/crawl", json={}).status_code, 404)
            self.assertEqual(client.get("/search?q=검색").json()["results"], [])
            for query in ("", "q=!!!", "q=검색&limit=0", "q=a&offset=-1",
                          "q=a&rank=unknown", "q=a&mode=X"):
                self.assertEqual(client.get("/search?" + query).status_code, 400)

    def test_demo_and_live_index(self):
        with TestClient(create_app(self.db, demo=True)) as client:
            self.assertEqual(client.get("/health").json()["documents"], 20)
            self.assertIn("메모리", client.get("/suggest?q=메모").json())
            for topic in client.get("/topics").json():
                self.assertGreater(client.get("/search", params={"q": topic}).json()["total"], 0)
            data = client.get("/search?q=메모리&rank=bm25").json()
            self.assertIn("가상 메모리", data["results"][0]["title"])
            doc = dict(url=data["results"][0]["url"], title="수정문서", body="추가내용")
            index_documents(self.db, [doc])
            self.assertEqual(client.get("/search?q=추가내용").json()["total"], 1)
        with TestClient(create_app(self.db, demo=True)) as client:
            self.assertEqual(client.get("/search?q=수정문서").json()["total"], 1)

    def test_ranking_and_pages_on_existing_database(self):
        initialize(self.db)
        index_documents(self.db, [
            dict(url="https://example.org/1", title="cat", body="dog"),
            dict(url="https://example.org/2", title="cat", body="cat dog dog dog"),
            dict(url="https://example.org/3", title="dog", body="dog dog dog dog"),
        ])
        with TestClient(create_app(self.db, demo=True)) as client:
            self.assertEqual(client.get("/health").json()["documents"], 3)
            self.assertEqual(client.get("/search?q=cat").json()["results"][0]["id"], 1)
            page = client.get("/search?q=cat&rank=bm25&limit=1").json()
            self.assertEqual(page["results"][0]["id"], 2)
            self.assertEqual(page["total"], 2)
            page2 = client.get("/search?q=cat&rank=bm25&limit=1&offset=1").json()
            self.assertEqual(page2["results"][0]["id"], 1)
            self.assertEqual(client.get("/search?q=cat+dog&mode=OR").json()["total"], 3)
            self.assertEqual(client.get("/search?q=cat+dog&mode=AND").json()["total"], 2)
