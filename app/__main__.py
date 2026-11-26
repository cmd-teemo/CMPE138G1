import argparse
from datetime import datetime, timezone
import json
import os
import sys

from .bigquery import Client, BigQueryError
from .queries import DEFAULTS, SQL, blocks, workload


def main():
    parser = argparse.ArgumentParser(description="Cymbal Pets laptop app and reproducible BigQuery measurements")
    parser.add_argument("command", nargs="?", default="serve",
                        choices=("serve", "workload", "benchmark", "refresh", "check"))
    parser.add_argument("--project", default=os.environ.get("CMPE138_PROJECT"))
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--id", default="Q05")
    parser.add_argument("--design", choices=("before", "after"), default="before")
    parser.add_argument("--estimate", action="store_true", help="Dry-run only (also supports writes)")
    parser.add_argument("--output", default="evidence/" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    for key, (kind, default) in DEFAULTS.items():
        parser.add_argument("--" + key.replace("_", "-"), default=default,
                            type=int if kind == "INT64" else float if kind == "FLOAT64" else str)
    args = parser.parse_args()
    values = {k: getattr(args, k) for k in DEFAULTS}
    try:
        if args.command == "serve":
            from .server import serve
            serve(args.project, args.port)
            return
        client = Client(args.project)
        if args.command == "benchmark":
            from .measure import collect
            print("Benchmarks execute billed reads, replace the two summary tables, and roll back all write samples.")
            print(collect(client, args.output, values))
        elif args.command == "workload":
            from .queries import READS
            if args.id not in workload():
                raise ValueError("Unknown workload ID")
            if args.id not in READS and not args.estimate:
                raise ValueError("Use --estimate for writes, or benchmark for rollback measurements; make actual changes in the app")
            sql = workload(args.design)[args.id]["sql"]
            estimate = client.query(sql, values, dry_run=True)
            result = estimate if args.estimate else {**client.query(sql, values, label=args.id.lower()), **estimate}
            print(json.dumps(result, indent=2))
        elif args.command == "refresh":
            for query in blocks("tuning.sql").values():
                print(json.dumps(client.query(query["sql"], label="refresh"), indent=2))
        elif args.command == "check":
            for filename in ("check-seed.sql", "check-orphans.sql"):
                print(json.dumps(client.query((SQL / filename).read_text(), label="check"), indent=2))
            print(json.dumps(client.table_details(), indent=2))
    except (ValueError, BigQueryError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
