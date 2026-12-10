"""Build a separate Phase 3 technical report from verified, saved observations.

No Cloud jobs are submitted. The published Phase 2 report is never overwritten.
Requires the document-authoring runtime's reportlab and pypdf dependencies.
"""
from decimal import Decimal
from xml.sax.saxutils import escape

from reportlab.lib.utils import ImageReader
from reportlab.platypus import Flowable, Image, PageBreak, Spacer, TableStyle

from .part_c import (COMMIT, FREQUENCIES, GREEN, LINE, MUTED, OUTPUT, PALE,
                     REPO, ROOT, Evidence, code_block, document, number, p,
                     table, workload, write_editable_section)
from .phase2_report import Diagram, GRAINS, NAMES

FINAL = OUTPUT / "CMPE138-Phase3-Technical-Report.pdf"
REFERENCES = [
    ("R1", "B. Smith and G. Linden. Two Decades of Recommender Systems at Amazon.com. IEEE Internet Computing, 2017.",
     "https://cdn.amazon.science/76/9e/7eac89c14a838746e91dde0a5e9f/two-decades-of-recommender-systems-at-amazon.pdf"),
    ("R2", "Google Cloud. Introduction to materialized views. Accessed November 30, 2026.",
     "https://docs.cloud.google.com/bigquery/docs/materialized-views-intro"),
    ("R3", "Google Cloud. Introduction to clustered tables. Accessed November 30, 2026.",
     "https://docs.cloud.google.com/bigquery/docs/clustered-tables"),
]


def footer(canvas, doc):
    w, h = canvas._pagesize
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(44, h - 32, w - 44, h - 32)
    canvas.line(44, 32, w - 44, 32)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.2)
    canvas.drawString(44, h - 24, "CMPE 138 | Cymbal Pets | Phase 3 technical report draft")
    canvas.drawString(44, 21, "Benchmark: November 25, 2026 | Review branch: codex/phase3-requirements")
    canvas.drawRightString(w - 44, 21, str(doc.page))
    canvas.restoreState()


class Architecture(Flowable):
    def __init__(self):
        super().__init__()
        self.width, self.height = 524, 75

    def draw(self):
        c = self.canv
        labels = [("Browser / CLI", "Staff inputs"), ("Python application", "Guards + gcloud identity"),
                  ("BigQuery REST", "Six base + two summaries")]
        for i, (title, detail) in enumerate(labels):
            x = i * 183
            c.setFillColor(PALE)
            c.setStrokeColor(LINE)
            c.roundRect(x, 8, 158, 52, 4, fill=1, stroke=1)
            c.setFillColor(GREEN)
            c.setFont("Helvetica-Bold", 10)
            c.drawString(x + 8, 40, title)
            c.setFont("Helvetica", 7.7)
            c.drawString(x + 8, 23, detail)
            if i < 2:
                c.line(x + 159, 34, x + 180, 34)
                c.line(x + 176, 37, x + 180, 34)
                c.line(x + 176, 31, x + 180, 34)


class ScanChart(Flowable):
    def __init__(self, evidence):
        super().__init__()
        self.width, self.height, self.e = 524, 116, evidence

    def draw(self):
        c = self.canv
        for row, key in enumerate(("Q03", "Q05")):
            y = 85 - row * 54
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(GREEN)
            c.drawString(0, y + 5, key)
            for offset, design, color in ((0, "before", MUTED), (-20, "after", GREEN)):
                value = self.e.one(design, key)["bytes_processed"] / 1_000_000
                c.setFillColor(color)
                c.rect(85, y + offset, value * 3.35, 13, fill=1, stroke=0)
                c.setFont("Helvetica", 8)
                c.drawString(32, y + offset + 3, design)
                c.drawString(90 + value * 3.35, y + offset + 3, f"{value:.3f} MB")


