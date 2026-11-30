"""Build the integrated A-E revision from the verified repository evidence."""
import json
from decimal import Decimal
from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.platypus import Flowable, PageBreak, Preformatted, Spacer

from .part_c import (
    ROOT, TMP, OUTPUT, COMMIT, REPO, GREEN, LINE, MUTED, PALE, STYLES,
    Evidence, Screenshot, build_part_c, code_block, document, number, p,
    table, workload, FREQUENCIES, write_editable_section,
)

FINAL = OUTPUT / "CMPE138-Phase2-Revised.pdf"
PROJECT = "elated-lotus-508716-v7"
DATE = "November 25, 2026"
NAMES = ["Timothy Fan", "Leo Nguyen", "Jonathan Ogunfunmi", "Yashas Satheesh"]
SEED = json.loads((ROOT / "evidence/release-seed-verification.json").read_text())

GRAINS = {
    "customers": ("One customer", "customer_id", "Ambiguous customer records; multiplied histories."),
    "orders": ("One order", "order_id", "Items join to multiple parent orders and totals inflate."),
    "order_items": ("One order line", "order_item_id", "A line can be represented and counted more than once."),
    "products": ("One catalog product", "product_id", "Conflicting catalog values and multiplied joins."),
    "product_images": ("One image object metadata record", "uri", "Conflicting metadata for the same object URI."),
    "product_manuals": ("One manual object metadata record", "uri", "Conflicting metadata for the same document URI."),
    "pc_product_pairs": ("One directed product pair", "product_id + related_product_id (logical)",
                         "Duplicate recommendations or conflicting shared-order counts."),
    "pc_customer_profiles": ("One purchasing customer's profile", "customer_id (logical)",
                             "Competing arrays and duplicated recommendation results."),
}

REASONS = {
    "Q01": "One in five of 500 daily customers checks purchase history once.",
    "Q02": "Each daily customer performs three category/budget catalog searches.",
    "Q03": "Each daily customer requests purchase-history recommendations once.",
    "Q04": "One in five daily customers compares brands in a category.",
    "Q05": "Each daily customer views two product pages with co-purchase suggestions.",
    "Q06": "Half the daily customers request the category-cohort recommendation view.",
    "Q07": "The manager's popularity dashboard refreshes hourly for a 12-hour day.",
    "Q08": "Managers review category sales four times per day.",
    "Q09A": "Managers inspect daily category sales trends four times per day.",
    "Q09B": "Managers investigate ten individual products per day.",
    "Q10A": "Two order corrections per day each require removing the order's items.",
    "Q10B": "The same two corrections each require removing the parent order.",
    "Q10C": "One confirmed, unreferenced duplicate is removed every five days on average.",
    "Q11": "Staff make ten catalog price/name/description corrections per day.",
    "Q12": "Staff add one catalog product per day.",
}


def footer(canvas, doc):
    w, h = canvas._pagesize
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(44, h - 32, w - 44, h - 32)
    canvas.line(44, 32, w - 44, 32)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.2)
    canvas.drawString(44, h - 24, "CMPE 138 | Group 1 | Revised Phase 2 report")
    canvas.drawString(44, 21, "Verified SQL/evidence: phase-3 / 99d9c54 | November 25, 2026")
    canvas.drawRightString(w - 44, 21, str(doc.page))
    canvas.restoreState()


class Diagram(Flowable):
    """Small, vector schema diagram matching the actual declared relationships."""
    def __init__(self):
        super().__init__()
        self.width, self.height = 524, 214

    def draw(self):
        c = self.canv
        boxes = {
            "customers": (0, 156, "PK customer_id"),
            "orders": (183, 156, "PK order_id"),
            "order_items": (366, 156, "PK order_item_id"),
            "pc_customer_profiles": (0, 78, "logical: customer_id"),
            "pc_product_pairs": (183, 78, "logical: two product IDs"),
            "products": (366, 78, "PK product_id"),
            "product_images": (0, 0, "PK uri"),
            "product_manuals": (183, 0, "PK uri"),
        }

        def edge(x0, y0, x1, y1, dashed=False):
            c.setStrokeColor(MUTED)
            c.setDash(3, 3) if dashed else c.setDash()
            c.line(x0, y0, x1, y1)
            c.setDash()
        edge(158, 181, 183, 181)
        edge(341, 181, 366, 181)
        edge(445, 156, 445, 128, True)
        edge(79, 156, 79, 128, True)
        edge(341, 103, 366, 103, True)
        for name, (x, y, key) in boxes.items():
            c.setFillColor(PALE)
            c.setStrokeColor(LINE)
            c.roundRect(x, y, 158, 50, 4, stroke=1, fill=1)
            c.setFillColor(GREEN)
            c.setFont("Helvetica-Bold", 9 if len(name) < 20 else 8.1)
            c.drawString(x + 8, y + 31, name)
            c.setFont("Helvetica", 7.5)
            c.setFillColor(MUTED)
            c.drawString(x + 8, y + 15, key)
        c.setFont("Helvetica", 7)
        c.drawString(158, 191, "1:N")
        c.drawString(342, 191, "1:N")


