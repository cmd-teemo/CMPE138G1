"""Build the corrected Part C and replace it in the supplied report PDF.

Requires reportlab, pypdf and pdfplumber in the document-authoring environment.
All quantitative tables are derived from the saved live benchmark, not the old PDF.
"""
import argparse
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
from statistics import median
import subprocess
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, NextPageTemplate, Preformatted, Flowable,
)

from app.queries import ROOT, FREQUENCIES, READS, blocks
from experiments.baseline import workload

EVIDENCE = ROOT / "evidence" / "live-benchmark"
TMP = ROOT / "tmp" / "pdfs" / "part-c"
OUTPUT = ROOT / "output" / "pdf"
COMMIT = "99d9c544fc706bbbfe74b2da0f30b08aebf44214"
REPO = "https://github.com/cmd-teemo/CMPE138G1"
GREEN = colors.HexColor("#1d5449")
MUTED = colors.HexColor("#596b66")
LINE = colors.HexColor("#d8e1dc")
PALE = colors.HexColor("#f0f5f1")


def number(value, places=0):
    return f"{value:,.{places}f}"


class Evidence:
    def __init__(self):
        self.manifest = json.loads((EVIDENCE / "verification-manifest.json").read_text())
        self.records = self.manifest["records"]
        m = self.manifest
        assert m["complete"] and m["equivalence"] == {"Q03": True, "Q05": True}
        assert m["dataset"] == "cmpe138_project" and m["location"] == "US"
        assert not m["cache_enabled"] and len(self.records) == 42
        assert all(not r["cache_hit"] for r in self.records)
        for design in ("before", "after"):
            queries = workload(design)
            for key in FREQUENCIES:
                samples = self.samples(design, key)
                expected = 3 if key in ("Q03", "Q05") else 1
                assert [r["run"] for r in samples] == list(range(1, expected + 1))
                assert len({r["bytes_processed"] for r in samples}) == 1
                assert all(r["sql"].strip() == queries[key]["sql"].strip() for r in samples)
                if key not in READS:
                    assert all(r["rolled_back"] for r in samples)
        with (EVIDENCE / "measurements.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == len(self.records)
        for row, record in zip(rows, self.records):
            assert row["job_id"] == record["job_id"]
            for key in ("bytes_processed", "bytes_billed", "elapsed_ms"):
                assert int(row[key]) == record[key]
        self.before = {k: self.daily("before", k) for k in FREQUENCIES}
        self.after = {k: self.daily("after", k) for k in FREQUENCIES}
        self.before_total = sum(self.before.values())
        self.after_calls = sum(self.after.values())
        self.refresh = sum(r["bytes_processed"] for r in self.records if r["design"] == "refresh")
        self.build = sum(r["bytes_processed"] for r in self.records if r["design"] == "build")
        self.after_total = self.after_calls + self.refresh
        self.savings = self.before_total - self.after_total
        self.percent = self.savings / self.before_total * 100
        self.unchanged = self.before_total - self.before["Q03"] - self.before["Q05"]
        self.plans = {d: json.loads((EVIDENCE / f"q05-{d}-plan.json").read_text())
                      for d in ("before", "after")}

    def samples(self, design, key):
        return sorted((r for r in self.records if r["design"] == design and r["id"] == key),
                      key=lambda r: r["run"])

    def one(self, design, key):
        return self.samples(design, key)[0]

    def ms(self, design, key):
        return median(r["elapsed_ms"] for r in self.samples(design, key))

    def daily(self, design, key):
        return Decimal(self.one(design, key)["bytes_processed"]) * Decimal(str(FREQUENCIES[key]))


STYLES = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20, leading=24,
                            textColor=GREEN, spaceAfter=12),
    "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12, leading=15,
                        textColor=GREEN, spaceBefore=7, spaceAfter=8, keepWithNext=True),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.2, leading=12.6,
                           textColor=colors.HexColor("#23332f"), spaceAfter=8),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=7.8, leading=10.5,
                            textColor=MUTED, spaceAfter=6),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=7.7, leading=10),
    "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=7.5, leading=9.5,
                         textColor=colors.white),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=7.2, leading=9.1,
                           leftIndent=5, rightIndent=3, spaceAfter=7, textColor=colors.HexColor("#23332f")),
}


def p(text, style="body"):
    return Paragraph(text, STYLES[style])


