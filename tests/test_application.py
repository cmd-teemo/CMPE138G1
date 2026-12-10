import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from app.bigquery import Client, BigQueryError, decode_row, tls_context
from app.measure import summarize, write_measurement
from app.queries import FREQUENCIES, SQL, parameters, workload
from app.service import Service


class WorkloadTests(unittest.TestCase):
    def test_one_canonical_workload_and_two_overrides(self):
        before, after = workload(), workload("after")
        self.assertEqual(set(before), set(FREQUENCIES))
        self.assertEqual({k for k in before if before[k] != after[k]}, {"Q03", "Q05"})
        for design in (before, after):
            for query in design.values():
                self.assertNotIn("bigquery-public-data", query["sql"])
                self.assertNotIn("elated-lotus", query["sql"])
                parameters(query["sql"])

    def test_parameters_reject_sql_injection_and_nonfinite_numbers(self):
        for value in ("1; DELETE FROM x", "-1", True, 2**63):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parameters("SELECT @product_id", {"product_id": value})
        for value in ("nan", "inf", -1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parameters("SELECT @new_price", {"new_price": value})
        supplied = parameters("SELECT @category", {"category": "Toys'; DELETE FROM x;--"})
        self.assertEqual(supplied[0]["parameterValue"]["value"], "Toys'; DELETE FROM x;--")

    def test_system_variables_are_not_query_parameters(self):
        self.assertEqual(parameters("ASSERT @@row_count = 1;"), [])

    def test_product_fk_is_conditional_on_valid_source_references(self):
        sql = (SQL / "seed.sql").read_text()
        self.assertLess(sql.index("IF (SELECT COUNT(*)"), sql.index("ADD CONSTRAINT fk_items_product"))
        self.assertIn("WHERE i.product_id IS NOT NULL AND p.product_id IS NULL", sql)
        self.assertIn("END IF;", sql)

    def test_delete_is_atomic_and_update_checks_all_loaded_values(self):
        sql = (SQL / "delete-order.sql").read_text()
        self.assertLess(sql.index("BEGIN TRANSACTION"), sql.index("DELETE FROM cmpe138_project.order_items"))
        self.assertLess(sql.index("DELETE FROM cmpe138_project.order_items"), sql.index("DELETE FROM cmpe138_project.orders"))
        self.assertGreater(sql.index("COMMIT TRANSACTION"), sql.index("DELETE FROM cmpe138_project.orders"))
        sql = (SQL / "update-product.sql").read_text()
        for column in ("price", "name", "description"):
            self.assertIn("@expected_" + column, sql)
        self.assertIn("ASSERT @@row_count = 1", sql)


class RestTests(unittest.TestCase):
    def setUp(self):
        self.client = Client("test-project")

    def test_mac_python_without_roots_loads_os_bundle_and_preserves_verification(self):
        import os
        context = Mock()
        context.get_ca_certs.return_value = []
        with patch("app.bigquery.ssl.create_default_context", return_value=context), \
             patch("app.bigquery.sys.platform", "darwin"), \
             patch("app.bigquery.Path.is_file", return_value=True), patch.dict(os.environ, {}, clear=True):
            self.assertIs(tls_context(), context)
        context.load_verify_locations.assert_called_once_with(cafile="/etc/ssl/cert.pem")
        self.assertNotIn("check_hostname", context.__dict__)
        self.assertNotIn("verify_mode", context.__dict__)

    def test_configured_certificate_bundle_is_respected(self):
        import os
        context = Mock()
        context.get_ca_certs.return_value = []
        with patch("app.bigquery.ssl.create_default_context", return_value=context), \
             patch("app.bigquery.sys.platform", "darwin"), \
             patch.dict(os.environ, {"SSL_CERT_FILE": "/chosen/roots.pem"}, clear=True):
            tls_context()
        context.load_verify_locations.assert_not_called()

    def test_dry_run_no_execution_and_missing_stats_are_not_zero(self):
        self.client.request = Mock(return_value={"statistics": {"totalBytesProcessed": "42"}})
        self.assertEqual(self.client.query("SELECT 1", dry_run=True)["estimate_bytes"], 42)
        config = self.client.request.call_args.args[1]["configuration"]
        self.assertTrue(config["dryRun"])
        self.assertFalse(config["query"]["useQueryCache"])
        self.assertEqual(config["query"]["maximumBytesBilled"], "500000000")
        self.assertNotIn("defaultDataset", config["query"])  # Seed works before dataset exists.
        self.client.request.return_value = {}
        with self.assertRaises(BigQueryError):
            self.client.query("SELECT 1", dry_run=True)

    def test_job_completion_pagination_and_exact_result_path(self):
        job = {"status": {"state": "DONE"}, "statistics": {
            "startTime": "100", "endTime": "130", "query": {
                "totalBytesProcessed": "42", "totalBytesBilled": "100", "cacheHit": False}}}
        fields = [{"name": "id", "type": "INTEGER"}]
        self.client.request = Mock(side_effect=[job,
            {"schema": {"fields": fields}, "rows": [{"f": [{"v": "1"}]}], "totalRows": "2", "pageToken": "next"},
            {"schema": {"fields": fields}, "rows": [{"f": [{"v": "2"}]}], "totalRows": "2"}])
        result = self.client.query("SELECT 1", max_rows=None)
        self.assertEqual(result["rows"], [{"id": 1}, {"id": 2}])
        self.assertEqual(result["elapsed_ms"], 30)
        self.assertFalse(result["truncated"])
        self.assertTrue(self.client.request.call_args_list[1].args[0].startswith("/queries/cmpe138_"))
        self.assertIn("pageToken=next", self.client.request.call_args_list[2].args[0])

    def test_preview_truncation_is_explicit(self):
        self.client.request = Mock(side_effect=[{"status": {"state": "DONE"}},
            {"rows": [{"f": [{"v": "7"}]}], "schema": {"fields": [{"name": "id", "type": "INTEGER"}]},
             "totalRows": "99", "pageToken": "more"}])
        result = self.client.query("SELECT 1", max_rows=1)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["total_rows"], 99)

    def test_failed_job_surfaces_error(self):
        self.client.request = Mock(return_value={"status": {"state": "DONE",
            "errorResult": {"message": "Transaction aborted due to concurrent update"}}})
        with self.assertRaisesRegex(BigQueryError, "concurrent update"):
            self.client.query("UPDATE x")
        self.assertEqual(self.client.request.call_count, 1)

    def test_nested_null_and_repeated_results(self):
        fields = [{"name": "ids", "type": "INTEGER", "mode": "REPEATED"},
                  {"name": "optional", "type": "STRING"}, {"name": "cost", "type": "NUMERIC"}]
        self.assertEqual(decode_row({"f": [{"v": [{"v": "4"}]}, {"v": None}, {"v": "0.123456789"}]}, fields),
                         {"ids": [4], "optional": None, "cost": "0.123456789"})


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = Service("test-project")
        self.service.client = Mock()

    def test_no_project_or_browser_supplied_mutation(self):
        with self.assertRaisesRegex(ValueError, "--project"):
            Service().configured()
        for key in ("Q10A", "Q11", "Q12", "SELECT 1"):
            with self.assertRaises(ValueError):
                self.service.query({"id": key}, execute=True)
        self.service.client.query.assert_not_called()

    def test_reset_requires_exact_project_confirmation(self):
        for confirmation in (None, "RESET", "RESET another-project"):
            with self.assertRaises(ValueError):
                self.service.reset(confirmation)
        self.service.client.query.assert_not_called()

    def test_reset_reports_source_orphans_without_trusting_an_invalid_fk(self):
        counts = {"rows": [{"counts_match": "OK", "key_check": "unique"}] * 6}
        orphans = {"rows": [
            {"foreign_key": "orders.customer_id -> customers", "orphan_rows": 0, "declared": True},
            {"foreign_key": "order_items.order_id -> orders", "orphan_rows": 0, "declared": True},
            {"foreign_key": "order_items.product_id -> products", "orphan_rows": 25535, "declared": False}]}
        self.service.client.query.side_effect = [{}, {}, {}, counts, orphans]
        result = self.service.reset("RESET test-project")
        self.assertTrue(result["checks_passed"])
        self.assertEqual(result["integrity_warnings"][0]["orphan_rows"], 25535)
        orphans["rows"][2]["declared"] = True
        self.service.client.query.side_effect = [{}, {}, {}, counts, orphans]
        self.assertFalse(self.service.reset("RESET test-project")["checks_passed"])

    def test_reset_rejects_missing_required_foreign_keys(self):
        counts = {"rows": [{"counts_match": "OK", "key_check": "unique"}] * 6}
        orphans = {"rows": [
            {"foreign_key": "orders.customer_id -> customers", "orphan_rows": 0, "declared": False},
            {"foreign_key": "order_items.order_id -> orders", "orphan_rows": 0, "declared": False},
            {"foreign_key": "order_items.product_id -> products", "orphan_rows": 25535, "declared": False}]}
        self.service.client.query.side_effect = [{}, {}, {}, counts, orphans]
        self.assertFalse(self.service.reset("RESET test-project")["checks_passed"])

    def test_load_rejects_duplicate_or_absent_product(self):
        for rows in ([], [{}, {}]):
            self.service.client.query.return_value = {"rows": rows}
            with self.assertRaises(ValueError):
                self.service.product({"product_id": 102})

    def test_changes_require_loaded_values_and_explicit_id(self):
        with self.assertRaises(ValueError):
            self.service.update_product({"product_id": 102, "new_name": "Bowl"})
        with self.assertRaises(ValueError):
            self.service.delete_order({"confirmation": "DELETE "})
        with self.assertRaises(ValueError):
            self.service.delete_order({"order_id": 1, "confirmation": "DELETE 2"})
        self.service.client.query.assert_not_called()