def pre(text):
    return Preformatted(text, STYLES["code"])


def markdown_section(path):
    """Read the editable Part D so a teammate's review survives regeneration."""
    story = []
    for block in re.split(r"\n\s*\n", path.read_text().strip()):
        style = "title" if block.startswith("# ") else "h" if block.startswith("## ") else "body"
        text = re.sub(r"^#{1,2} ", "", block)
        text = escape(text).replace("\n", " ")
        text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"\[([^\]]+)\]\((https://[^)]+)\)",
                      r"<link href='\2' color='#1d5449'>\1</link>", text)
        if text.startswith("[D-ref"):
            style = "small"
        story.append(p(text, style))
    return story


def cover():
    return [Spacer(1, 40), p("Cymbal Pets Workload Studio", "title"),
            p("Phase 2 revised report | Parts A-E | Review copy", "h"),
            p("<br/>".join(NAMES)), Spacer(1, 15),
            p(f"Repository: <link href='{REPO}' color='#1d5449'>{REPO}</link>"),
            p("<b>Verified application, SQL and measurement tag: phase-3</b><br/>"
              f"Commit: {COMMIT}<br/>Committed November 25, 2026, 8:25:16 PM Pacific."),
            p(f"Project: <b>{PROJECT}</b> (cmpe138-fa25)<br/>"
              "Dataset: <b>cmpe138_project</b> | Location: <b>US</b>"),
            p("Report revised using the November 25 live verification. This PDF replaces the older "
              "A-E text and retains the corrected Part C measurements. Workload results and table sizes "
              "come from the same copied dataset, with the original source restored after application tests."),
            p("<b>Team completion before submission:</b> the team will write the AI-use paragraph in E3 "
              "and mirror it in the SQL. "
              "The report revision is local and is not included in the existing phase-3 tag. "
              "A phase-2-redo submission tag has not been created."),
            Spacer(1, 15),
            p("A. Build and data | B. Exact workload and frequencies | C. Measured analysis<br/>"
              "D. What the numbers say | E. Team, spend and tools", "small"), PageBreak()]