def table(headers, rows, widths):
    data = [[p(escape(str(v)), "th") for v in headers]]
    data += [[p(escape(str(v)), "cell") for v in row] for row in rows]
    item = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    item.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, 0), .5, GREEN),
        ("LINEBELOW", (0, 1), (-1, -1), .35, LINE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
    ]))
    return item


def footer(canvas, doc):
    width, height = canvas._pagesize
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(44, height - 32, width - 44, height - 32)
    canvas.setFont("Helvetica", 7.2)
    canvas.setFillColor(MUTED)
    canvas.drawString(44, height - 24, "CMPE 138 | Part C corrected analysis | November 25, 2026 measurements")
    canvas.line(44, 32, width - 44, 32)
    canvas.drawString(44, 21, "SQL and measurement baseline: phase-3 / 99d9c54")
    canvas.drawRightString(width - 44, 21, f"C-{doc.page}")
    canvas.restoreState()


def document(path, on_page=footer, title="CMPE 138 - Corrected Part C"):
    doc = BaseDocTemplate(str(path), pagesize=letter, title=title,
                          author="CMPE 138 Group 1", leftMargin=44, rightMargin=44,
                          topMargin=46, bottomMargin=44)
    for key, size in (("portrait", letter), ("landscape", landscape(letter))):
        width, height = size
        frame = Frame(44, 44, width - 88, height - 92, leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0, id=key)
        doc.addPageTemplates(PageTemplate(id=key, frames=[frame], pagesize=size, onPage=on_page))
    return doc


class Screenshot(Flowable):
    """Render a framed screenshot PDF so hidden browser chrome is not embedded."""
    def __init__(self, path, width=704, rect=None, group="part-c-figures"):
        Flowable.__init__(self)
        original = ImageReader(str(path))
        iw, ih = original.getSize()
        x0, y0, x1, y1 = rect or (350, 340, iw - 18, min(1210, ih))
        scale = width / (x1 - x0)
        self.width = width
        self.height = (y1 - y0) * scale
        figure_pdf = TMP / (Path(path).stem + "-framed.pdf")
        canvas = Canvas(str(figure_pdf), pagesize=(self.width, self.height))
        canvas.drawImage(original, -x0 * scale, -(ih - y1) * scale,
                         width=iw * scale, height=ih * scale)
        canvas.showPage()
        canvas.save()
        figures = OUTPUT / group
        figures.mkdir(parents=True, exist_ok=True)
        prefix = figures / Path(path).stem
        env = dict(os.environ)
        if (TMP / "fonts.conf").exists():
            env["FONTCONFIG_FILE"] = str(TMP / "fonts.conf")
        result = subprocess.run(["pdftoppm", "-r", "210", "-singlefile", "-png",
                                 str(figure_pdf), str(prefix)], capture_output=True, env=env)
        if result.returncode:
            raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
        self.path = prefix.with_suffix(".png")
        self.image = ImageReader(str(self.path))

    def draw(self):
        self.canv.drawImage(self.image, 0, 0, width=self.width, height=self.height)


def code_block(title, sql):
    # Split long SELECT lists only at whitespace for legible monospaced output.
    import textwrap
    lines = []
    for line in sql.splitlines():
        lines += textwrap.wrap(line, width=112, replace_whitespace=False,
                               drop_whitespace=False, break_long_words=False,
                               subsequent_indent="  ") or [""]
    return [p(escape(title), "h"), Preformatted("\n".join(lines), STYLES["code"])]


def write_editable_section(story, destination=None):
    """Export the exact same report content as editable repository Markdown."""
    import html
    import re
    def plain(markup):
        markup = re.sub(r"<link href='([^']+)'[^>]*>(.*?)</link>", r"[\2](\1)", markup)
        markup = re.sub(r"</?b>", "**", markup)
        markup = re.sub(r"<br\s*/?>", "\n", markup)
        return html.unescape(re.sub(r"<[^>]+>", "", markup))
    lines = []
    for item in story:
        if isinstance(item, Paragraph):
            prefix = "# " if item.style.name == "title" and not lines else "## " if item.style.name in ("title", "h") else ""
            lines.extend([prefix + plain(item.text), ""])
        elif isinstance(item, Preformatted):
            language = "bash" if item.lines[0].startswith("python3") else "text" if item.lines[0].startswith("After/day") else "sql"
            lines.extend(["```" + language, *item.lines, "```", ""])
        elif isinstance(item, Table):
            for index, row in enumerate(item._cellvalues):
                cells = [plain(v.text if isinstance(v, Paragraph) else str(v)).replace("\n", " ") for v in row]
                lines.append("| " + " | ".join(cells) + " |")
                if index == 0:
                    lines.append("| " + " | ".join("---" for _ in cells) + " |")
            lines.append("")
        elif isinstance(item, Screenshot):
            lines.extend([f"![Recorded Cloud Console evidence](../{item.path.relative_to(ROOT).as_posix()})", ""])
    Path(destination or ROOT / "docs" / "PART_C_CORRECTED.md").write_text("\n".join(lines))


