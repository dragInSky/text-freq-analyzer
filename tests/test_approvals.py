import os
from pathlib import Path
import unittest

from fastapi.testclient import TestClient

os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8").strip()


class ApprovalTests(unittest.TestCase):
    client = TestClient(app)

    def test_index_html_snapshot(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        expected = _load_fixture("index.approved.html")
        self.assertEqual(response.text.strip(), expected)


if __name__ == "__main__":
    unittest.main()