def part_a():
    story = [p("Part A. The build", "title"), p("A1. Copied tables, rows, sizes and keys", "h"),
             p(f"Source: bigquery-public-data.cymbal_pets. Target: {PROJECT}.cmpe138_project (US). "
               "The seed copies every source row, projecting six customer fields, six order fields and five "
               "order-item fields; products, product_images and product_manuals retain all source columns. "
               "The two summary tables are derived locally and are additional to the six copied base tables.")]
    rows = []
    for item in SEED["final_tables"]:
        name = item["table"]
        grain, key, _ = GRAINS[name]
        rows.append([name, grain, key, number(int(item["rows"])), number(int(item["logical_bytes"])),
                     f"{int(item['logical_bytes']) / 2**20:.4f}"])
    story += [table(["Table", "One row", "Primary / logical key", "Rows", "Logical bytes", "MiB"],
                    rows, [105, 92, 94, 75, 95, 63]), Spacer(1, 9)]
    base = SEED["final_tables"][:6]
    base_bytes = sum(int(x["logical_bytes"]) for x in base)
    all_bytes = sum(int(x["logical_bytes"]) for x in SEED["final_tables"])
    story += [p(f"Six base tables: <b>{number(sum(int(x['rows']) for x in base))} rows</b>, "
                f"<b>{number(base_bytes)} bytes = {base_bytes / 2**20:.4f} MiB</b>. Including summaries: "
                f"<b>{number(all_bytes)} bytes = {all_bytes / 2**20:.4f} MiB</b>. "
                "These are logical data sizes, not processed-query bytes or dollar charges. One MiB = 1,048,576 bytes."),
              p("Size provenance: the November 25 live BigQuery table metadata (numBytes), the logical-size "
                "measure displayed in table Details, saved in evidence/release-seed-verification.json. "
                "The largest copied table has 4,316,985 rows. Summary keys arise from GROUP BY and are not declared constraints.", "small"),
              PageBreak(), p("A2. Relationships and normalization", "title"), Diagram(),
              p("Solid links are declared NOT ENFORCED foreign keys: customers to orders, and orders to "
                "order_items (one to many). Dashed links are logical/derived relationships: products to "
                "items, customers to profiles, and products to pair IDs. Profile arrays and pairs derive from "
                "the order history; those lineage paths are omitted for clarity. Image/manual metadata has "
                "only its own URI key; no product FK is invented.", "small")]
    story += [table(["Logical relationship", "Orphan rows", "FK declared"], [
        ["orders.customer_id -> customers.customer_id", "0", "Yes"],
        ["order_items.order_id -> orders.order_id", "0", "Yes"],
        ["order_items.product_id -> products.product_id", "25,535", "No; conditional"],
    ], [340, 80, 104]), Spacer(1, 7),
        p("All six copied primary keys were unique and non-null in the count checks. BigQuery does not "
          "enforce these declarations: duplicate customer/product keys make joins ambiguous; duplicate order "
          "keys multiply matching lines; duplicate line keys can double-count sales; duplicate URIs conflict "
          "for the same object. Duplicate logical summary keys produce competing profiles or recommendations."),
        p("The public source itself has 25,535 items referencing missing product 122. The seed preserves "
          "those rows and omits this invalid FK unless an orphan audit returns zero. The other two FKs have "
          "zero orphans. A NOT ENFORCED declaration must still be true because the optimizer may rely on it."),
        p("Normalization: the projected customer, order and line relations separate facts by their keys: "
          "customer_id determines the copied customer attributes; order_id determines its customer/date/store/type/payment; "
          "order_item_id determines order/product/quantity/price. No additional transitive dependency is asserted "
          "without a business rule. Product search_keywords and nested embedding arrays remain from the source, "
          "so the whole copied dataset is not claimed to satisfy classical scalar 1NF/3NF. Profile arrays "
          "deliberately depart from scalar 1NF; pair counts and profiles materialize derived facts for cheaper "
          "reads, with explicit refresh and staleness costs."),
        PageBreak(), p("A3. Reproducible seed and application", "title"),
        p("Install Python 3.10+ and the official Google Cloud CLI (gcloud and bq). The application uses "
          "only Python's standard library. BigQuery must be enabled, billing configured, and the signed-in "
          "account permitted to run jobs and create/update tables. Internet access is required."),
        pre("git clone https://github.com/cmd-teemo/CMPE138G1.git\ncd CMPE138G1\ngit checkout phase-3\ngcloud auth login\npython3 -m app --project elated-lotus-508716-v7"),
        p("Open http://127.0.0.1:8000. This is the one start command after installation/sign-in. "
          "System: local browser -> Python HTTP service -> BigQuery REST API -> six base tables + two summaries. "
          "The CLI shares the SQL and REST client. gcloud supplies identity; access tokens stay in memory."),
        p("Repeat the seed-only check using the README procedure", "h"),
        pre("bq --project_id=elated-lotus-508716-v7 --location=US query \\\n  --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql\n# Run the identical seed command a second time. Then:\npython3 -m app check --project elated-lotus-508716-v7\npython3 -m app refresh --project elated-lotus-508716-v7"),
        p("CREATE OR REPLACE removes old constraints. The rejected ALTER TABLE IF EXISTS ... DROP "
          "CONSTRAINT IF EXISTS lines are gone. The target dataset was absent at initial verification. "
          "After correcting the inherited-product FK handling, the exact committed seed ran successfully twice. "
          "Every run reported source rows = copied rows = distinct keys for all six tables."),
        table(["Successful run", "Saved BigQuery seed job"], [
            [str(r["run"]), r["seed_job_id"]] for r in SEED["repeatability_runs"]], [95, 429]),
        Spacer(1, 8),
        p("Demo verification: the app ran Q01/Q03/Q05 with live estimates, committed a product-102 edit, "
          "rejected another tab's stale edit, and atomically removed order 722351 with its two items. "
          "The app reset restored the source product, order and items and rebuilt both summaries. Final "
          "integrity checks passed with the same documented source orphan count."),
        p("For the demo, use Schema & reset, run two or three workload queries with the estimate visible, "
          "then save a loaded product in Manage data. Simultaneous edits can lose updates unless guarded: "
          "the app compares the loaded values inside a transaction and requires a reload after conflict. "
          "Order and item deletion commit together. No automatic retry hides a stale edit.", "small")]
    return story


