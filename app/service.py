"""Operations exposed to the local UI. SQL is selected here, never supplied by a browser."""
from .bigquery import Client
from .queries import SQL, READS, blocks, workload
import threading
from .agent_chat import AgentBusy, chat
from .connections import check as check_connections


class Service:
    def __init__(self, project=None):
        self.project = project
        self.client = Client(project) if project else None
        self.agent_lock = threading.Lock()

    def configured(self):
        if self.client is None:
            raise ValueError("Restart with python3 -m app --project YOUR_PROJECT_ID")
        return self.client

    def config(self):
        return {"project": self.project, "dataset": "cmpe138_project", "location": "US",
                "maximum_bytes_billed": 500_000_000,
                "queries": [{"id": k, "title": v["title"]} for k, v in workload().items() if k in READS]}

    def query(self, data, execute=False):
        client = self.configured()
        key = data.get("id", "Q05")
        if key not in READS:
            raise ValueError("Select a read workload query")
        sql = workload(data.get("design", "before"))[key]["sql"]
        values = data.get("parameters", {})
        if not isinstance(values, dict):
            raise ValueError("Query parameters must be a JSON object")
        estimate = client.query(sql, values, dry_run=True)
        if not execute:
            return estimate
        return {**client.query(sql, values, label=key.lower()), **estimate}

    def chat(self, data, emit=None):
        self.configured()
        if not self.agent_lock.acquire(blocking=False):
            raise AgentBusy("Another agent question is running. Wait for its answer, then retry.")
        try:
            return chat(self.project, data, emit=emit)
        finally:
            self.agent_lock.release()

    def connections(self):
        self.configured()
        if not self.agent_lock.acquire(blocking=False):
            raise AgentBusy("An agent request or connection check is already running. Wait, then retry.")
        try:
            return check_connections(self.project)
        finally:
            self.agent_lock.release()

    def refresh(self):
        client = self.configured()
        return {"jobs": [client.query(q["sql"], label="refresh_" + key.lower())
                         for key, q in blocks("tuning.sql").items()],
                "message": "Both summaries rebuilt from the current base tables"}

    def reset(self, confirmation):
        client = self.configured()
        if confirmation != "RESET " + self.project:
            raise ValueError("Type RESET followed by the selected project ID to confirm")
        seed = client.query((SQL / "seed.sql").read_text(), label="reset")
        refreshed = self.refresh()
        checks = client.query((SQL / "check-seed.sql").read_text(), label="check_seed")
        orphans = client.query((SQL / "check-orphans.sql").read_text(), label="check_orphans")
        ok = (len(checks["rows"]) == 6 and all(
            r["counts_match"] == "OK" and r["key_check"] == "unique" for r in checks["rows"]))
        ok = ok and len(orphans["rows"]) == 3 and all(
            r["orphan_rows"] == 0 or not r["declared"] for r in orphans["rows"])
        required_fks = {"orders.customer_id -> customers", "order_items.order_id -> orders"}
        ok = ok and required_fks <= {r["foreign_key"] for r in orphans["rows"] if r["declared"]}
        warnings = [r for r in orphans["rows"] if r["orphan_rows"] > 0]
        return {"seed": seed, **refreshed, "checks": checks, "orphans": orphans, "checks_passed": ok,
                "integrity_warnings": warnings,
                "message": ("Reset completed; source has unresolved product references. Inspect orphan counts below."
                            if ok and warnings else "Reset and integrity checks completed" if ok
                            else "Reset finished but integrity checks failed; inspect results")}

    def product(self, data):
        result = self.configured().query(
            "SELECT product_id, product_name, price, description FROM cmpe138_project.products "
            "WHERE product_id = @product_id", data, label="load_product")
        if len(result["rows"]) != 1:
            raise ValueError("Expected one product; this ID is missing or duplicated")
        return result

    def update_product(self, data):
        if "product_id" not in data:
            raise ValueError("Load the product before editing it")
        if not isinstance(data.get("new_name"), str) or not data["new_name"].strip():
            raise ValueError("Product name is required")
        for key in ("new_price", "new_description", "expected_price", "expected_name", "expected_description"):
            if key not in data:
                raise ValueError("Load the product before editing it")
        if data["new_price"] is None:
            raise ValueError("New price is required")
        return self.configured().query((SQL / "update-product.sql").read_text(), data, label="update_product")

    def delete_order(self, data):
        client = self.configured()
        if "order_id" not in data:
            raise ValueError("An explicit order ID is required")
        order_id = str(data.get("order_id", ""))
        if data.get("confirmation") != "DELETE " + order_id:
            raise ValueError("Confirm the order ID before deleting")
        return client.query((SQL / "delete-order.sql").read_text(), data, label="delete_order")
