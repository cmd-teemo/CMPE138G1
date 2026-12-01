"""Exercise the real HTTP handler with a stub Cloud client; no BigQuery jobs."""
import http.client
import json
import threading
import unittest
from unittest.mock import Mock

from app.bigquery import BigQueryError
from app.server import create_server
from app.service import Service


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.service = Service("test-project")
        self.service.client = Mock()
        self.server = create_server(port=0, service=self.service)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_port
        _, config = self.request("GET", "/api/config")
        self.token = config["csrf"]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, method, path, data=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        payload = None if data is None else json.dumps(data)
        connection.request(method, path, payload, headers or {})
        response = connection.getresponse()
        content = response.read()
        connection.close()
        return response.status, json.loads(content)

    def post(self, path, data, **headers):
        return self.request("POST", path, data,
                            {"X-CSRF-Token": self.token, "Content-Type": "application/json", **headers})

    def test_rejects_untrusted_host_origin_and_missing_csrf_before_cloud(self):
        for response in (
            self.request("GET", "/api/config", headers={"Host": "outside.invalid"}),
            self.request("POST", "/api/reset", {}),
            self.post("/api/refresh", {}, Origin="https://outside.invalid"),
        ):
            self.assertEqual(response[0], 403)
        self.service.client.query.assert_not_called()

    def test_unknown_route_and_invalid_body_are_client_errors(self):
        self.assertEqual(self.post("/api/unknown", {})[0], 404)
        self.assertEqual(self.post("/api/query", [1])[0], 400)
        self.assertEqual(self.post("/api/query", {"parameters": [1]})[0], 400)
        self.service.client.query.assert_not_called()

    def test_bad_delete_and_reset_confirmations_never_reach_cloud(self):
        self.assertEqual(self.post("/api/order/delete", {"order_id": 722351, "confirmation": "WRONG"})[0], 400)
        self.assertEqual(self.post("/api/reset", {"confirmation": "WRONG"})[0], 400)
        self.service.client.query.assert_not_called()

    def test_read_route_returns_real_service_estimate_and_result(self):
        self.service.client.query.side_effect = [
            {"estimate_bytes": 42, "sql": "SELECT 1"},
            {"bytes_processed": 42, "cache_hit": False, "rows": [{"value": 1}]},
        ]
        status, result = self.post("/api/query", {"id": "Q05"})
        self.assertEqual(status, 200)
        self.assertEqual(result["estimate_bytes"], 42)
        self.assertFalse(result["cache_hit"])
        self.assertTrue(self.service.client.query.call_args_list[0].kwargs["dry_run"])

    def test_cloud_failure_returns_an_actionable_error_not_a_false_success(self):
        self.service.client.query.side_effect = BigQueryError("Connection failed; check Jobs history")
        status, result = self.post("/api/query", {"id": "Q05"})
        self.assertEqual(status, 409)
        self.assertIn("check Jobs history", result["error"])


if __name__ == "__main__":
    unittest.main()
