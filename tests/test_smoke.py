"""Offline release smoke tests; never connect to a broker or place orders."""
from __future__ import annotations

import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from run import make_server


class LocalAppSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = make_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def get(self, path: str = "/"):
        with urlopen(self.base + path, timeout=10) as response:
            return response.status, response.headers, response.read().decode("utf-8")

    def test_main_routes_render_and_include_security_headers(self):
        expected = {
            "/": "OPTIONS MARKETFLOW",
            "/demo": "OPTIONS MARKETFLOW",
            "/settings": "Options MarketFlow visual controls",
            "/paper": "Paper Trading",
            "/documentation": "Options MarketFlow",
        }
        for path, marker in expected.items():
            with self.subTest(path=path):
                status, headers, body = self.get(path)
                self.assertEqual(status, 200)
                self.assertIn(marker.lower(), body.lower())
                self.assertEqual(headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(headers.get("X-Frame-Options"), "DENY")
                self.assertEqual(headers.get("Cache-Control"), "no-store")

    def test_settings_expose_editable_fire_threshold(self):
        _, _, body = self.get("/settings")
        self.assertIn('data-pref="fire-threshold"', body)
        self.assertIn('min="1" max="100" step="0.5"', body)

    def test_catalogue_and_simulation_are_available_offline(self):
        status, _, body = self.get("/__one/oi/catalogue")
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith("{"))
        status, _, body = self.get("/simulation/__one/oi/chain?symbol=NSE%3ANIFTY50-INDEX")
        self.assertEqual(status, 200)
        self.assertTrue(body.startswith("{"))

    def test_rejects_untrusted_host_header(self):
        request = Request(self.base + "/", headers={"Host": "example.invalid"})
        with self.assertRaises(HTTPError) as error:
            urlopen(request, timeout=10)
        self.assertEqual(error.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