def add_markdown_table(story, path):
    lines = [s for s in path.read_text().splitlines() if s.startswith("|")]
    rows = [[v.strip().replace("`", "") for v in line.strip("|").split("|")] for line in lines]
    item = table(rows[0], rows[2:], [118, 108, 87, 117, 94])
    item.setStyle(TableStyle([("TOPPADDING", (0, 0), (-1, -1), 3),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(item)


def build():
    e = Evidence()
    story = []
    add = story.append
    page = lambda: add(PageBreak())
    add(p("Cymbal Pets Workload Studio", "title"))
    add(p("Phase 3 technical report | November 30, 2026 review draft", "h"))
    add(p("<br/>".join(NAMES)))
    add(p(f"Repository: <link href='{REPO}' color='#1d5449'>{REPO}</link><br/>"
          "Project: elated-lotus-508716-v7 | Dataset: cmpe138_project | Location: US"))
    add(p(f"<b>Evidence baseline:</b> phase-3, commit {COMMIT}. The published tag identifies "
          "the November 25 application and SQL measurements. This separate report and November 30 "
          "application fixes are local review-branch work and are not yet included in that tag. "
          "The revised Phase 2 A-E report is preserved separately at phase-2-redo."))
    add(p("1. Introduction, motivation and problem definition", "h"))
    add(p("The dataset is bigquery-public-data.cymbal_pets, copied into six owned BigQuery tables. "
          "The base snapshot contains 6,354,404 rows, including 1,945,000 orders and 4,316,985 "
          "order lines. Its catalog has 205 products plus image/manual object metadata. Staff can "
          "inspect purchase histories, search the catalog, compare brands, examine sales and "
          "recommendation candidates, and correct catalog or order data through a local application."))
    add(p("The problem is to support repeatable interactive queries while understanding how much "
          "historical data each request reads. A small result can require a large scan: customer "
          "filters and a 205-product catalog do not eliminate the cost of joining millions of lines. "
          "The workload is interesting because two useful recommendation views repeatedly derive "
          "the same historical relationships, while data integrity and concurrent edits still matter."))
    add(p("We choose category-history recommendations (Q03) and distinct co-purchase counts (Q05). "
          "These transparent SQL algorithms require no model training and permit exact before/after "
          "result comparisons. We materialize customer profiles and directed product pairs to move "
          "repeated historical work into explicit refresh jobs. This is a processing-cost experiment; "
          "we do not claim measured recommendation accuracy or business revenue improvement."))
    add(Architecture())
    add(p("Figure 1. The browser and CLI share the same service/REST client. BigQuery holds all data; "
          "internet access and the signed-in Cloud identity are required.", "small"))

    page()
    add(p("2. Related work and design alternatives", "title"))
    add(p("<b>Offline item-to-item computation [R1].</b> Smith and Linden describe Amazon's use of "
          "precomputed related-item information to support efficient online recommendations. "
          "This separates expensive relationship computation from serving requests, but requires "
          "refresh and a useful similarity/ranking definition. Our Q05 follows that broad pattern "
          "using a directed pair table. Its score is only the number of distinct shared orders, "
          "without normalized similarity, personalization or evaluated relevance. Q03 uses category "
          "membership and excludes already purchased products. We improve measured scan cost "
          "relative to our own baseline, not Amazon's algorithm or recommendation quality."))
    add(p("<b>BigQuery materialized views [R2].</b> Google's managed materialized views reuse "
          "precomputed results and provide managed maintenance within supported query restrictions. "
          "Their convenience is balanced by SQL eligibility, refresh and storage costs. Our ordinary "
          "summary tables allow explicit SQL and reproducible full-build measurements, but refresh "
          "is manual and the snapshots can become stale. They are not automatically maintained "
          "materialized views. A managed-view design is future work only if its query forms and "
          "maintenance behavior satisfy these workload semantics."))
    add(p("<b>Clustered tables [R3].</b> BigQuery organizes clustered storage into blocks and may "
          "prune blocks using filters on clustering columns. Google's guidance says tables above "
          "64 MB are more likely to benefit; small tables may see negligible gains. Our pair table "
          "is about 1.01 MB and profile table about 25.33 MB. Both are clustered by lookup ID, but "
          "the experiment does not isolate clustering from precomputation. Replacing large joins "
          "with stored relationships explains the design change; no specific measured fraction "
          "of the gain is attributed to block pruning or to an added B-tree index."))
    add(table(["Approach", "Useful property", "Tradeoff / our choice"], [
        ["Historical joins per request", "Always reflects current base rows", "Large repeated scans; retained as baseline"],
        ["Stored summaries", "Smaller repeated reads; exact SQL semantics", "Storage and full refresh; chosen for Q03/Q05"],
        ["Managed materialized view", "Managed result reuse/maintenance", "Eligibility and maintenance constraints; not implemented"],
        ["Clustering alone", "Potential filter-driven block pruning", "Benefits depend on storage size/layout; not isolated here"],
    ], [132, 168, 224]))
    add(p("The workload frequencies model 500 daily customers plus manager activity; they are "
          "assumptions rather than observed production traffic. An algorithm that saves scans in "
          "this model can still have poor relevance, higher latency, or an uneconomic refresh "
          "frequency under a different workload."))
    for key, title, url in REFERENCES:
        add(p(f"[{key}] {escape(title)} <link href='{url}' color='#1d5449'>Primary source</link>.", "small"))

    page()
    add(p("3. Methods: data model and integrity", "title"))
    add(Diagram())
    add(p("Figure 2. Solid lines are the two declared NOT ENFORCED foreign keys (1:N). Dotted "
          "lines are logical or derived relationships. Image/manual tables have URI keys and no "
          "invented product-ID relationship. Summary keys are logical, not declared constraints.", "small"))
    rows = [[name, grain, key] for name, (grain, key, _) in GRAINS.items()]
    add(table(["Table", "One row", "Key"], rows, [135, 190, 199]))
    add(p("The six base keys are declared NOT ENFORCED, so duplicate/NULL checks remain required. "
          "Duplicate customers or orders multiply joined histories; duplicate product keys make "
          "catalog updates ambiguous and inflate joins. The source includes 25,535 order items "
          "referencing missing product 122. We preserve the source and omit that invalid product "
          "FK. The customer/order and order/item relationships have zero orphans in the saved "
          "seed check. Incorrect declared keys can mislead query optimization."))
    add(p("The base logical entities separate customers, orders, lines and products, but a primary "
          "key alone does not prove 3NF. The copied products also retain repeated/nested fields. "
          "Profiles deliberately store arrays, departing from classical scalar 1NF to reduce "
          "repeated work. Six base tables occupy 265,033,663 logical bytes (252.76 MiB); with "
          "both summaries the total is 291,375,906 bytes (277.88 MiB), as measured November 25."))

    page()
    add(p("3.1 Application features and implementation", "title"))
    add(p("Python's standard library serves a local browser interface and CLI. All user values "
          "are named SQL parameters. The browser shows Estimate scan before enabling Run; changed "
          "inputs require a new estimate. Runs show "
          "actual processed/billed bytes, uncached elapsed time, result count and a job link. "
          "The preview limit of 1,000 rows does not reduce the underlying query scan."))
    add_markdown_table(story, ROOT / "docs/FEATURE_QUERY_MAP.md")
    add(p("Product edits compare the three originally loaded values inside a transaction. A stale "
          "edit or conflicting transaction fails; the user reloads and reviews instead of blindly "
          "retrying. Order removal deletes items and parent atomically. BigQuery does not enforce "
          "unique keys, so no production insert form is exposed without an ID-allocation strategy. "
          "Q10C and Q12 remain measured rollback-only benchmark statements. The browser can save "
          "a before-change result and compare a fresh run with identical query inputs; both "
          "previews remain in tab memory only."))
    add(p(f"SQL source: <link href='{REPO}/tree/{COMMIT}/sql' color='#1d5449'>"
          "immutable phase-3 SQL directory</link>. Guarded writes use update-product.sql and "
          "delete-order.sql; the complete feature map is docs/FEATURE_QUERY_MAP.md."))

    for key in ("Q03", "Q05"):
        page()
        add(p(f"3.2 Exact {key} workload SQL", "title"))
        add(p("The dataset prefix is resolved by the application to the selected project. "
              "These are the same executable workload statements checked against the benchmark manifest."))
        for design in ("before", "after"):
            story.extend(code_block(f"{key} {design} | sql/workload{'-after' if design == 'after' else ''}.sql",
                                    workload(design)[key]["sql"]))
        if key == "Q03":
            add(p("Input: customer_id = 29858. Output: catalog products in previously purchased "
                  "categories, excluding purchased product IDs; 138 rows in the equivalence check. "
                  "The tuned form reads stored product/category arrays instead of repeatedly "
                  "joining customers, orders and order items."))
        else:
            add(p("Input: product_id = 102. Output: other products with distinct shared-order counts, "
                  "ranked by count; 204 rows. The pair build joins order_items to itself by order, "
                  "excludes identical products and groups directed pairs. The tuned request filters "
                  "the stored pair table and joins current product details."))
            add(p("Both summaries are rebuilt with CREATE OR REPLACE TABLE from tuning.sql. "
                  "Refresh after order-membership changes and changes affecting category profiles. "
                  "Name/price/description display values remain live through the products join. "
                  "A once-daily refresh is a costing assumption; no Cloud schedule is installed."))

    page()
    add(p("4. Query analysis and estimated I/O", "title"))
    add(p("Q05 contributes 40.20% and Q03 27.68% of measured baseline daily processing. They are "
          "the optimization targets because their historical joins recur frequently. An equality "
          "filter on an unpartitioned base table can still scan referenced columns across many "
          "rows. Conventional B-tree indexes were not added. The change is precomputation plus "
          "clustering, with the separate effects not experimentally isolated."))
    rows = []
    estimates = {}
    for design in ("before", "after"):
        estimates[design] = sum(Decimal(str(frequency)) * Decimal(e.one(design, key)["estimate_bytes"])
                                for key, frequency in FREQUENCIES.items())
    for key, frequency in FREQUENCIES.items():
        rows.append([key, str(frequency), number(e.one("before", key)["estimate_bytes"]),
                     number(e.one("after", key)["estimate_bytes"])])
    add(table(["SQL ID", "Calls/day", "Before estimate, bytes/call", "After estimate, bytes/call"],
              rows, [58, 64, 201, 201]))
    add(p("Frequency model: 500 customers/day, three searches and two product pages each; "
          "manager dashboard activity and occasional changes supply the other calls. These "
          "frequencies were not measured. A fractional 0.2 Q10C call/day means one every five days."))
    add(p(f"<b>Dry-run query totals:</b> before = {number(estimates['before'], 1)} bytes/day; "
          f"after query calls = {number(estimates['after'], 1)}. Adding the separately <b>measured</b> "
          f"refresh allowance of {number(e.refresh)} gives {number(estimates['after'] + e.refresh, 1)} "
          "bytes/day. This last value is a forecast combining query estimates and a measured "
          "refresh allowance: no refresh dry-run observation was saved. Processed bytes are not "
          "billed bytes or dollar spending."))
    add(p("Estimates and actual totals differ by 2,483 bytes/day because Q10C's estimate is "
          "38,239,270 bytes while actual processing is 38,226,855, multiplied by 0.2 calls/day. "
          "The remaining recorded per-call estimates match actual processing in this snapshot.", "small"))

    page()
    add(p("5. Results and findings", "title"))
    add(p("The November 25 benchmark has 42 complete uncached records. Q03/Q05 ran three times "
          "per design with identical inputs; other statements ran once. The manifest stores exact "
          "SQL, parameters, dry-run estimates, job IDs and equivalence outcomes. Both optimized "
          "outputs matched the baseline as multisets for the tested inputs. DML timings are child "
          "jobs inside controlled rollback fixtures and exclude setup and COMMIT overhead."))
    add(table(["Query / design", "Processed bytes", "Raw elapsed ms", "Median ms"], [
        [f"{key} {design}", number(e.one(design, key)["bytes_processed"]),
         ", ".join(str(r["elapsed_ms"]) for r in e.samples(design, key)), str(e.ms(design, key))]
        for key in ("Q03", "Q05") for design in ("before", "after")
    ], [106, 139, 170, 109]))
    add(Spacer(1, 9))
    add(ScanChart(e))
    add(p("Figure 3. Per-request processed bytes in decimal MB; shorter bars mean less processing. "
          "Q03 falls 73.30% and Q05 98.51%. This chart measures bytes, not latency or dollars.", "small"))
    add(p("Q05's median falls from 332 to 175 ms, a 47.29% reduction. Q03's median rises from "
          "213 to 342 ms, a 60.56% increase, despite fewer bytes. Three samples do not establish "
          "statistical latency reliability; scheduling and execution overhead matter. Other "
          "unchanged queries also vary, so byte savings must not be described as universal speedup."))
    add(table(["Measured workload model", "Bytes/day"], [
        ["Before calls", number(e.before_total, 1)],
        ["After calls", number(e.after_calls, 1)],
        ["One pair + profile refresh/day", number(e.refresh, 1)],
        ["After recurring total", number(e.after_total, 1)],
        [f"Savings ({e.percent:.2f}%)", number(e.savings, 1)],
    ], [330, 194]))
    add(p(f"Initial build separately processes {number(e.build)} bytes. Pair/profile refresh "
          "jobs process 69,071,760 and 95,068,416 bytes and take 2,841 and 8,666 ms. Full guarded "
          "application writes add verification/guard reads beyond the canonical workload: the "
          "saved daily adjustment is 31,810,710 bytes in both designs. Including it yields "
          "171,887,389,283 before and 69,125,370,959 after. No new dollar-cost claim is derived "
          "from these scans."))

    page()
    add(p("5.1 Actual execution-plan evidence", "title"))
    for design in ("before", "after"):
        path = OUTPUT / "part-c-figures" / f"q05-{design}-execution-graph.png"
        iw, ih = ImageReader(str(path)).getSize()
        add(Image(str(path), width=524, height=524 * ih / iw))
        add(p(f"Figure {'4' if design == 'before' else '5'}. Actual Q05 {design} Execution graph, "
              "November 25 run 1. Captured graph times are single runs, not the medians above.", "small"))
    add(p("Both plans report one fused execution stage. Within it, JOIN steps fall from two to "
          "one and aggregate steps from four to zero. Records read fall from 8,634,175 to 42,435; "
          "both write 204 records. Slot time falls from 2,892 to 15 slot-ms; recorded shuffle "
          "output is zero in both. These observations support the removal of request-time "
          "historical aggregation, without inventing a missing multi-stage shuffle graph."))
    add(p("After tuning, Q06 becomes the largest modeled scan contributor (46.90%). Future work "
          "should evaluate a category-cohort summary with its own freshness, storage and refresh "
          "costs. Also test more customer/product inputs, collect larger randomized latency "
          "samples, evaluate recommendation relevance and verify item.price semantics before "
          "making revenue claims. Current SUM(price) assumes line totals."))

    page()
    add(p("6. Conclusions and lessons learned", "title"))
    add(p("Moving repeated historical computation into two summaries reduces modeled recurring "
          "processing by 59.80% including a daily refresh. The strongest lesson is that scan cost, "
          "elapsed time and recommendation quality are separate outcomes: Q03 reads less but "
          "has a slower measured median, and no quality metric was collected. The design trades "
          "freshness and maintenance effort for smaller repeated reads."))
    add(p("A reproducible experiment must retain the exact SQL, parameters, cache settings, raw "
          "samples and units. Dry-run estimates are forecasts, actual processing is observed work, "
          "and billing is a separate measurement. Keys declared NOT ENFORCED require real data "
          "checks. Transactions protect multi-statement changes, while optimistic comparisons "
          "make stale user intent visible. Neither mechanism automatically updates summary tables."))
    add(p("7. Reproduction, verification and release scope", "h"))
    story.extend(code_block("Laptop setup and launch", "gcloud auth login\n"
                            "python3 -m app --project elated-lotus-508716-v7"))
    add(p("Use README.md for installation, seed-twice commands and optional benchmark reproduction. "
          "For the timed demo, perform a live reset ending with row-count checks. Run Q05 after "
          "(product 102), then Q02 (Toys, budget 50) and keep its result. Edit the name of a product "
          "shown by Q02 through Manage data, then estimate and rerun the same Q02 to show both "
          "names for that product ID. Each run requires its estimate on screen first. Reset replaces "
          "the owned copied dataset; coordinate with the team. Each Cloud job has cache disabled "
          "and a 500,000,000-byte maximum billed setting. The app needs Python 3.10+ and gcloud/bq, "
          "with no third-party Python or JavaScript packages."))
    add(p("November 30 checks passed 25 automated tests, live browser reads for Q01/Q03/Q05 and "
          "eight-table inspection. Successful write and stale-tab browser flows used isolated "
          "fixtures; earlier November 25 evidence contains committed Cloud changes and reset. "
          "See WEBAPP_TEST_REPORT.md. A macOS Python trust-store issue was repaired while keeping "
          "certificate and hostname verification enabled."))
    add(p("<b>Before submission:</b> team review, actual slide file, timed eight-minute laptop "
          "rehearsal, individual Canvas survey, and the final reviewed release remain. The latest "
          "announcement requires the application/tag before December 1 at 9:00 AM. The old "
          "April/May dates in the supplied report handout are not used. The complete current "
          "A-F/optional G rubric was not supplied, so this report does not claim unseen extra credit."))
    add(p("AI-use disclosure", "h"))
    add(p(escape((ROOT / "docs/AI_DISCLOSURE.txt").read_text().strip())))
    add(p("References and reproducibility artifacts", "h"))
    for key, title, url in REFERENCES:
        add(p(f"[{key}] {escape(title)} <link href='{url}' color='#1d5449'>Source link</link>.", "small"))
    add(p("Repository evidence: evidence/live-benchmark/verification-manifest.json, measurements.csv, "
          "summary.md, q05-before-plan.json and q05-after-plan.json; "
          "evidence/release-seed-verification.json. Related review files: SCHEMA.md, FEATURE_QUERY_MAP.md, "
          "PHASE3_REQUIREMENTS_AUDIT.md and PHASE3_WORK_SPLIT.md under docs/.", "small"))

    write_editable_section(story, ROOT / "docs/PHASE3_TECHNICAL_REPORT.md")
    with (ROOT / "docs/PHASE3_TECHNICAL_REPORT.md").open("a") as stream:
        stream.write("\nFigures: see [schema](SCHEMA.md) and the generated PDF; graph PNGs are in "
                     "`output/pdf/part-c-figures/`. Rebuild with `python3 -m reports.phase3_report`.\n")
    document(FINAL, on_page=footer, title="CMPE 138 - Phase 3 Technical Report Draft").build(story)
    print(FINAL)


if __name__ == "__main__":
    # The December retrospective rubric supersedes the earlier technical draft.
    from .phase3_retrospective import build as build_retrospective
    build_retrospective()
