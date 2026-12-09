"""Isolated design studies; all predictions are saved before their execution."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import threading
import time

from agent.auth import ADCClient
from app.queries import ROOT, workload
from .retrospective import compact, now


def sql(name):
    return (ROOT / "sql/phase3" / name).read_text().strip().rstrip(";")


def split(r):
    prediction = {
        "recorded_utc": now(), "target": "product_images",
        "meaning": "ObjectRef.version is the string form of the Cloud Storage generation; uri is the current-object key, not generation alone.",
        "precondition": "No NULL generation or ref; matching URI/version aliases, confirmed by object-audit.",
        "steps": ["Extract metadata(uri,pos,name,value) to scalar rows.",
                  "Flatten the single-valued ref STRUCT.",
                  "X={generation}; X+={generation,ref_version}; split version from the core."],
        "expected_original_rows": 205, "expected_difference_groups": 0,
        "phase2_logical_bytes": 74391,
        "phase2_affected_queries": [],
        "predicted_incremental_historical_workload_bytes_per_day": 0,
        "new_probe": "Q13 full image metadata reconstruction, zero assumed application calls/day.",
        "predicted_probe": "More key bytes and at least one join; no guaranteed latency benefit.",
        "caveat": "The snapshot has unique generations. This is not a domain guarantee of global uniqueness. Future GCS generations may coincide across objects."
    }
    (r.directory / "prediction.json").write_text(json.dumps(prediction, indent=2) + "\n")
    r.run("image_precondition", """SELECT COUNTIF(generation IS NULL OR ref IS NULL
      OR ref.version IS DISTINCT FROM CAST(generation AS STRING)
      OR ref.uri IS DISTINCT FROM uri) AS invalid_rows FROM cmpe138_project.product_images""")
    if r.records[-1]["rows"][0]["invalid_rows"]:
        raise RuntimeError("Object-reference assumptions failed; no split built")
    r.run("build_image_split", sql("split-images.sql"))
    reconstructed = sql("reconstruct-images.sql")
    proof = f"""WITH reconstructed AS ({reconstructed}),
      a AS (SELECT TO_JSON_STRING(t) AS row_json, COUNT(*) AS n FROM cmpe138_project.product_images t GROUP BY row_json),
      b AS (SELECT TO_JSON_STRING(t) AS row_json, COUNT(*) AS n FROM reconstructed t GROUP BY row_json)
      SELECT (SELECT SUM(n) FROM a) AS original_rows, (SELECT SUM(n) FROM b) AS reconstructed_rows,
      COUNTIF(IFNULL(a.n,0) != IFNULL(b.n,0)) AS differing_row_groups
      FROM a FULL OUTER JOIN b USING (row_json)"""
    proof_result = r.run("image_multiset_proof", proof)
    assert proof_result["rows"] == [{"original_rows": 205, "reconstructed_rows": 205, "differing_row_groups": 0}]
    for iteration in range(1, 4):
        for design, query in [("before", "SELECT * FROM cmpe138_project.product_images"), ("after", reconstructed)]:
            # Record hashes and complete byte/time metadata without persisting access-reference payloads.
            result = r.run(f"q13_{design}_{iteration}", f"SELECT COUNT(*), SUM(BYTE_LENGTH(TO_JSON_STRING(t))) AS serialized_bytes FROM ({query}) t")
    image_sizes(r)


def image_sizes(r):
    sizes = []
    for name in ("product_images", "p3_image_core", "p3_image_versions", "p3_image_metadata"):
        metadata = r.client.request("/datasets/cmpe138_project/tables/" + name)
        sizes.append({"table": name, "rows": int(metadata["numRows"]),
                      "logical_bytes": int(metadata["numBytes"])})
    (r.directory / "table-sizes.json").write_text(json.dumps(sizes, indent=2) + "\n")
    print(json.dumps(sizes))


def checks_sql():
    pieces = []
    keys = {"customers": ["customer_id"], "orders": ["order_id"],
            "order_items": ["order_item_id"], "products": ["product_id"],
            "product_images": ["uri"], "product_manuals": ["uri"],
            "pc_product_pairs": ["product_id", "related_product_id"],
            "pc_customer_profiles": ["customer_id"]}
    for table, key in keys.items():
        names = ", ".join(key)
        pieces.append(f"SELECT 'key:{table}' AS check_name, 'duplicate_groups' AS kind, COUNT(*) AS violations FROM (SELECT {names} FROM cmpe138_project.{table} GROUP BY {names} HAVING COUNT(*) > 1)")
        pieces.append(f"SELECT 'key:{table}', 'null_rows', COUNTIF({' OR '.join(k+' IS NULL' for k in key)}) FROM cmpe138_project.{table}")
    for table in ("product_images", "product_manuals"):
        pieces.append(f"SELECT 'alternate_key:{table}.ref.uri', 'duplicate_groups', COUNT(*) FROM (SELECT ref.uri FROM cmpe138_project.{table} GROUP BY ref.uri HAVING COUNT(*) > 1)")
        pieces.append(f"SELECT 'alternate_key:{table}.ref.uri', 'null_rows', COUNTIF(ref.uri IS NULL) FROM cmpe138_project.{table}")
    fks = [("orders", "customer_id", "customers", "customer_id"),
           ("order_items", "order_id", "orders", "order_id"),
           ("order_items", "product_id", "products", "product_id"),
           ("pc_product_pairs", "product_id", "products", "product_id"),
           ("pc_product_pairs", "related_product_id", "products", "product_id"),
           ("pc_customer_profiles", "customer_id", "customers", "customer_id"),
           ("products", "uri", "product_images", "uri")]
    for child, column, parent, pk in fks:
        pieces.append(f"SELECT 'fk:{child}.{column}->{parent}', 'orphan_rows', COUNT(*) FROM cmpe138_project.{child} c WHERE c.{column} IS NOT NULL AND NOT EXISTS (SELECT 1 FROM cmpe138_project.{parent} p WHERE p.{pk}=c.{column})")
    pieces.append("SELECT 'fk:profiles.purchased_product_ids->products', 'orphan_elements', COUNT(*) FROM cmpe138_project.pc_customer_profiles c, UNNEST(c.purchased_product_ids) AS purchased_id WHERE NOT EXISTS (SELECT 1 FROM cmpe138_project.products p WHERE p.product_id=purchased_id)")
    for table in ("product_images", "product_manuals"):
        pieces.append(f"SELECT 'fd:{table}.generation->ref.version', 'violating_groups', COUNT(*) FROM (SELECT generation, COUNT(DISTINCT TO_JSON_STRING(STRUCT(ref.version AS y))) AS ys FROM cmpe138_project.{table} GROUP BY generation HAVING ys > 1)")
        pieces.append(f"SELECT 'fd:{table}.ref.version->generation', 'violating_groups', COUNT(*) FROM (SELECT ref.version, COUNT(DISTINCT TO_JSON_STRING(STRUCT(generation AS y))) AS ys FROM cmpe138_project.{table} GROUP BY ref.version HAVING ys > 1)")
        pieces.append(f"SELECT 'alias_rule:{table}', 'inconsistent_rows', COUNTIF(ref IS NULL OR generation IS NULL OR ref.uri IS DISTINCT FROM uri OR ref.version IS DISTINCT FROM CAST(generation AS STRING)) FROM cmpe138_project.{table}")
    pieces.append("SELECT 'fd:products.uri->image_ref.uri', 'violating_groups', COUNT(*) FROM (SELECT uri, COUNT(DISTINCT TO_JSON_STRING(STRUCT(image_ref.uri AS y))) AS ys FROM cmpe138_project.products GROUP BY uri HAVING ys > 1)")
    pieces.append("SELECT 'fd:products.image_ref.uri->uri', 'violating_groups', COUNT(*) FROM (SELECT image_ref.uri, COUNT(DISTINCT TO_JSON_STRING(STRUCT(uri AS y))) AS ys FROM cmpe138_project.products GROUP BY image_ref.uri HAVING ys > 1)")
    return "-- AI disclosure: OpenAI Codex drafted these checks. Keys remain unenforced.\n" + "\nUNION ALL\n".join(pieces) + "\nORDER BY check_name, kind;\n"


def constraints(r):
    all_checks = checks_sql()
    path = ROOT / "sql/phase3/check-design.sql"
    if path.read_text() != all_checks:
        raise RuntimeError("Committed check script differs from generator; regenerate before running")
    r.run("checks_application", all_checks)
    create = "CREATE OR REPLACE TABLE cmpe138_project.p3_check_products AS SELECT * FROM cmpe138_project.products"
    isolated_checks = all_checks.replace("cmpe138_project.products", "cmpe138_project.p3_check_products")
    r.run("check_fixture_clean", create)
    try:
        r.run("inject_duplicate_product", "INSERT INTO cmpe138_project.p3_check_products SELECT * FROM cmpe138_project.products WHERE product_id=102")
        caught = r.run("checks_bad_fixture", isolated_checks)
        assert any(x["check_name"] == "key:products" and x["kind"] == "duplicate_groups" and x["violations"] == 1 for x in caught["rows"])
    finally:
        r.run("reset_check_fixture", create)
        r.run("checks_reset_fixture", isolated_checks)


def revenue(r):
    for key in ("Q08", "Q09A", "Q09B"):
        for iteration in range(1, 4):
            r.run(f"unit_price_{key.lower()}_{iteration}", workload()[key]["sql"])


def concurrency(r):
    # Exercise the application's exact transaction against its real product table.
    original = r.run("load_original_product", "SELECT product_id, product_name, price, description FROM cmpe138_project.products WHERE product_id=@product_id", {"product_id": 102})["rows"]
    if len(original) != 1:
        raise RuntimeError("Test product missing/duplicated")
    o = original[0]
    values = {"product_id": o["product_id"], "expected_name": o["product_name"],
              "expected_price": o["price"], "expected_description": o["description"],
              "new_name": o["product_name"] + " [G3]", "new_price": o["price"],
              "new_description": o["description"]}
    edit = (ROOT / "sql/update-product.sql").read_text()
    barrier = threading.Barrier(2)
    outcomes = []
    def worker(number):
        client = ADCClient(r.client.project)
        client._token, client._expires = r.client.token(), time.monotonic() + 300
        submitted = []
        request = client.request
        def traced(path, body=None, method=None):
            if path == "/jobs" and body:
                submitted.append(body["jobReference"]["jobId"])
            return request(path, body, method)
        client.request = traced
        barrier.wait(timeout=15)
        begin = now()
        try:
            result = client.query(edit, values, label="p3_concurrency_" + str(number))
            return {"session": number, "submitted_utc": begin, "finished_utc": now(),
                    "job_id": result["job_id"], "status": "committed", "result": compact(result)}
        except Exception as exc:
            return {"session": number, "submitted_utc": begin, "finished_utc": now(),
                    "job_id": submitted[-1] if submitted else None, "status": "error", "error": str(exc)}
    record = {"expected": "Exactly one guarded edit commits; the other aborts or fails the stale-value assertion. Both serial orders with the same stale inputs also commit only once.",
              "original": o, "sql_sha256": hashlib.sha256(edit.encode()).hexdigest(), "inputs": values}
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(worker, [1, 2]))
        record["sessions"] = outcomes
        record["after"] = r.run("concurrent_after", "SELECT product_id,product_name,price,description FROM cmpe138_project.products WHERE product_id=@product_id", values)["rows"]
        # Run the serial comparison on the same loaded tokens before resetting.
        try:
            r.run("serial_stale_followup", edit, values)
            record["serial_stale_followup"] = "UNEXPECTED COMMIT"
        except Exception as exc:
            record["serial_stale_followup"] = str(exc)
    finally:
        if outcomes:
            restore = {"product_id": o["product_id"], "expected_name": values["new_name"],
                       "expected_price": o["price"], "expected_description": o["description"],
                       "new_name": o["product_name"], "new_price": o["price"], "new_description": o["description"]}
            try:
                r.run("restore_original_product", edit, restore)
            finally:
                record["reset_rows"] = r.run("check_product_reset", "SELECT product_id,product_name,price,description FROM cmpe138_project.products WHERE product_id=@product_id", values)["rows"]
                record["reset_matches_original"] = record["reset_rows"] == original
                (r.directory / "concurrency.json").write_text(json.dumps(record, indent=2) + "\n")
    assert sum(x["status"] == "committed" for x in outcomes) == 1
    assert record["reset_matches_original"]


def mapping(r):
    from .mapping import generate
    result = generate()
    (r.directory / "mapping.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"input_entities": result["input_entities"], "output_relations": result["output_relations"], "relations": [x["name"] for x in result["relations"]]}))


def audit(r):
    from .retrospective import Recorder
    for folder, files in [("fd", ["fd-checks.sql"]), ("nonkey-fds", ["nonkey-fds.sql"]),
                          ("object-audit", ["object-aliases.sql", "catalog-nulls.sql"]),
                          ("participation", ["participation.sql"])]:
        child = Recorder(r.client.project, r.directory / folder)
        for filename in files:
            child.run(filename[:-4].replace("-", "_"), sql(filename))


STUDIES = {"audit": audit, "split": split, "constraints": constraints, "revenue": revenue,
           "concurrency": concurrency, "mapping": mapping}
