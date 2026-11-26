"""Collect real report evidence; writes run inside rolled-back transactions."""
from collections import Counter
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import median
from urllib.parse import urlencode

from .queries import SQL, FREQUENCIES, READS, blocks, workload


def normalized(sql):
    import re
    return " ".join(re.sub(r"--[^\n]*", "", sql).split()).rstrip(";")


def write_measurement(client, key, sql, values, design):
    baseline = workload()
    fixture = baseline["Q12"]["sql"]
    guard = """ASSERT (SELECT COUNT(*) FROM cmpe138_project.products
      WHERE product_id = @new_product_id) = 0 AS 'Fixture product ID is already in use';
      ASSERT (SELECT COUNT(*) FROM cmpe138_project.order_items
      WHERE product_id = @new_product_id) = 0 AS 'Fixture product ID is referenced';"""
    if key in ("Q10A", "Q10B"):
        body = ("ASSERT (SELECT COUNT(*) FROM cmpe138_project.orders WHERE order_id = @order_id) = 1 "
                "AS 'Benchmark order must exist';\n" + baseline["Q10A"]["sql"] + "\n" + baseline["Q10B"]["sql"])
    elif key == "Q10C":
        body = guard + "\n" + fixture + "\n" + sql
    elif key == "Q12":
        body = guard + "\n" + sql
    else:
        body = ("ASSERT (SELECT COUNT(*) FROM cmpe138_project.products WHERE product_id = @product_id) = 1 "
                "AS 'Benchmark product must exist';\n" + sql)
    script = "BEGIN TRANSACTION;\n" + body + "\nROLLBACK TRANSACTION;"
    parent = client.query(script, values, label=f"{key.lower()}_{design}", max_rows=0)
    # Script parents aggregate child costs. Select exactly the measured child.
    children = []
    token = None
    while True:
        args = {"parentJobId": parent["job_id"], "projection": "full", "maxResults": 1000}
        if token:
            args["pageToken"] = token
        page = client.request("/jobs?" + urlencode(args))
        children.extend(page.get("jobs", []))
        token = page.get("nextPageToken")
        if not token:
            break
    candidates = []
    for child in children:
        ref = child["jobReference"]
        job = client.request("/jobs/" + ref["jobId"] + "?location=US")
        if normalized(job.get("configuration", {}).get("query", {}).get("query", "")) == normalized(sql):
            candidates.append(job)
    if len(candidates) != 1:
        raise RuntimeError(f"Could not identify exactly one {key} child in {parent['job_id']}; inspect its Jobs history")
    job = candidates[0]
    stats = job["statistics"]
    qs = stats["query"]
    return {"job_id": job["jobReference"]["jobId"], "parent_job_id": parent["job_id"],
            "bytes_processed": int(qs["totalBytesProcessed"]),
            "bytes_billed": int(qs.get("totalBytesBilled", 0)),
            "elapsed_ms": int(stats["endTime"]) - int(stats["startTime"]),
            "cache_hit": qs.get("cacheHit", False), "affected_rows": qs.get("numDmlAffectedRows"),
            "query_plan": qs.get("queryPlan", []), "job": job, "sql": sql,
            "rolled_back": True}


