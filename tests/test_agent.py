"""Exercise the actual MCP boundary and the host's SQL/grounding restrictions."""
import json
import unittest

from agent.host import MCPClient, run
from agent.mcp_server import Server, PROTOCOL
from agent.tools import TOOLS, call, validate


class FakeDB:
    maximum_bytes = 100_000_000

    def __init__(self, estimate=25_402_504):
        self.estimate = estimate
        self.calls = []

    def query(self, sql, values, **kwargs):
        self.calls.append((sql, values, kwargs))
        if kwargs.get("dry_run"):
            return {"estimate_bytes": self.estimate}
        return {"job_id": "fixture", "project": "test-project", "location": "US",
                "bytes_processed": self.estimate, "bytes_billed": self.estimate,
                "elapsed_ms": 200, "cache_hit": False, "rows": [{"product_id": 101}],
                "total_rows": 1, "truncated": False}


class AgentTests(unittest.TestCase):
    def test_fixed_query_and_parameter_binding(self):
        db = FakeDB()
        result = call(db, "catalog_by_budget", {"category": "Toys' OR TRUE --", "budget": 50})
        self.assertFalse(result["isError"])
        self.assertNotIn("Toys'", db.calls[1][0])
        self.assertIn("@category", db.calls[1][0])
        self.assertEqual(db.calls[1][1]["category"], "Toys' OR TRUE --")
        self.assertEqual(db.calls[1][2]["max_rows"], 5)

    def test_unapproved_tools_and_arguments_never_query(self):
        invalid = [("run_sql", {"sql": "SELECT 1"}),
                   ("recommend_from_history", {"customer_id": True}),
                   ("recommend_from_history", {"customer_id": -1}),
                   ("recommend_from_history", {"customer_id": 1, "sql": "DROP TABLE x"}),
                   ("catalog_by_budget", {"category": "Toys", "budget": float("inf")}),
                   ("catalog_by_budget", {"category": "Toys", "budget": 10001})]
        for name, arguments in invalid:
            with self.subTest(arguments=arguments):
                db = FakeDB()
                with self.assertRaises(ValueError):
                    call(db, name, arguments)
                self.assertEqual(db.calls, [])

    def test_byte_cap_stops_execution(self):
        db = FakeDB(100_000_001)
        with self.assertRaises(ValueError):
            call(db, "recommend_from_history", {"customer_id": 29858})
        self.assertEqual(len(db.calls), 1)

    def test_lifecycle_and_errors(self):
        s = Server(FakeDB())
        def request(method, params=None):
            return s.handle({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
        self.assertIn("error", request("tools/list"))
        self.assertEqual(request("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                              "clientInfo": {"name": "test", "version": "1"}})["result"]["protocolVersion"], PROTOCOL)
        s.handle({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertEqual(len(request("tools/list")["result"]["tools"]), 3)
        self.assertTrue(request("tools/call", {"name": "sql", "arguments": {}})["result"]["isError"])

    def test_real_stdio_handshake_and_unknown_tool(self):
        # No credentials/network needed: the actual subprocess rejects before querying.
        client = MCPClient("test-project")
        try:
            tools = client.start()
            self.assertEqual({t["name"] for t in tools}, {t["name"] for t in TOOLS})
            self.assertTrue(client.request("tools/call", {"name": "run_sql", "arguments": {}})["isError"])
        finally:
            client.close()
        self.assertEqual(client.proc.returncode, 0)

    def test_host_rejects_hallucinated_product_ids(self):
        class MCP:
            events = []
            def start(self): return TOOLS
            def request(self, *args): return call(FakeDB(), "recommend_from_history", {"customer_id": 29858})
        class Model:
            url = "fixture://not-a-live-model"
            def generate(self, contents, tools, final=False):
                parts = [{"text": json.dumps({"answer": "Invented", "product_ids": [999]})}] if final else [
                    {"functionCall": {"name": "recommend_from_history", "args": {"customer_id": 29858}}}]
                return {"candidates": [{"content": {"role": "model", "parts": parts}}]}, 1
        result = run("test-project", "Fixture", Model(), MCP())
        self.assertEqual(result["status"], "invalid_grounding")
        self.assertFalse(result["grounding_check"]["passes"])
        self.assertEqual(result["answer"]["product_ids"], [])


if __name__ == "__main__":
    unittest.main()