class MeasurementTests(unittest.TestCase):
    def test_child_cost_excludes_script_parent_and_fixture(self):
        client = Mock()
        client.query.return_value = {"job_id": "parent", "bytes_processed": 999999}
        sql = workload()["Q12"]["sql"]
        job = {"jobReference": {"jobId": "child"}, "configuration": {"query": {"query": sql}},
               "statistics": {"startTime": "100", "endTime": "120",
                              "query": {"totalBytesProcessed": "0", "numDmlAffectedRows": "1"}}}
        client.request.side_effect = [{"jobs": [{"jobReference": {"jobId": "child"}}]}, job]
        result = write_measurement(client, "Q12", sql, {}, "before")
        self.assertEqual(result["bytes_processed"], 0)
        self.assertEqual(result["elapsed_ms"], 20)
        self.assertTrue(result["rolled_back"])
        self.assertIn("ROLLBACK TRANSACTION", client.query.call_args.args[0])
        self.assertNotIn("COMMIT TRANSACTION", client.query.call_args.args[0])

    def test_daily_totals_include_measured_refresh_once(self):
        records = []
        for design in ("before", "after"):
            for key in FREQUENCIES:
                for run in range(1, 4 if key in ("Q03", "Q05") else 2):
                    records.append({"id": key, "design": design, "run": run,
                                    "bytes_processed": 10 if design == "before" else 5,
                                    "elapsed_ms": run * 10, "console_url": "https://example.invalid/job",
                                    "query_plan": []})
        records.extend([{"id": "PAIRS", "design": "build", "run": 1, "bytes_processed": 500},
                        {"id": "PROFILES", "design": "build", "run": 1, "bytes_processed": 500},
                        {"id": "PAIRS", "design": "refresh", "run": 1, "bytes_processed": 7},
                        {"id": "PROFILES", "design": "refresh", "run": 1, "bytes_processed": 8}])
        with tempfile.TemporaryDirectory() as directory:
            summarize(records, Path(directory))
            text = (Path(directory) / "summary.md").read_text()
            self.assertIn(f"After total: {sum(FREQUENCIES.values()) * 5 + 15:,.1f}", text)
            self.assertIn("Initial construction: 1,000", text)
            self.assertIn("| Q03 | 500 | 10 | 5 | 20 | 20 |", text)


if __name__ == "__main__":
    unittest.main()
