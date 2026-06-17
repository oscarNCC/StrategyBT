import unittest

try:
    from fastapi.testclient import TestClient

    from StrategyBT.api.main import app

    HAS_HTTPX = True
except Exception:
    HAS_HTTPX = False


@unittest.skipUnless(HAS_HTTPX, "httpx required for API tests")
class TestApiSmoke(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_health(self) -> None:
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

    def test_bcda_backtest_and_chart(self) -> None:
        r = self.client.post(
            "/api/backtest/run",
            json={"symbol": "BCDA", "date": "2025-09-18"},
        )
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertGreater(len(data["chart"]["bars"]), 0)
        self.assertEqual(len(data["trades"]), 1)
        self.assertEqual(len(data["chart"]["markers"]), 2)

        rid = data["record_id"]
        r2 = self.client.get(
            "/api/chart",
            params={"symbol": "BCDA", "date": "2025-09-18", "record_id": rid},
        )
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(len(r2.json()["markers"]), 2)


if __name__ == "__main__":
    unittest.main()
