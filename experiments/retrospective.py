"""Run the retrospective evidence. Tokens and customer records are never saved."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from agent.auth import ADCClient
from app.queries import ROOT


def now():
    return datetime.now(timezone.utc).isoformat()


def compact(result):
    return {k: v for k, v in result.items() if k not in ("job", "query_plan", "fields", "console_url")}


class Recorder:
    def __init__(self, project, directory):
        self.client = ADCClient(project)
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.records = []

    def run(self, name, sql, values=None, *, max_rows=1000):
        estimate = self.client.query(sql, values, dry_run=True)
        result = self.client.query(sql, values, label="p3_" + name, max_rows=max_rows)
        record = {"name": name, "recorded_utc": now(), **compact(result), **estimate,
                  "parameters": values or {}, "sha256": hashlib.sha256(sql.encode()).hexdigest()}
        self.records.append(record)
        (self.directory / "results.json").write_text(json.dumps(self.records, indent=2) + "\n")
        print(json.dumps({**{k: record[k] for k in ("name", "job_id", "estimate_bytes", "bytes_processed", "elapsed_ms")},
                          "rows_preview": record["rows"][:5], "total_rows": record["total_rows"]}))
        return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["audit", "fd", "split", "constraints", "revenue", "concurrency", "mapping"])
    parser.add_argument("--project", required=True)
    parser.add_argument("--output", help="Defaults to evidence/phase3-retrospective/MODE")
    args = parser.parse_args()
    default = ROOT / "evidence/phase3-retrospective"
    r = Recorder(args.project, args.output or (default if args.mode == "audit" else default / args.mode))
    if args.mode == "fd":
        r.run("fd_checks", (ROOT / "sql/phase3/fd-checks.sql").read_text())
    else:
        from .studies import STUDIES
        STUDIES[args.mode](r)


if __name__ == "__main__":
    main()