def build_part_c(e, destination=None, integrated=False):
    story = []
    add = story.append
    page = lambda: add(PageBreak())
    add(p("Part C. Measured workload analysis", "title"))
    add(p("C1. Scope, workload and measurement method", "h"))
    add(p(f"This section replaces the earlier Part C and its appendices. It uses the successful "
          f"November 25 remeasurement of <b>{e.manifest['project']}.cmpe138_project</b> in <b>US</b>. "
          "The old 171,092,843,198.6-byte daily baseline belongs to different historical SQL/data projections "
          "and is not combined with these results. " + ("The exact baseline statements are printed in Part B; the build/rewrite SQL is in the C appendix."
          if integrated else "The exact measured statements are printed in the appendix.")))
    add(p("The benchmark submitted queries through the BigQuery REST API between 8:12:42 PM and 8:15:04 PM Pacific. "
          "It set <b>useQueryCache=false</b> and <b>maximumBytesBilled=500,000,000</b>. Elapsed milliseconds are "
          "endTime minus startTime, excluding local HTTP and result-download time. All 42 saved samples report "
          "cache hit false: 38 workload samples and four build/refresh samples. [1, 2]"))
    rows = [[k, workload()[k]["title"], number(FREQUENCIES[k], 1 if k == "Q10C" else 0)] for k in FREQUENCIES]
    add(table(["ID", "Measured operation", "Calls/day"], rows, [43, 409, 72]))
    add(Spacer(1, 9))
    add(p("Frequencies retain the original planning model: 500 active customers/day and a 12-hour staff day. "
          "For example, 1,500 catalog searches are three/customer, 1,000 co-purchase queries are two/customer, "
          "and Q10C at 0.2/day is one cleanup every five days. Q10A and Q10B each run twice because each of "
          "two order removals needs both statements. These are assumptions, not observed production traffic.", "small"))

    page()
    add(p("C2. Step 2 - Cost every statement", "title"))
    add(p("All values below are exact bytes. Every estimate, including all five change statements, was "
          "obtained as an individual dry run outside a transaction. Actual columns show the first uncached "
          "observation (R1); Q03/Q05 three-run medians are reported separately in C6. [1, 3]"))
    rows = []
    for key in FREQUENCIES:
        r = e.one("before", key)
        rows.append([key, number(r["estimate_bytes"]), number(r["bytes_processed"]),
                     number(r["bytes_billed"]), number(r["elapsed_ms"])])
    add(table(["ID", "Dry-run estimate", "Processed bytes", "Billed bytes", "R1 ms"], rows, [43, 125, 130, 128, 98]))
    add(Spacer(1, 11))
    add(p("The missing change estimates are now Q10A <b>172,679,400</b>, Q10B <b>84,174,995</b>, "
          "Q10C <b>38,239,270</b>, Q11 <b>3,703,390</b>, and Q12 <b>0</b> bytes. Q10C actually processed "
          "38,226,855 bytes in its controlled fixture, so the estimate is retained as a distinct observation. "
          "Q12 inserted one row with INSERT VALUES and processed zero bytes; zero is measured, not missing."))
    add(p("Change samples execute inside transactions ending with ROLLBACK. Q10A/Q10B remove the selected order's "
          "items/parent; Q10C removes a separately inserted, unreferenced fixture. Setup, assertions and SCRIPT "
          "parents are excluded by identifying the exact DML child job. Production COMMIT overhead is excluded. "
          "The CSV records each child and the manifest records its parent; no child is counted twice."))
    add(p("Processed bytes are the workload's I/O proxy, not project spending: for example, Q02 processes "
          "75,421 bytes but bills 10,485,760 bytes. One MiB is 1,048,576 bytes; decimal GB is 1,000,000,000 bytes.", "small"))

    page()
    add(p("C3. Step 3 - Multiply by frequency", "title"))
    add(p("For statement i, daily contribution = measured processed bytes/call x assumed calls/day. "
          "The table is sorted by baseline contribution and includes all fifteen statements."))
    rows = []
    for key in sorted(FREQUENCIES, key=lambda k: e.before[k], reverse=True):
        rows.append([key, number(e.one("before", key)["bytes_processed"]),
                     number(FREQUENCIES[key], 1 if key == "Q10C" else 0), number(e.before[key], 1),
                     f"{e.before[key] / e.before_total * 100:.2f}%"])
    rows.append(["Total", "", "", number(e.before_total, 1), "100.00%"])
    add(table(["ID", "Bytes/call", "Calls/day", "Bytes/day", "Share"], rows, [43, 123, 74, 207, 77]))
    add(Spacer(1, 12))
    add(p(f"The baseline is <b>{number(e.before_total, 1)} bytes/day</b> "
          f"({e.before_total / Decimal(10**9):.6f} GB/day). Q05 dominates at "
          f"{e.before['Q05'] / e.before_total * 100:.2f}%; Q03 contributes "
          f"{e.before['Q03'] / e.before_total * 100:.2f}%. Together they are "
          f"{(e.before['Q05'] + e.before['Q03']) / e.before_total * 100:.2f}% of modeled daily processing, "
          "which makes them the two tuning targets."))
    add(p(f"Q01 is the largest per-call scan at {number(e.one('before', 'Q01')['bytes_processed'])} bytes, "
          "but lower call frequency places it fourth per day. Frequency, rather than one slow or large call, "
          "determines the priority. Q06 contributes "
          f"{e.before['Q06'] / e.before_total * 100:.2f}% of this new baseline."))

    page()
    add(p("C4. Step 4 - Two targeted changes", "title"))
    add(p("Product-pair summary for Q05", "h"))
    add(p("The baseline reads order_items twice, joins on order_id, excludes the same product, and counts "
          "distinct shared orders. pc_product_pairs stores one directed pair per row, keyed logically by "
          "(product_id, related_product_id), with orders_purchased_together. Its 42,230 rows occupy "
          "1,013,520 logical bytes, and it is clustered by product_id. The rewrite filters product_id=102 "
          "and joins the live products catalog. It preserves distinct-order counting and the final ordering; "
          "no LIMIT is added. Repeated historical joining and aggregation move to a refresh."))
    add(p("Customer-profile summary for Q03", "h"))
    add(p("The baseline repeatedly joins orders, order_items and products to reconstruct the selected "
          "customer's purchased categories and product IDs. pc_customer_profiles stores one row/customer, "
          "with distinct purchased_product_ids and purchased_categories arrays, clustered by customer_id. "
          "Its 92,000 rows occupy 25,328,723 logical bytes. The rewrite uses the selected profile, IN UNNEST "
          "for categories, and NOT EXISTS over prior product IDs. Display attributes remain live in products. "
          "NULLs are ignored in the stored arrays and exclusion semantics are checked by result-multiset comparison."))
    add(p("Freshness and interpretation", "h"))
    add(p("Both summaries are ordinary stored tables, not automatically maintained materialized views. "
          "One full refresh/day is a modeling assumption; no scheduled refresh has been installed. "
          "Order membership and category changes may leave summaries stale until refresh. The arrays are "
          "intentional denormalization. Clustering is retained, but these small summaries do not establish "
          "an independent clustering benefit; the measured gain is primarily from replacing historical work. [4]"))
    add(p("The full source slice is retained. An orphan audit found 25,535 items referring to absent product "
          "122, including in the public source; that invalid FK is conditionally omitted by the seed. "
          "The pair build preserves the baseline item relationship rather than adding an orders join. "
          "The tested before/after outputs match on the same snapshot."))
    add(p("Measured statements use the report's revised semantics: Q02 category/budget with LIMIT 20; "
          "Q03 purchase history; Q04 AVG rating; Q08/Q09 SUM(item.price) under the team's line-total "
          "interpretation. Animal type is not used as a NULL-only filter. These statements were measured anew "
          + ("and are reproduced in Part B and the C appendix." if integrated else
          "and are reproduced in the appendix; historical Part B SQL is not used to generate these tables."), "small"))

    page()
    add(p("C5. Step 5 - Re-price the after design", "title"))
    add(p("Each after statement was executed, including unchanged statements and all five writes. "
          "The following is measured after bytes/call x the same call frequency, sorted by after contribution."))
    rows = []
    for key in sorted(FREQUENCIES, key=lambda k: e.after[k], reverse=True):
        rows.append([key, number(e.one("after", key)["bytes_processed"]),
                     number(FREQUENCIES[key], 1 if key == "Q10C" else 0), number(e.after[key], 1)])
    rows += [["Calls total", "", "", number(e.after_calls, 1)],
             ["Pair refresh", number(e.one("refresh", "PAIRS")["bytes_processed"]), "1", number(e.one("refresh", "PAIRS")["bytes_processed"], 1)],
             ["Profile refresh", number(e.one("refresh", "PROFILES")["bytes_processed"]), "1", number(e.one("refresh", "PROFILES")["bytes_processed"], 1)],
             ["After total", "", "", number(e.after_total, 1)]]
    add(table(["ID / maintenance", "Measured bytes/call", "Calls/day", "Bytes/day"], rows, [95, 133, 77, 219]))
    add(Spacer(1, 9))
    add(p(f"Recurring processing falls from <b>{number(e.before_total, 1)}</b> to "
          f"<b>{number(e.after_total, 1)} bytes/day</b>, including daily refreshes: "
          f"<b>{number(e.savings, 1)} bytes/day saved ({e.percent:.2f}%)</b>. "
          "Q06 now dominates, contributing "
          f"{e.after['Q06'] / e.after_total * 100:.2f}% of the recurring after total."))

    page()
    add(p("C5 continued - Builds, refreshes and writes", "title"))
    rows = []
    for key, name in (("PAIRS", "pc_product_pairs"), ("PROFILES", "pc_customer_profiles")):
        b, r = e.one("build", key), e.one("refresh", key)
        rows.append([name, number(b["bytes_processed"]), number(b["elapsed_ms"]),
                     number(r["bytes_processed"]), number(r["elapsed_ms"])])
    add(table(["Summary", "Initial bytes", "Initial ms", "Refresh bytes", "Refresh ms"], rows, [154, 107, 69, 115, 79]))
    add(Spacer(1, 11))
    add(p(f"Initial construction processes <b>{number(e.build)}</b> bytes once. A separately executed "
          f"full refresh processes <b>{number(e.refresh)}</b> bytes/cycle. These are measured refresh costs, "
          "not placeholders or an assumed reuse of the initial build figures."))
    add(p("Substitution for the earlier unresolved variables", "h"))
    add(p(f"A3 = {number(e.one('after', 'Q03')['bytes_processed'])}; A5 = "
          f"{number(e.one('after', 'Q05')['bytes_processed'])}; Fc = {number(e.one('refresh', 'PROFILES')['bytes_processed'])}; "
          f"Fp = {number(e.one('refresh', 'PAIRS')['bytes_processed'])}, all in processed bytes."))
    add(Preformatted(
        f"After/day = {number(e.unchanged, 1)}\n"
        f"          + 500 x {number(e.one('after', 'Q03')['bytes_processed'])}\n"
        f"          + 1,000 x {number(e.one('after', 'Q05')['bytes_processed'])}\n"
        f"          + {number(e.one('refresh', 'PROFILES')['bytes_processed'])} + {number(e.one('refresh', 'PAIRS')['bytes_processed'])}\n"
        f"          = {number(e.after_total, 1)} bytes", STYLES["code"]))
    add(p("For H days, if the initial build serves as day one's refresh, use "
          f"<b>{number(e.build)} + H x {number(e.after_calls, 1)} + (H - 1) x {number(e.refresh)}</b>. "
          "This counts the build once and avoids adding a refresh that did not occur on day one. "
          "Permanent-table storage and the Cloud Billing total are separate from processed-byte arithmetic."))
    add(p("Canonical writes versus the protected application", "h"))
    add(p("The workload tables price the exact DML statements in sql/workload.sql; summaries are not "
          "synchronously maintained. Production order removal combines Q10A/Q10B in one transaction, and "
          "edits use optimistic checks. The measured complete application edit costs 3,772,461 bytes and "
          "the guarded removal script costs 272,414,395 bytes. Replacing ten raw Q11 calls and two raw "
          "order-removal events with these scripts adds 31,810,710 bytes/day to either design: "
          "adjusted before 171,887,389,283.0; adjusted after 69,125,370,959.0. The raw workload and "
          "protected-script adjustments are separate to avoid double counting. Preview loads, rejected edits "
          "and admin resets are not modeled as steady application traffic."))

    page()
    add(p("C6. Step 6 - Before/after measurements", "title"))
    add(p("All rows below are actual uncached executions on each design. Q03/Q05 times are medians "
          "of three runs; other times are one observation each. Bytes were identical across repetitions "
          "of each target query. 'Unchanged' scans below are measured results, not estimates carried forward."))
    rows = [[k, number(e.one("before", k)["bytes_processed"]), number(e.one("after", k)["bytes_processed"]),
             number(e.ms("before", k)), number(e.ms("after", k))] for k in FREQUENCIES]
    add(table(["ID", "Before bytes", "After bytes", "Before ms", "After ms"], rows, [43, 145, 145, 96, 95]))
    add(Spacer(1, 10))
    rows = []
    for key in ("Q03", "Q05"):
        for design in ("before", "after"):
            samples = e.samples(design, key)
            rows.append([key, design, ", ".join(str(r["elapsed_ms"]) for r in samples), number(e.ms(design, key))])
    add(table(["Target", "Design", "R1, R2, R3 elapsed ms", "Median ms"], rows, [60, 90, 264, 110]))
    add(Spacer(1, 9))
    add(p("The complete projected-row multisets match for customer 29858 (Q03: 138 rows) and product "
          "102 (Q05: 204 rows), including duplicate multiplicity. This validates those inputs on this "
          "snapshot, not every input or correctness after stale-summary changes.", "small"))

    page()
    add(p("C6 continued - Interpretation and plan comparison", "title"))
    add(p("Q03 scans fewer bytes but did not improve measured latency", "h"))
    add(p("Q03 drops from 95,138,341 to 25,402,504 bytes/call, about 73.3% fewer processed bytes. "
          "Its median increases from 213 to 342 ms. The scan result supports the frequency-weighted "
          "processing reduction, but the runtime result does not support a Q03 speedup claim."))
    add(p("Q05 improves scans and its three-run median", "h"))
    add(p("Q05 drops from 69,084,712 to 1,026,472 bytes/call, about 98.5% fewer processed bytes. "
          "Its median falls from 332 to 175 ms. The graphs on the next two pages are the actual R1 jobs, "
          "whose wall times are 271 ms before and 600 ms after; those individual graph times are not the medians."))
    rows = [["Fused execution stages", "1", "1"], ["JOIN steps", "2", "1"],
            ["AGGREGATE steps", "4", "0"], ["Stage records read", "8,634,175", "42,435"],
            ["Stage records written", "204", "204"], ["Slot-ms", "2,892", "15"],
            ["Shuffle output bytes", "0", "0"]]
    add(table(["Q05 R1 plan observation", "Before", "After"], rows, [284, 120, 120]))
    add(Spacer(1, 11))
    add(p("The before plan reads order_items twice and products, performs the historical self-join and "
          "distinct-count aggregation inside one fused stage. The after plan reads pc_product_pairs and "
          "products, keeping only the lookup join and ordering. The observed change is in scan inputs and "
          "operators inside the stage; neither stage count nor shuffle bytes fell. These observations come "
          "from the saved plan JSON and the actual Cloud Console graphs, not from an assumed plan shape."))
    add(p("Limitations", "h"))
    add(p("Application read checks partly overlapped the benchmark; no edits or resets occurred until it "
          "finished. Cache-off does not remove scheduling variance, as Q06's after observation illustrates. "
          "Only target queries have repetitions. Daily frequencies and one refresh/day remain assumptions. "
          "Q05 returning 204 other products is not evidence of useful affinity in generated data. "
          "The results demonstrate measured processing savings with an honest mixed latency outcome."))

    add(NextPageTemplate("landscape")); page()
    for index, design in enumerate(("before", "after")):
        if index:
            page()
        r = e.one(design, "Q05")
        add(p(f"C6 evidence - Q05 {design} execution graph", "title"))
        add(p(f"Actual R1 job: <b>{r['job_id']}</b>. Elapsed {r['elapsed_ms']} ms; "
              f"{number(r['bytes_processed'])} bytes processed; {number(r['slot_ms'])} slot-ms.", "body"))
        add(Screenshot(EVIDENCE / f"q05-{design}-execution-graph.jpg"))
        add(Spacer(1, 10))
        caption = ("Before: the graph reads order_items and products, with two item reads fused into the plan; "
                   "the saved stage contains two JOIN and four AGGREGATE steps. Stage records read: 8,634,175."
                   if design == "before" else
                   "After: pc_product_pairs replaces the historical self-join and distinct aggregation. "
                   "The saved stage contains one JOIN and no AGGREGATE steps. Stage records read: 42,435.")
        add(p(caption))
        add(p("Both graphs show one completed execution stage, 204 output records and zero shuffle bytes. "
              "Browser chrome/unused margins are excluded by document framing; graph data is unaltered. "
              f"<link href='{escape(r['console_url'])}' color='#1d5449'>Open the actual BigQuery job</link>.", "small"))

    add(NextPageTemplate("portrait")); page()
    add(p("C appendix A. Measured build and rewrite SQL", "title"))
    add(p("These are the executable bodies in sql/tuning.sql and sql/workload-after.sql at phase-3 / "
          "99d9c54. Both builds use CREATE OR REPLACE for an explicit refresh. All table references resolve "
          "inside the selected project's cmpe138_project dataset."))
    for key, query in blocks("tuning.sql").items():
        story.extend(code_block(query["title"], query["sql"]))
    for key, query in blocks("workload-after.sql").items():
        story.extend(code_block(key + " after - " + query["title"], query["sql"]))

    if not integrated:
        page()
        add(p("C appendix B. Exact baseline statements", "title"))
        add(p("The following fifteen statements are the measured baseline and supersede the historical SQL "
              "printed in the older Part B. They are the bodies of sql/workload.sql. After-design statements "
              "are identical except Q03/Q05, whose exact rewrites are above. Named parameter values for this run:"))
        values = e.manifest["parameters"]
        for chunk in (list(values.items())[:5], list(values.items())[5:]):
            add(p("; ".join(f"<b>{escape(k)}</b> = {escape(str(v))}" for k, v in chunk), "small"))
        for key, query in workload().items():
            story.extend(code_block(key + " - " + query["title"], query["sql"]))

    page()
    add(p("C evidence index and reproducibility", "title"))
    add(p("The measurement snapshot is published with the repository's phase-3 tag at commit "
          f"<b>{COMMIT}</b>. These observations were not taken from the original Part C's old project/dataset."))
    for path, meaning in (
        ("evidence/live-benchmark/measurements.csv", "All 42 observations: standalone estimates, actual/billed bytes, elapsed times, cache flags and job IDs."),
        ("evidence/live-benchmark/verification-manifest.json", "Measured SQL, run parameters, parent/child job relationships, rollback flags and equivalence results."),
        ("evidence/live-benchmark/q05-before-plan.json", "Before R1 execution stage, scan inputs, operators, row counts and slot time."),
        ("evidence/live-benchmark/q05-after-plan.json", "After R1 execution stage and the observed plan change."),
        ("evidence/release-seed-verification.json", "Source/copy counts, keys and the inherited missing-product reference finding."),
    ):
        url = REPO + "/blob/" + COMMIT + "/" + path
        add(p(f"<link href='{url}' color='#1d5449'><b>{escape(path)}</b></link><br/>{escape(meaning)}", "small"))
    add(p("To collect another complete run in your project:", "h"))
    add(Preformatted("python3 -m app benchmark --project YOUR_PROJECT_ID", STYLES["code"]))
    add(p("Seed/check first, use an empty evidence output directory, keep the dataset unchanged during "
          "measurement, and preserve failures as incomplete evidence. The runner captures standalone DML "
          "dry runs, rolled-back DML child jobs, target repetitions and separately measured refreshes."))
    add(p("Method references", "h"))
    refs = [
        ("1", "BigQuery Job statistics and query configuration", "https://docs.cloud.google.com/bigquery/docs/reference/rest/v2/Job"),
        ("2", "Use cached query results - disabling cache", "https://docs.cloud.google.com/bigquery/docs/cached-results"),
        ("3", "Multi-statement queries - dry runs and child jobs", "https://docs.cloud.google.com/bigquery/docs/multi-statement-queries"),
        ("4", "Introduction to clustered tables", "https://docs.cloud.google.com/bigquery/docs/clustered-tables"),
    ]
    for label, title, url in refs:
        add(p(f"[{label}] <link href='{url}' color='#1d5449'>{escape(title)}</link>.", "small"))
    if integrated:
        return story
    add(p("AI disclosure", "h"))
    add(p("OpenAI Codex assisted with SQL reconstruction/repair, measurement tooling, evidence checks, "
          "and drafting this Part C revision. The numerical tables are calculated from the saved BigQuery "
          "job measurements; no missing measurements were invented. The team must review the report and "
          "complete its disclosure of any earlier AI use, which cannot be inferred from the supplied files.", "small"))
    write_editable_section(story)
    document(destination).build(story)


