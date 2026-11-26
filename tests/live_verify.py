"""Opt-in live seed verification. Replaces the six copied tables when requested.

Run from the repo root: python3 -m tests.live_verify --project PROJECT --seed-twice
Use a dedicated cmpe138_project dataset; never point this at unrelated data.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from app.bigquery import Client
from app.queries import SQL


def verify(project, output, seed_twice=False):
    client = Client(project)
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=True)
    filename = directory / "seed-verification.json"
    if filename.exists():
        raise ValueError("Choose a new output directory to preserve previous verification")
    evidence = {"project": project, "started_utc": datetime.now(timezone.utc).isoformat(),
                "seed_runs": [], "complete": False}
    try:
        for run in range(1, 3 if seed_twice else 2):
            record = {"run": run}
            if seed_twice:
                print(f"Running repository seed, pass {run}/2...", flush=True)
                record["seed"] = client.query((SQL / "seed.sql").read_text(), label=f"seed_verify_{run}")
            print("Checking source counts, unique keys and orphan references...", flush=True)
            record["counts"] = client.query((SQL / "check-seed.sql").read_text(), label="seed_counts")
            record["orphans"] = client.query((SQL / "check-orphans.sql").read_text(), label="seed_orphans")
            evidence["seed_runs"].append(record)
            counts = record["counts"]["rows"]
            orphans = record["orphans"]["rows"]
            if len(counts) != 6 or any(r["counts_match"] != "OK" or r["key_check"] != "unique" for r in counts):
                raise RuntimeError("Source counts or key uniqueness failed")
            if len(orphans) != 3 or any(r["orphan_rows"] != 0 and r["declared"] for r in orphans):
                raise RuntimeError("A declared foreign key has orphan references")
            required = {"orders.customer_id -> customers", "order_items.order_id -> orders"}
            if not required <= {r["foreign_key"] for r in orphans if r["declared"]}:
                raise RuntimeError("An expected valid foreign key is missing")
            record["integrity_warnings"] = [r for r in orphans if r["orphan_rows"] > 0]
            print(json.dumps({"counts": counts, "orphans": orphans}), flush=True)
        evidence["table_details"] = client.table_details()
        base = [t for t in evidence["table_details"] if not t["table"].startswith("pc_")]
        if len(base) != 6 or not all(t.get("constraints", {}).get("primaryKey") for t in base):
            raise RuntimeError("An expected base-table primary key declaration is missing")
        evidence["complete"] = True
    except Exception as exc:
        evidence["error"] = str(exc)
        raise
    finally:
        evidence["finished_utc"] = datetime.now(timezone.utc).isoformat()
        filename.write_text(json.dumps(evidence, indent=2))
        print("Evidence:", filename, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed-twice", action="store_true")
    args = parser.parse_args()
    verify(args.project, args.output, args.seed_twice)