def part_b(e):
    story = [p("Part B. The workload", "title"),
             p("B1. Exact baseline SQL", "h"),
             p("Twelve proposal questions expand into fifteen statements: ten reads and five writes "
               "(Q10A/B/C, Q11, Q12). The following executable bodies are read directly from sql/workload.sql "
               "and checked against every saved benchmark record. All unqualified project references resolve "
               f"to <b>{PROJECT}.cmpe138_project</b>; the workload does not target the public dataset. "
               "Only the seed and source checks read the public source."),
             p("Named values used for the measurements (types follow the application's parameter schema):", "small")]
    for key, value in e.manifest["parameters"].items():
        story.append(p(f"<b>@{escape(key)}</b> = {escape(str(value))}", "small"))
    story += [p("The Q10C/Q12 fixture ID is unused before setup. Benchmark writes run in transactions "
                "ending in ROLLBACK; setup is excluded. Production product edits and order removal use the "
                "application's guarded scripts, whose added processing is priced separately in C5. "
                "Q12 now names inventory_level and has eight columns with eight values."),
              p("Revenue in Q08/Q09 follows the team's line-total interpretation, SUM(i.price), used in "
                "the measured baseline. A claim about real revenue still requires confirming that source "
                "business meaning. Both designs use the same interpretation.", "small"), PageBreak()]
    groups = [("Q01", "Q02", "Q03", "Q04"), ("Q05", "Q06"),
              ("Q07", "Q08", "Q09A", "Q09B"), ("Q10A", "Q10B", "Q10C", "Q11", "Q12")]
    queries = workload()
    for index, group in enumerate(groups):
        if index:
            story.append(PageBreak())
        story.append(p(f"B1. Statements ({index + 1} of {len(groups)})", "title"))
        for key in group:
            story.extend(code_block(key + " - " + queries[key]["title"], queries[key]["sql"]))
    story += [PageBreak(), p("B2. Frequency model", "title"),
              p("Planning assumptions: 500 active customers/day and a 12-hour staff day. These are "
                "modeled demand, not measured production traffic. The same frequencies price both designs; "
                "C5 adds one explicit full refresh/day for each summary."),
              table(["ID", "Calls/day", "Who runs it and why"], [
                  [k, number(FREQUENCIES[k], 1 if k == "Q10C" else 0), REASONS[k]] for k in FREQUENCIES
              ], [48, 72, 404]), Spacer(1, 8),
              p("Q10C's 0.2/day is an average over five days. Q10A and Q10B each run twice because "
                "two order-removal events require both statements; they are not four independent removals. "
                "Initial builds, benchmark fixtures and demo resets are separate from ordinary daily traffic.", "small")]
    return story