def retained_part_b_tail(destination):
    """Reflow only the shared B/C boundary page, retaining B's seven frequency rows."""
    rows = [
        ["Q09A", "Category sales over time", "4", "Managers inspect category trends four times daily."],
        ["Q09B", "Individual product sales over time", "10", "Managers investigate approximately ten products daily for purchasing or promotion decisions."],
        ["Q10A", "Delete an incorrect order's items", "2", "Staff correct approximately two erroneous orders daily, removing their dependent order items first."],
        ["Q10B", "Delete the incorrect order", "2", "Staff remove the corresponding order after deleting its items."],
        ["Q10C", "Delete a confirmed duplicate product", "0.2", "Staff remove one confirmed duplicate approximately every five days, after checking its references."],
        ["Q11", "Correct product information", "10", "Staff make approximately ten price or product-information corrections daily."],
        ["Q12", "Add a product", "1", "Staff add approximately one new catalog product daily."],
    ]
    doc = BaseDocTemplate(str(destination), pagesize=letter, leftMargin=56, rightMargin=56,
                          topMargin=58, bottomMargin=50)
    doc.addPageTemplates(PageTemplate(id="tail", frames=[Frame(56, 50, 500, 680,
                          leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)]))
    story = [p("Part B. Workload frequencies (continued)", "h"),
             table(["ID", "Operation", "Calls/day", "Who runs it and why"], rows, [46, 142, 58, 254]),
             Spacer(1, 16), p("Fractional frequencies represent daily averages. For example, Q10C's frequency "
             "of 0.2 means one execution every five days. Q10A and Q10B each run twice because both statements "
             "are required for each of the two incorrect-order removals.")]
    doc.build(story)


