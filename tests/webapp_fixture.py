"""Local UI fixture server. Never contacts BigQuery or produces report evidence."""
import argparse
import time
import json
from pathlib import Path
import re

from app.bigquery import BigQueryError
from app.server import create_server
from app.service import Service


class FixtureService:
    def __init__(self):
        self.product_row = {"product_id": 102, "product_name": "UI fixture <script>",
                            "price": 12.5, "description": "Local fixture only"}

    def config(self):
        return {**Service().config(), "project": "ui-fixture-project", "fixture": True}

    def connections(self):
        return {"project":"ui-fixture-project","baseline_reference":"phase-3 / 6d00842 (fixture)",
                "authentication":"Fixture only; no credentials used", "ok":True,
                "checks":[{"service":name,"ok":True,"detail":"Fixture only; no Cloud request was submitted."}
                          for name in ("BigQuery","Vertex AI")]}

    def query(self, data, execute=False):
        time.sleep(1)
        if data.get("parameters", {}).get("product_id") == "999":
            raise BigQueryError("Fixture connection error; no Cloud job was submitted")
        estimate = {"estimate_bytes": 69084712, "sql": "SELECT 1; -- UI fixture only"}
        if not execute:
            return estimate
        return {**estimate, "bytes_processed": 69084712, "bytes_billed": 69206016,
                "elapsed_ms": 492, "cache_hit": False, "total_rows": 1, "truncated": False,
                "rows": [dict(self.product_row)], "query_plan": [],
                "console_url": "https://console.cloud.google.com/bigquery"}

    def product(self, data):
        return {"rows": [dict(self.product_row)]}

    def update_product(self, data):
        for field in ("price", "name", "description"):
            key = "product_name" if field == "name" else field
            if data["expected_" + field] != self.product_row[key]:
                raise BigQueryError("Product changed since loading; reload and review")
        self.product_row.update(price=float(data["new_price"]), product_name=data["new_name"],
                                description=data["new_description"])
        return {"message": "Fixture product saved; no Cloud data changed", "rows": [dict(self.product_row)]}

    def delete_order(self, data):
        if data.get("confirmation") != "DELETE " + str(data.get("order_id")):
            raise ValueError("Confirm the order ID before deleting")
        return {"rows": [{"deleted_order_id": data["order_id"]}]}

    def configured(self):
        return self

    def chat(self, data, emit=None):
        # Synthetic timings/job IDs; never use these outputs as Cloud evidence.
        from app.agent_chat import validate
        question,history=validate(data)
        emit=emit or (lambda *args:None)
        emit("connected",{"protocol":"2025-11-25","tools":["catalog_by_budget","frequently_bought_together"]})
        time.sleep(.15)
        if "error" in question.lower():raise RuntimeError("Fixture Vertex connection error; no Cloud request submitted")
        if "clarify" in question.lower():
            return {"test_fixture":True,"status":"no_tool_selected","context_turns":len(history),"elapsed_ms":300,
                    "answer":"Which category and budget would you like?", "mcp_events":[]}
        pairs="102" in question
        tool="frequently_bought_together" if pairs else "catalog_by_budget"
        numbers=re.findall(r'\d+',question)
        budget=int(numbers[-1]) if numbers else 50
        args={"product_id":102} if pairs else {"category":"Toys","budget":budget}
        emit("tool_selected",{"name":tool,"arguments":args});time.sleep(.2)
        source=Path(__file__).resolve().parents[1]/"evidence/phase3-retrospective/agent/catalog.json"
        rows=json.loads(source.read_text())["tool_result"]["structuredContent"]["rows"]
        rows[0]["product_name"]="Fixture <script>alert('x')</script>"
        if pairs:
            rows=[{k:r[k] for k in ("product_id","product_name","brand","category")} | {"orders_purchased_together":12-i*2} for i,r in enumerate(rows)]
        else:rows=[r for r in rows if r["price"]<=budget]
        if "empty" in question.lower():rows=[]
        p={"test_fixture":True,"tool":tool,"query_id":"Q05" if pairs else "Q02","parameters":args,
           "rows":rows,"total_rows":len(rows),"truncated":False,"job_id":"ui_fixture_only",
           "project":"ui-fixture-project","location":"US","estimate_bytes":75421,
           "bytes_processed":75421,"bytes_billed":10485760,"elapsed_ms":217,"cache_hit":False}
        emit("tool_result",p);time.sleep(.3)
        return {"test_fixture":True,"question":question,"project":"ui-fixture-project","model_endpoint":"fixture://no-live-model",
                "status":"complete","answer":{"answer":"Fixture answer based on the displayed rows. No Cloud calls were made.",
                "product_ids":[r["product_id"] for r in rows]},"selected_tool":{"name":tool,"args":args},
                "tool_result":{"structuredContent":p},"context_turns":len(history),"elapsed_ms":900,
                "grounding_check":{"passes":True},"mcp_events":[{"fixture":True}]}

    def table_details(self):
        return [{"table": "products", "rows": "205", "logical_bytes": "3703390"}]

    def refresh(self):
        return {"message": "Fixture summaries refreshed", "jobs": []}

    def reset(self, confirmation):
        if confirmation != "RESET ui-fixture-project":
            raise ValueError("Type RESET followed by the selected project ID to confirm")
        return {"message": "Fixture reset completed", "checks_passed": True,
                "checks": {"rows": [{"table_name": "products", "source_rows": 205,
                                      "copied_rows": 205, "counts_match": "OK", "key_check": "unique"}]},
                "orphans": {"rows": []}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8002)
    args = parser.parse_args()
    server = create_server(port=args.port, service=FixtureService())
    print(f"UI FIXTURES ONLY: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