def part_d(e):
    editable = ROOT / "docs/PART_D_REVISED.md"
    if editable.exists():
        return markdown_section(editable)
    gap = e.one("before", "Q10C")["estimate_bytes"] - e.one("before", "Q10C")["bytes_processed"]
    return [p("Part D. What the numbers say", "title"),
            p("D1. Which statement dominated before and after?", "h"),
            p(f"Before tuning, Q05 contributes {number(e.before['Q05'])} of {number(e.before_total, 1)} "
              f"processed bytes/day (<b>{e.before['Q05'] / e.before_total * 100:.2f}%</b>); Q03 follows at "
              f"{e.before['Q03'] / e.before_total * 100:.2f}%. This is consistent with their assumed 1,000 "
              "and 500 calls/day repeatedly joining historical purchases. Q06 contributes "
              f"{number(e.before['Q06'])} bytes/day, <b>{e.before['Q06'] / e.before_total * 100:.2f}% "
              "(18.9% to one decimal)</b>. After replacing Q03/Q05 historical work with summary lookups, "
              f"Q06 dominates at <b>{e.after['Q06'] / e.after_total * 100:.2f}%</b> of the "
              f"{number(e.after_total, 1)}-byte recurring daily total, including refresh. Its bytes did not "
              "grow; the denominator shrank. Q01 is the largest per-call scan (186,507,434 bytes) but is "
              "only fourth per day at 100 calls. The measured processing reduction is 59.80%; Q03's slower "
              "median (213 -> 342 ms) prevents claiming both rewrites improved latency."),
            p("D2. Where was the estimate furthest from measurement?", "h"),
            p(f"The largest standalone dry-run versus actual processed-byte gap on either design is "
              f"Q10C: 38,239,270 estimated versus 38,226,855 measured, a <b>{number(gap)}-byte gap "
              "(about 0.0325% of the measured value)</b>. The estimate was taken outside the transaction; "
              "the actual DELETE was measured as a child job after inserting the controlled unreferenced "
              "fixture. The records establish the gap but do not isolate the optimizer's internal cause, "
              "so we retain both values. All other saved standalone estimates equal their actual processed "
              "bytes. Billing is a different comparison: Q02 processes 75,421 but bills 10,485,760 bytes "
              "(139.03x), while Q04 processes 6,350 but bills 10,485,760 (1,651.30x). BigQuery's minimum "
              "billing and rounding explain why billed bytes can greatly exceed small scans; this is not "
              "an estimation error. [D-ref 1]"),
            p("D3. Which assumption could be wrong, and how would we check it?", "h"),
            p("Q05's assumed 1,000 calls/day comes from 500 daily customers viewing two relevant pages. "
              "At baseline costs it exceeds Q03 only above 47,569,170,500 / 69,084,712 = 688.56 calls/day "
              "(689 integer calls), and Q06 only above 469.04 calls/day (470 integer calls). We would "
              "record successful user requests per operation and Pacific calendar day, then compare them "
              "with project-wide region-us INFORMATION_SCHEMA.JOBS labels (application=cmpe138_phase3; "
              "operation=q05, etc.) over a representative week. A SCRIPT parent is one logical request; "
              "cost accounting sums its children and excludes the parent to avoid double counting. "
              "Benchmark, refresh, seed/reset and failed/retried traffic must be separated from user calls. "
              "JOBS_BY_USER alone misses teammates' jobs. Historical orders/day do not measure recommendation "
              "requests. Replacing the frequency assumptions with observed calls can change the tuning "
              "priority and the value of a daily refresh. [D-ref 2]"),
            p("[D-ref 1] <link href='https://cloud.google.com/bigquery/pricing' color='#1d5449'>"
              "BigQuery pricing: processed/billed bytes, rounding and minimums</link>.<br/>"
              "[D-ref 2] <link href='https://docs.cloud.google.com/bigquery/docs/information-schema-jobs' "
              "color='#1d5449'>BigQuery JOBS: project scope, labels and SCRIPT parent/child accounting</link>.", "small")]


