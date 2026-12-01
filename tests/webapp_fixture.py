"""Local UI fixture server. Never contacts BigQuery or produces report evidence."""
import argparse
import time

from app.bigquery import BigQueryError
from app.server import create_server
from app.service import Service


class FixtureService:
    def __init__(self):
        self.product_row = {"product_id": 102, "product_name": "UI fixture <script>",
                            "price": 12.5, "description": "Local fixture only"}

    def config(self):
        return {**Service().config(), "project": "ui-fixture-project"}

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