def collect(client, output, values=None):
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=True)
    if any(directory.iterdir()):
        raise ValueError("Evidence directory must be empty; use a new directory to preserve previous runs")
    records = []
    manifest = {"started_utc": datetime.now(timezone.utc).isoformat(), "project": client.project,
                "dataset": "cmpe138_project", "location": "US", "parameters": values or {},
                "maximum_bytes_billed_per_job": client.maximum_bytes,
                "cache_enabled": False, "records": records}

    def save(record):
        if record.get("cache_hit"):
            raise RuntimeError("Cache hit reported; refusing to treat it as an uncached measurement")
        records.append(record)
        (directory / "measurements.json").write_text(json.dumps(manifest, indent=2))
        print(record["design"], record["id"], "run", record["run"],
              record.get("bytes_processed"), "bytes", record.get("elapsed_ms"), "ms", flush=True)

    try:
        manifest["initial_table_details"] = client.table_details()
        # Initial build, then a separately measured repeatable refresh.
        for kind in ("build", "refresh"):
            for key, query in blocks("tuning.sql").items():
                save({**client.query(query["sql"], label=kind + "_" + key.lower()),
                      "id": key, "design": kind, "run": 1})
        manifest["table_details"] = client.table_details()
        first_results = {}
        for design in ("before", "after"):
            for key, query in workload(design).items():
                sql = query["sql"]
                estimate = client.query(sql, values, dry_run=True)
                for run in range(1, 4 if key in ("Q03", "Q05") else 2):
                    if key in READS:
                        result = client.query(sql, values, label=f"{key.lower()}_{design}_r{run}", max_rows=None)
                        if run == 1 and key in ("Q03", "Q05"):
                            first_results[design, key] = Counter(json.dumps(r, sort_keys=True) for r in result["rows"])
                    else:
                        result = write_measurement(client, key, sql, values, design)
                    save({**result, **estimate, "id": key, "design": design, "run": run})
        equivalence = {k: first_results["before", k] == first_results["after", k] for k in ("Q03", "Q05")}
        manifest["equivalence"] = equivalence
        if not all(equivalence.values()):
            raise RuntimeError("Before/after result multisets differ. Do not claim equivalent rewrites")
        manifest["complete"] = True
        summarize(records, directory)
    except Exception as exc:
        manifest["complete"] = False
        manifest["error"] = str(exc)
        raise
    finally:
        manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
        (directory / "measurements.json").write_text(json.dumps(manifest, indent=2))
    return directory


def summarize(records, directory):
    columns = ("id", "design", "run", "estimate_bytes", "bytes_processed", "bytes_billed", "elapsed_ms", "cache_hit", "job_id")
    with (directory / "measurements.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    lines = ["# Measured workload", "", "Cache disabled. All write samples rolled back; COMMIT overhead excluded.", "",
             "| ID | Calls/day | Before bytes | After bytes | Before median ms | After median ms |",
             "|---|---:|---:|---:|---:|---:|"]
    totals = {"before": 0, "after": 0}
    for key, freq in FREQUENCIES.items():
        samples = {d: [r for r in records if r["id"] == key and r["design"] == d] for d in totals}
        costs = {d: median(r["bytes_processed"] for r in rs) for d, rs in samples.items()}
        times = {d: median(r["elapsed_ms"] for r in rs) for d, rs in samples.items()}
        for d in totals:
            totals[d] += costs[d] * freq
        lines.append(f"| {key} | {freq} | {costs['before']:,} | {costs['after']:,} | {times['before']} | {times['after']} |")
    refresh = sum(r["bytes_processed"] for r in records if r["design"] == "refresh")
    build = sum(r["bytes_processed"] for r in records if r["design"] == "build")
    lines.extend(["", f"Before: {totals['before']:,.1f} processed bytes/day.",
                  f"After application calls: {totals['after']:,.1f} processed bytes/day.",
                  f"Two full refreshes once daily: {refresh:,} processed bytes/day.",
                  f"After total: {totals['after'] + refresh:,.1f} processed bytes/day.",
                  f"Initial construction: {build:,} processed bytes (one-time).", "",
                  "Q03 and Q05 have three samples per design; other medians are single observations.",
                  "Do not count an initial build and a refresh that did not both happen on day one.",
                  "Processed-byte totals are not dollar spending. Read project spend in Cloud Billing.", "",
                  "## Q05 execution evidence", ""])
    for design in ("before", "after"):
        r = next(r for r in records if r["id"] == "Q05" and r["design"] == design)
        lines.append(f"- {design}: [Open job]({r['console_url']}); save its Execution graph screenshot for the report.")
        (directory / f"q05-{design}-plan.json").write_text(json.dumps(r["query_plan"], indent=2))
    (directory / "summary.md").write_text("\n".join(lines) + "\n")