def part_e():
    return [p("Part E. Team, spend and tools", "title"),
            p("E1. Project spending", "h"),
            p(f"<b>Cloud Billing reported total project spending of $0.00, read {DATE}</b>, "
              f"for <b>{PROJECT}</b> (cmpe138-fa25). Reports was filtered to this one project, all "
              "services/SKUs/locations, all savings, and charge period September 15-November 25, 2026. "
              "September 15 is the project's creation date. Monthly grouping expands the displayed range "
              "to full September-November calendar months; on the reading date this still covers its lifetime. "
              "The page showed no cost rows and a $0.00 filtered total; it did not itemize a discount cause."),
            Screenshot(ROOT / "evidence/report-billing/total.jpg", width=524,
                       rect=(590, 495, 2960, 1705), group="report-figures"),
            Spacer(1, 8),
            p("Figure E1. Actual Cloud Billing report, framed to show the selected period and total; "
              "browser chrome and billing-account identifiers are excluded. The page warns that usage costs "
              "can take hours, and sometimes more than 24 hours, to appear. This is the displayed total as "
              "read, not a final invoice or a claim that the recent verification incurred no usage.", "small"),
            p("The 171.86 GB/day before and 69.09 GB/day after figures in Part C are hypothetical "
              "frequency-weighted processed bytes. They are not the project's accumulated spending and "
              "are not substituted for the Billing total."),
            PageBreak(), p("E2. Confirmed ownership and repository evidence", "title"),
            p("The team confirmed these full names and responsibilities. Named files and repository "
              "references are listed below."),
            table(["Member", "Team-confirmed work / named files", "Repository reference"], [
                ["Timothy Fan", "Part A: sql/seed.sql, sql/check-seed.sql and README.md data/setup content.",
                 "fa31b59 (seed), ac762a8 (checks), bc32cb3/c68234c (README), November 12."],
                ["Jonathan Ogunfunmi", "Part B: original workload.sql and workload statements; canonical replacement is sql/workload.sql.",
                 "cc002b2, November 12, JonathanOgu. The old root file was replaced in the verified release."],
                ["Leo Nguyen", "Part C analysis. Current verified app/SQL/evidence are in app/, sql/ and evidence/; editable revision: docs/PART_C_CORRECTED.md.",
                 "99d9c54, November 25, cmd-teemo; earlier README commits October 13. Revised report files are local."],
                ["Yashas Satheesh", "Assigned Part D review.", "docs/PART_D_REVISED.md"],
            ], [96, 238, 190]), Spacer(1, 9),
            p("The history has work on October 13, November 12 and November 25. The existing phase-3 tag continues "
              "to identify the verified release. The revised report is not yet in that tag."),
            p("E3. AI disclosure - team to write", "h"),
            table(["Reserved for the team's paragraph"], [[
                "The user will write this paragraph. Identify every AI tool used in the original Phase 1/2 "
                "work and the revisions, and what each tool helped produce. Mirror the completed disclosure "
                "in the SQL comments. This required paragraph is intentionally pending."
            ]], [524]), Spacer(1, 7),
            p("Verified context for that paragraph: this session used OpenAI Codex for application/SQL "
              "repairs, measurement tooling and verification, and report drafting/assembly. Earlier use has "
              "not been supplied. Existing SQL headers disclose the known current Codex assistance; they "
              "are not a substitute for the team's complete historical disclosure.", "small"),
            p("E4. Credentials", "h"),
            p("The instructor's review reported no credentials in the repository history. The current app "
              "uses the signed-in gcloud identity and keeps access tokens in memory. .env, credentials and "
              "service-account JSON patterns are ignored; raw customer results and browser evidence remain "
              "local. No authentication tokens or private billing-account identifiers are included in this report.", "small")]


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    e = Evidence()
    assert SEED["final_integrity_complete"]
    for run in SEED["repeatability_runs"]:
        statements = lambda sql: "\n".join(line for line in sql.splitlines()
                                           if not line.lstrip().startswith("--")).strip()
        assert statements(run["seed_sql"]) == statements((ROOT / "sql/seed.sql").read_text())
        assert all(r["source_rows"] == r["copy_rows"] == r["distinct_keys"]
                   for r in run["source_count_checks"])
    sections = {"A": part_a(), "B": part_b(e), "C": build_part_c(e, integrated=True),
                "D": part_d(e), "E": part_e()}
    story = cover()
    for key, section in sections.items():
        if key != "D":
            write_editable_section(section, ROOT / f"docs/PART_{key}_REVISED.md")
        elif not (ROOT / "docs/PART_D_REVISED.md").exists():
            write_editable_section(section, ROOT / "docs/PART_D_REVISED.md")
        story.extend(section)
        if key != "E":
            story.append(PageBreak())
    write_editable_section(story, ROOT / "docs/PHASE2_REVISED.md")
    document(FINAL, on_page=footer, title="CMPE 138 - Phase 2 revised report").build(story)
    billing = {
        "project": PROJECT, "project_display_name": "cmpe138-fa25", "read_date": "2026-11-25",
        "displayed_total": "$0.00", "charge_period_selected": ["2026-09-15", "2026-11-25"],
        "project_creation_date": "2026-09-15", "project_filter_count": 1,
        "services": "all", "savings": "all", "grouping": "monthly",
        "grouping_note": "Console expands to full September-November months; covers project lifetime through reading.",
        "limitation": "No cost rows displayed; costs can take more than 24 hours to appear. Not a final invoice.",
        "evidence": "output/pdf/report-figures/total.png",
    }
    (OUTPUT / "billing-verification.json").write_text(json.dumps(billing, indent=2) + "\n")
    print(FINAL)


if __name__ == "__main__":
    main()
