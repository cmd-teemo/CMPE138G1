"""Small BigQuery REST client. Tokens stay in memory and never enter evidence."""
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import threading
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

from .queries import parameters


class BigQueryError(RuntimeError):
    pass


def tls_context():
    """Use verified system roots when a macOS Python has no installed CA bundle."""
    context = ssl.create_default_context()
    if (sys.platform == "darwin" and not context.get_ca_certs()
            and not os.environ.get("SSL_CERT_FILE") and not os.environ.get("SSL_CERT_DIR")
            and Path("/etc/ssl/cert.pem").is_file()):
        context.load_verify_locations(cafile="/etc/ssl/cert.pem")
    return context


def decode_value(value, field):
    if value is None:
        return None
    if field.get("mode") == "REPEATED":
        return [decode_value(v["v"], {**field, "mode": "NULLABLE"}) for v in value]
    kind = field["type"]
    if kind in ("RECORD", "STRUCT"):
        return decode_row(value, field["fields"])
    if kind in ("INTEGER", "INT64"):
        return int(value)
    if kind in ("FLOAT", "FLOAT64"):
        return float(value)
    if kind in ("BOOLEAN", "BOOL"):
        return str(value).lower() == "true"
    return value  # Preserve NUMERIC/DECIMAL precision as strings.


def decode_row(row, fields):
    return {f["name"]: decode_value(v.get("v"), f) for f, v in zip(fields, row["f"])}


class Client:
    def __init__(self, project, maximum_bytes=500_000_000):
        if not re.fullmatch(r"[a-z][a-z0-9-]{4,61}[a-z0-9]", project or ""):
            raise ValueError("Set --project to your Google Cloud project ID (not its display name)")
        self.project = project
        self.maximum_bytes = maximum_bytes
        self._token = None
        self._expires = 0
        self._token_lock = threading.Lock()
        self._ssl_context = tls_context()

    def token(self):
        with self._token_lock:
            if self._token and time.monotonic() < self._expires:
                return self._token
            for command in (
                ["gcloud", "auth", "application-default", "print-access-token", "--quiet"],
                ["gcloud", "auth", "print-access-token", "--quiet"],
            ):
                try:
                    proc = subprocess.run(command, capture_output=True, text=True, timeout=30)
                except FileNotFoundError as exc:
                    raise BigQueryError("Install the Google Cloud CLI, then run gcloud auth login") from exc
                except subprocess.TimeoutExpired:
                    continue
                if proc.returncode == 0 and proc.stdout.strip():
                    self._token = proc.stdout.strip()
                    self._expires = time.monotonic() + 2400
                    return self._token
            raise BigQueryError("No usable Google Cloud login. Run gcloud auth application-default login in a terminal, then retry. The MCP agent requires ADC; gcloud auth login alone is not enough for it.")

    def request(self, path, body=None, method=None):
        url = "https://bigquery.googleapis.com/bigquery/v2/projects/" + quote(self.project, safe="") + path
        req = Request(url, data=None if body is None else json.dumps(body).encode(),
                      headers={"Authorization": "Bearer " + self.token(),
                               "Content-Type": "application/json"}, method=method)
        try:
            with urlopen(req, timeout=40, context=self._ssl_context) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code == 401:
                self._expires = 0
            try:
                message = json.loads(exc.read())["error"]["message"]
            except (ValueError, KeyError):
                message = f"BigQuery HTTP {exc.code}"
            raise BigQueryError(message) from exc
        except (URLError, TimeoutError) as exc:
            raise BigQueryError("BigQuery connection failed. Check your network; if a job was submitted, check Jobs history before repeating a change") from exc

    def query(self, sql, values=None, dry_run=False, label="application", max_rows=1000):
        query = {"query": sql, "useLegacySql": False, "useQueryCache": False,
                 "maximumBytesBilled": str(self.maximum_bytes), "parameterMode": "NAMED",
                 "queryParameters": parameters(sql, values)}
        job_id = "cmpe138_" + uuid.uuid4().hex
        config = {"query": query, "dryRun": dry_run,
                  "labels": {"application": "cmpe138_phase3", "operation": label.lower()[:63]}}
        job = self.request("/jobs", {"jobReference": {"projectId": self.project,
                           "jobId": job_id, "location": "US"}, "configuration": config})
        if dry_run:
            stats = job.get("statistics", {})
            count = stats.get("totalBytesProcessed", stats.get("query", {}).get("totalBytesProcessed"))
            if count is None:
                raise BigQueryError("BigQuery returned no dry-run estimate; no zero estimate is assumed")
            return {"estimate_bytes": int(count), "sql": sql}
        path = "/jobs/" + job_id
        deadline = time.monotonic() + 600
        while job.get("status", {}).get("state") != "DONE":
            if time.monotonic() > deadline:
                raise BigQueryError(f"Still running: {job_id}. Check Jobs history before repeating a change")
            time.sleep(0.4)
            job = self.request(path + "?location=US")
        if job["status"].get("errorResult"):
            raise BigQueryError(job["status"]["errorResult"]["message"] + f" (job {job_id})")
        page_token = None
        rows = []
        total = 0
        fields = []
        if max_rows != 0:
            while True:
                args = {"location": "US", "maxResults": 1000, "timeoutMs": 10000}
                if max_rows is not None:
                    args["maxResults"] = min(1000, max_rows - len(rows))
                if page_token:
                    args["pageToken"] = page_token
                page = self.request("/queries/" + job_id + "?" + urlencode(args))
                fields = page.get("schema", {}).get("fields", fields)
                rows.extend(decode_row(r, fields) for r in page.get("rows", []))
                total = int(page.get("totalRows", 0))
                page_token = page.get("pageToken")
                if not page_token or (max_rows is not None and len(rows) >= max_rows):
                    break
        stats = job.get("statistics", {})
        qs = stats.get("query", {})
        return {"job_id": job_id, "project": self.project, "location": "US",
                "console_url": f"https://console.cloud.google.com/bigquery?project={self.project}&j=bq:US:{job_id}&page=queryresults",
                "bytes_processed": int(qs.get("totalBytesProcessed", stats.get("totalBytesProcessed", 0))),
                "bytes_billed": int(qs.get("totalBytesBilled", 0)),
                "elapsed_ms": int(stats.get("endTime", 0)) - int(stats.get("startTime", 0)),
                "slot_ms": int(qs.get("totalSlotMs", 0)), "cache_hit": qs.get("cacheHit", False),
                "affected_rows": qs.get("numDmlAffectedRows"), "rows": rows, "total_rows": total,
                "truncated": bool(page_token), "fields": fields, "sql": sql,
                "query_plan": qs.get("queryPlan", []), "job": job}

    def table_details(self):
        names = ("customers", "orders", "order_items", "products", "product_images",
                 "product_manuals", "pc_product_pairs", "pc_customer_profiles")
        result = []
        for name in names:
            try:
                t = self.request("/datasets/cmpe138_project/tables/" + name)
                result.append({"table": name, "rows": t.get("numRows"),
                               "logical_bytes": t.get("numBytes"),
                               "modified_ms": t.get("lastModifiedTime"),
                               "fields": t.get("schema", {}).get("fields", []),
                               "constraints": t.get("tableConstraints", {})})
            except BigQueryError as exc:
                result.append({"table": name, "error": str(exc)})
        return result