def replace_part_c(source, replacement, tail, destination):
    original = PdfReader(source)
    assert len(original.pages) == 24, "Source pagination changed: identify section boundaries again"
    compact = lambda text: " ".join(text.split())
    assert "Part C. The analysis" in compact(original.pages[12].extract_text())
    assert "Part D. What the numbers say" in compact(original.pages[21].extract_text())
    writer = PdfWriter()
    for page in original.pages[:12]:
        writer.add_page(page)
    writer.add_page(PdfReader(tail).pages[0])
    part_c = PdfReader(replacement)
    for page in part_c.pages:
        writer.add_page(page)
    for page in original.pages[21:]:
        writer.add_page(page)
    writer.add_metadata({"/Title": "CMPE 138 Phase 2 report - Part C corrected",
                         "/Subject": "Part C replacement using verified November 25, 2026 BigQuery measurements"})
    with Path(destination).open("wb") as stream:
        writer.write(stream)
    result = PdfReader(destination)
    assert len(result.pages) == 16 + len(part_c.pages)
    return len(part_c.pages), len(result.pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    args = parser.parse_args()
    TMP.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    e = Evidence()
    part_c = TMP / "part-c-corrected.pdf"
    tail = TMP / "retained-part-b-tail.pdf"
    final = OUTPUT / "CMPE138-Phase2-PartC-corrected.pdf"
    build_part_c(e, part_c)
    retained_part_b_tail(tail)
    c_pages, full_pages = replace_part_c(args.source, part_c, tail, final)
    print(json.dumps({"output": str(final), "part_c_pages": c_pages, "full_report_pages": full_pages,
          "before_bytes_per_day": str(e.before_total), "after_bytes_per_day": str(e.after_total),
          "daily_savings": str(e.savings), "savings_percent": str(e.percent)}, indent=2))


if __name__ == "__main__":
    main()
