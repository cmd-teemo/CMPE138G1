"""Build the Phase 3 design retrospective from frozen and newly executed evidence.

No Cloud calls, git mutations or submissions occur during report generation.
Requires reportlab and pypdf in the document-authoring Python environment.
"""
from datetime import datetime
import json
from pathlib import Path
import shutil
from statistics import median
import textwrap
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, NextPageTemplate,
                               PageBreak, PageTemplate, Paragraph, Preformatted,
                               Spacer, Table, TableStyle)

from app.queries import ROOT
from .part_c import Evidence

E = ROOT / "evidence/phase3-retrospective"
OUT = ROOT / "output/pdf/phase3-report.pdf"
GREEN = colors.HexColor("#174f49")
INK = colors.HexColor("#253530")
MUTED = colors.HexColor("#586b65")
PALE = colors.HexColor("#f0f5f2")
LINE = colors.HexColor("#cedbd4")
GOLD = colors.HexColor("#ae6b18")
ST = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=GREEN, spaceAfter=12),
    "h": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=GREEN, spaceBefore=7, spaceAfter=8, keepWithNext=True),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.7, leading=13.3, textColor=INK, spaceAfter=8),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8.2, leading=11, textColor=MUTED, spaceAfter=6),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.3, leading=11),
    "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.2, leading=10.5, textColor=colors.white),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=7.7, leading=10, textColor=INK, leftIndent=7, spaceAfter=8),
}


def read(path):
    return json.loads((E / path).read_text())


def p(text, style="body"):
    return Paragraph(text, ST[style])


def table(headers, rows, widths):
    data = [[p(escape(str(v)), "th") for v in headers]]
    data += [[p(escape(str(v)), "cell") for v in row] for row in rows]
    item = Table(data, colWidths=widths, hAlign="LEFT", repeatRows=1)
    item.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("LINEBELOW", (0, 1), (-1, -1), .4, LINE),
    ]))
    item.spaceAfter = 8
    return item


def code(text):
    lines = []
    for line in text.strip().splitlines():
        lines += textwrap.wrap(line, width=103, replace_whitespace=False,
                               break_long_words=True, subsequent_indent="  ") or [""]
    return Preformatted("\n".join(lines), ST["code"])


def footer(c, doc):
    w, h = c._pagesize
    c.saveState()
    c.setStrokeColor(LINE)
    c.line(44, h-32, w-44, h-32)
    c.line(44, 32, w-44, 32)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7.2)
    c.drawString(44, h-23, "CMPE 138 | Group 1 | Phase 3 design retrospective")
    c.drawString(44, 21, "Baseline: phase-2-redo / 67f6393 | Demo: phase-3 / 6d00842 | Evidence: December 8, 2026")
    c.drawRightString(w-44, 21, str(doc.page))
    c.restoreState()


class ERDiagram(Flowable):
    """Chen entities/attribute ovals/diamonds; min..max and double participation lines."""
    description = "One-page Chen ER diagram with all eight entities and every top-level attribute, nested-field definitions, keys, relationship roles, cardinality and participation."

    def __init__(self, schema):
        super().__init__()
        self.width, self.height = landscape(A3)[0] - 88, 627
        self.schema = {t["table"]: t for t in schema}

    def draw(self):
        c = self.canv
        centers = {"customers": (180, 495), "orders": (552, 495), "order_items": (924, 495),
                   "pc_customer_profiles": (180, 285), "products": (552, 285),
                   "pc_product_pairs": (924, 285), "product_images": (180, 83),
                   "product_manuals": (924, 83)}
        def line(points, total=False, dashed=False):
            c.setStrokeColor(MUTED if not dashed else GOLD)
            c.setLineWidth(.8)
            c.setDash(3, 2) if dashed else c.setDash()
            for offset in ([0, 2.5] if total else [0]):
                path = c.beginPath()
                path.moveTo(points[0][0]+offset, points[0][1])
                for x, y in points[1:]: path.lineTo(x+offset, y)
                c.drawPath(path)
            c.setDash()
        def diamond(x, y, label, dashed=False):
            c.setStrokeColor(GOLD if dashed else GREEN)
            c.setFillColor(colors.white)
            c.setDash(3, 2) if dashed else c.setDash()
            path = c.beginPath()
            path.moveTo(x-43, y); path.lineTo(x, y+15); path.lineTo(x+43, y); path.lineTo(x, y-15); path.close()
            c.drawPath(path, fill=1, stroke=1); c.setDash()
            c.setFillColor(INK); c.setFont("Helvetica", 7.4); c.drawCentredString(x, y-2.5, label)
        def label(x, y, text):
            c.setFillColor(INK); c.setFont("Helvetica-Bold", 8); c.drawCentredString(x, y, text)
        # A nullable customer reference is intentional in the diagram; 640,900 NULLs were measured.
        line([(174,508),(174,598),(323,598)]); line([(409,598),(546,598),(546,508)])
        diamond(366,598,"places"); label(245,605,"0..N"); label(478,605,"0..1")
        line([(558,508),(558,598),(695,598)])
        line([(781,598),(930,598),(930,508)], total=True)
        diamond(738,598,"contains"); label(620,605,"0..N"); label(860,605,"1..1")
        line([(180,482),(180,407)], dashed=True)
        line([(180,377),(180,298)], total=True, dashed=True)
        diamond(180,392,"summarized",True); label(208,439,"0..1"); label(208,335,"1..1")
        line([(924,482),(924,414),(781,414)], dashed=True)
        line([(695,414),(552,414),(552,298)], dashed=True)
        diamond(738,414,"item product",True); label(894,442,"0..1"); label(584,393,"0..N")
        line([(558,298),(558,375),(695,375)], dashed=True)
        line([(781,375),(930,375),(930,298)], dashed=True)
        diamond(738,375,"pair anchor",True); label(620,382,"0..N"); label(860,382,"0..1")
        line([(558,272),(558,207),(695,207)], dashed=True)
        line([(781,207),(930,207),(930,272)], dashed=True)
        diamond(738,207,"pair related",True); label(620,214,"0..N"); label(860,214,"0..1")
        line([(180,272),(180,180),(323,180)], dashed=True)
        line([(409,180),(546,180),(546,272)], dashed=True)
        diamond(366,180,"purchased IDs",True); label(246,187,"0..N"); label(479,187,"0..N")
        line([(564,272),(564,143),(409,143)], dashed=True)
        line([(323,143),(180,143),(180,96)], dashed=True)
        diamond(366,143,"image URI",True); label(481,150,"0..1"); label(245,150,"0..N")
        keys = {"customers": {"customer_id"}, "orders": {"order_id"}, "order_items": {"order_item_id"},
                "products": {"product_id"}, "product_images": {"uri"}, "product_manuals": {"uri"},
                "pc_product_pairs": {"product_id", "related_product_id"}, "pc_customer_profiles": {"customer_id"}}
        for name, (cx,cy) in centers.items():
            fields = self.schema[name]["fields"]
            left, right = fields[::2], fields[1::2]
            attrs = []
            for side, values in [(-1,left),(1,right)]:
                for i, f in enumerate(values):
                    x, y = cx+side*115, cy+((len(values)-1)/2-i)*20
                    line([(cx+side*56,cy),(x-side*63,y)])
                    attrs.append((x,y,f))
            c.setFillColor(PALE); c.setStrokeColor(GREEN); c.setLineWidth(1)
            c.rect(cx-56,cy-13,112,26,fill=1,stroke=1)
            c.setFillColor(GREEN); c.setFont("Helvetica-Bold",8.2); c.drawCentredString(cx,cy-2.5,name)
            for x,y,f in attrs:
                c.setFillColor(colors.white); c.setStrokeColor(MUTED); c.setLineWidth(.6)
                c.ellipse(x-63,y-8,x+63,y+8,fill=1,stroke=1)
                if f.get("mode")=="REPEATED": c.ellipse(x-60,y-6,x+60,y+6,fill=0,stroke=1)
                c.setFont("Helvetica",7.4); c.setFillColor(INK); c.drawCentredString(x,y-2.5,f["name"])
                if f["name"] in keys[name]:
                    tw=stringWidth(f["name"],"Helvetica",7.4);c.line(x-tw/2,y-4,x+tw/2,y-4)
        c.setFont("Helvetica",8.2);c.setFillColor(MUTED)
        c.drawString(0,13,"Underlined = identifier (both pair attributes jointly). Double oval = repeated attribute. Diamond = relationship.")
        c.drawString(0,0,"Double line = total participation; single = partial. Gold dashed = logical/derived link without a declared FK. Min..max labels are at each entity end.")


class SystemDiagram(Flowable):
    description = "System diagram locating the public source, seed/checks, BigQuery dataset, local workload/application, MCP server, Gemini host and Vertex AI, with named team owners on boxes."

    def __init__(self):
        super().__init__(); self.width=524;self.height=310

    def draw(self):
        c=self.canv
        def box(x,y,w,h,lines):
            c.setFillColor(PALE);c.setStrokeColor(GREEN);c.roundRect(x,y,w,h,5,fill=1,stroke=1)
            yy=y+h-14
            for i,t in enumerate(lines):
                c.setFont("Helvetica-Bold" if i==0 else "Helvetica",8 if i==0 else 7.5)
                c.setFillColor(GREEN if i==0 else INK);c.drawCentredString(x+w/2,yy,t);yy-=11
        def arrow(points):
            c.setStrokeColor(MUTED);c.setFillColor(MUTED);c.setLineWidth(.8)
            pth=c.beginPath();pth.moveTo(*points[0])
            for xy in points[1:]:pth.lineTo(*xy)
            c.drawPath(pth)
            x,y=points[-1];px,py=points[-2]
            if x==px: tri=[(x,y),(x-3,y+(5 if y<py else -5)),(x+3,y+(5 if y<py else -5))]
            else: tri=[(x,y),(x+(5 if x<px else -5),y-3),(x+(5 if x<px else -5),y+3)]
            q=c.beginPath();q.moveTo(*tri[0]);q.lineTo(*tri[1]);q.lineTo(*tri[2]);q.close();c.drawPath(q,fill=1)
        box(0,230,158,65,["Public Cymbal Pets","Google-managed BigQuery / GCS","Source/seed: Timothy Fan"])
        box(183,230,158,65,["Seed + checks + reset","Laptop: SQL / Python CLI","Timothy Fan"])
        box(366,230,158,65,["cmpe138_project","BigQuery US; 8 app tables","Schema/checks: Timothy Fan","Tuning: Leo Nguyen"])
        arrow([(158,263),(183,263)]);arrow([(341,263),(366,263)])
        box(0,123,158,72,["Workload / measurements","Laptop: fixed parameterized SQL","Jonathan Ogunfunmi","Report integration: Leo Nguyen"])
        box(183,123,158,72,["Local web application","Laptop: browser + Python REST","Leo Nguyen","Guarded edit / atomic delete"])
        box(366,123,158,72,["Design / concurrency review","Report + evidence analysis","Yashas Satheesh","Named review responsibility"])
        arrow([(262,195),(262,214),(445,214),(445,230)])
        arrow([(79,195),(79,220),(400,220),(400,230)])
        box(0,10,158,75,["Gemini host + user question","Laptop: agent/host.py","Leo Nguyen","ADC; tool call shown in JSON"])
        box(183,10,158,75,["MCP fixed-query server","Laptop: stdio JSON-RPC","Leo Nguyen","3 read tools; no SQL input"])
        box(366,10,158,75,["Gemini 3.8 Flash on Vertex","Google Cloud / global endpoint","Same project as BigQuery","Integration: Leo Nguyen"])
        arrow([(158,49),(183,49)]);arrow([(262,85),(262,111),(352,111),(352,214),(445,214),(445,230)])
        arrow([(79,10),(79,0),(445,0),(445,10)])
        c.setFont("Helvetica",7);c.setFillColor(MUTED)


def build():
    historical=Evidence()
    schema=read("schema.json")
    fds=read("nonkey-fds/results.json")[0]
    rejected=read("fd/results.json")[0]
    split=read("split/results.json")
    sizes=read("split/table-sizes.json")
    conc=read("concurrency/concurrency.json")
    checks=read("constraints/results.json")
    agent=read("agent/catalog.json")
    copurchase=read("../phase3-webapp-agent/copurchase.json")
    revenue=read("revenue/results.json")
    mapping=read("mapping/mapping.json")
    assert agent["status"]=="complete" and agent["grounding_check"]["passes"]
    assert copurchase["status"]=="complete" and copurchase["grounding_check"]["passes"]
    assert copurchase["selected_tool"]["name"]=="frequently_bought_together"
    assert conc["reset_matches_original"] and sum(s["status"]=="committed" for s in conc["sessions"])==1
    assert len(fds["rows"])==6 and all(r["violating_groups"]==0 for r in fds["rows"])
    assert len(revenue)==9 and all(not r["cache_hit"] for r in revenue)
    assert len([r for r in split if r["name"].startswith("q13_")])==6
    assert mapping["output_relations"]==15
    story=[];add=story.append
    def page(title): add(PageBreak());add(p(title,"title"))
    add(p("Cymbal Pets<br/>Design retrospective", "title"))
    add(p("Phase 3 report | CMPE 138 | Group 1 | December 8, 2026", "h"))
    add(p("<b>Timothy Fan, Leo Nguyen, Jonathan Ogunfunmi, Yashas Satheesh</b>"))
    add(p('<link href="https://github.com/cmd-teemo/CMPE138G1" color="#174f49">github.com/cmd-teemo/CMPE138G1</link>'))
    add(table(["Release", "Evidence boundary"],[
        ["phase-2-redo / 67f6393", "Team-selected corrected Phase 2 baseline. No tag named phase-2 exists."],
        ["phase-3 / 6d00842", "December 1 demo release. Preserve this tag."],
        ["phase-3-report", "Post-demo report, MCP agent and verified-evidence release. The existing phase-3 demo tag is preserved."],
    ],[145,379]))
    add(Spacer(1,10))
    add(p("Scope and findings", "h"))
    add(p("Parts A-F analyze the eight application tables from the corrected Phase 2 design. December 8 live metadata confirms that schema; experimental p3_* tables are separate. Historical November 25 workload jobs remain frozen evidence. New checks, the MCP/Vertex transcript, decomposition, concurrency and integrity experiments have their own SQL, job IDs and outputs."))
    add(table(["Application table", "Rows", "Logical bytes"],[[t["table"],f'{int(t["rows"]):,}',f'{int(t["logical_bytes"]):,}'] for t in schema],[250,115,159]))
    add(Spacer(1,9))
    add(p("Critical corrections: customer participation is optional (640,900 NULL order customer IDs); repeated fields prevent a blanket 1NF/BCNF claim; 25,535 inherited item references have no catalog product. The team confirmed unit price on December 8, so Q08/Q09 now multiply by quantity. Part G reports executed evidence, with limitations stated where the rubric and the experiment differ."))
    add(p("Before submission: confirm the diagram matches class notation and check Billing > Reports at least a day after the first successful Vertex run. The education billing link is verified; credit balance/charge attribution is not. Submission deadline: December 10, 2026, 11:59 PM Pacific.","small"))

    add(NextPageTemplate("diagram"));add(PageBreak())
    add(p("Part A. The schema actually built", "title"));add(ERDiagram(schema))
    add(p("Composite attributes: description_embedding and image_embedding each contain result {FLOAT64} and status STRING; image_ref/ref contain uri STRING, version STRING, authorizer STRING, details JSON. Metadata is a repeated (name STRING, value STRING) composite. Object metadata ref.uri is an alternate candidate key; both underlined pair IDs jointly identify a directed aggregate. All other attributes shown are scalar.","small"))
    add(p("Awkward places: purchased IDs/categories are relationships stored as independent arrays, not a dated purchase history. A line can lack a matching catalog product (25,535 cases); pair-anchor and pair-related lookups each miss 205 rows. Orders may have no customer. Images link through the URI column, not product_id; manuals are disconnected. store_id and supplier_id have no corresponding tables in this slice. Repeated embeddings/metadata resist a purely scalar ER drawing. Six base PKs and only two FKs are declared, all NOT ENFORCED; dashed links are not invented declarations.","small"))
    add(NextPageTemplate("portrait"))

    page("Part B. Dependencies from meaning")
    add(p("Let R(T) be exactly the attributes of table T in Part A, with single-valued STRUCT paths expanded for FD analysis. Braces denote sets. Each grouped right-hand side stands for one FD per attribute; this is a generating basis F, and F+ contains its trivial, augmented and transitive consequences. Keys refer to the intended valid relation, not an enforcement promise from BigQuery. Optional values remain explicit in SQL checks."))
    add(table(["Table / grain", "FD basis and domain meaning"],[
        ["customers / a customer", "customer_id -> R(customers). One assigned customer identifier denotes one customer record; names/city/state/loyalty can repeat across customers."],
        ["orders / an order", "order_id -> R(orders). One order identifier fixes its optional customer, store, date, type and payment method. NULL customer_id means no attributed customer in this source, not a broken FK."],
        ["order_items / a line", "order_item_id -> R(order_items). A line has one order, product ID, quantity and historical UNIT price. The same product can occupy several lines at different prices. Current product price does not determine historical unit price."],
        ["products / a catalog item", "product_id -> R(products). A product identifier fixes the current catalog values and imported nested assets. uri -> image_ref.uri and image_ref.uri -> uri express the chosen import invariant: both fields name the same image object, even when several products could reuse it."],
        ["product_images / current image object", "uri -> R(images); ref.uri -> uri; generation -> ref.version; ref.version -> generation. URI and ref.uri alias the same object. For pinned GCS metadata, version is the decimal string form of generation. The generation number is not assumed globally unique across objects."],
        ["product_manuals / current manual object", "The same object-metadata basis as images: uri -> R(manuals); ref.uri -> uri; generation <-> ref.version. URI keys apply to the current object snapshot; a version-history design would require a different identifier."],
        ["pc_product_pairs / directed pair", "{product_id, related_product_id} -> orders_purchased_together. The aggregation stores one count of distinct shared orders for each ordered pair. Reversing the IDs is a different row, even if the count is symmetric."],
        ["pc_customer_profiles / purchasing customer", "customer_id -> {purchased_product_ids, purchased_categories}. The GROUP BY produces one profile containing two distinct-value sets. It does not store purchase dates, quantities, prices, counts or product-to-category correspondence."],
    ],[145,379]))
    add(p("The URI equality is an explicit import rule, verified row by row, not a claim that a photo determines a product. It must be removed from F if the application later permits different values in those fields. The GCS generation/version meaning comes from ObjectRef documentation [1]. A data snapshot cannot establish that rule by uniqueness alone. No FD is assumed from city to state, subcategory to category, brand to category, supplier to brand, or current product price to historical line price."))

    page("Part B. Candidate keys by closure")
    add(p("Compute X+ by starting with X and repeatedly applying the basis on the previous page until no new attribute is added. No empty-determinant/constant FD is adopted, so the empty-set closure is empty. Physical constants such as the all-NULL subcategory are not eternal business rules."))
    add(table(["Table", "Closure, complete key set and minimality"],[
        ["customers", "Start with {customer_id}; apply customer_id -> R(customers), giving {customer_id}+ = R(customers). No other rule produces the identifier; every key contains it. Removing it leaves empty closure. Sole candidate key: {customer_id}."],
        ["orders", "Start with {order_id}; its FD adds every attribute, so {order_id}+ = R(orders). No other determinant produces order_id. Empty closure cannot recover it. Sole key: {order_id}. Optional customer IDs do not identify orders."],
        ["order_items", "Start with {order_item_id}; its FD adds all attributes, so {order_item_id}+ = R(order_items). No rule produces the line ID otherwise. Empty closure fails. Sole key: {order_item_id}; the live (order_id, product_id) counterexample rules out that tempting alternate key."],
        ["products", "{product_id}+ = R(products), by the product-key FD. {uri}+ = {uri, image_ref.uri}; {image_ref.uri}+ is the same two-attribute set and cannot reach product_id or price. Every key must contain product_id, and removing it fails. Sole key: {product_id}."],
        ["product_images", "{uri}+ = R(images). Starting with {ref.uri}, add uri, then all its dependents: {ref.uri}+ = R(images). Both singleton keys are minimal. {generation}+ = {generation, ref.version}; version has the same closure, missing uri. Every key needs uri or ref.uri. Complete keys: {uri}, {ref.uri}."],
        ["product_manuals", "{uri}+ = R(manuals). Starting with {ref.uri}, add uri and all its dependents: {ref.uri}+ = R(manuals). {generation}+ = {generation, ref.version}. Empty closure fails. Complete keys: {uri}, {ref.uri}."],
        ["pc_product_pairs", "Let p=product_id, r=related_product_id, n=count. {p,r}+={p,r,n}; {p}+={p}; {r}+={r}; neither singleton reaches n or the other ID. Both IDs must be in any key. Sole candidate key: {p,r}."],
        ["pc_customer_profiles", "{customer_id}+ = {customer_id, purchased_product_ids, purchased_categories} = R(profiles), by the profile FD. Arrays cannot derive the identifier under F. Empty closure fails. Sole key: {customer_id}."],
    ],[135,389]))
    add(p("These are all candidate keys relative to the stated semantic basis, not merely the declared primary keys. Snapshot uniqueness of generation, product name or image URI in products does not promote it to a candidate key. Anonymous orders also demonstrate why customer_id is neither a required order attribute nor an order key."))
    add(p("Observed key checks", "h"))
    add(p("The single design-check script reports zero duplicate groups and zero NULL rows for the eight chosen application keys and both ObjectRef URI alternate keys. All declarations remain unenforced. A key duplication would make identity ambiguous and can multiply joins; orders duplicate histories, line IDs double-count units/revenue, product IDs conflict on catalog values, object URIs conflict on metadata, and summary keys duplicate recommendations. Full output is in evidence/phase3-retrospective/constraints/results.json."))

    page("Part B. Checks and counterexamples")
    add(p("Every adopted non-key FD has a grouped distinct-Y check. NULL is encoded in a one-field STRUCT so COUNT(DISTINCT) does not silently ignore it. Each query groups by the real determinant; the report summarizes the group output rather than exposing customer records."))
    add(code("""-- Template instantiated for each X/Y below in sql/phase3/nonkey-fds.sql:
SELECT X, COUNT(DISTINCT TO_JSON_STRING(STRUCT(Y AS dependent))) AS ys
FROM cmpe138_project.TABLE
GROUP BY X;
-- A second aggregation reports COUNTIF(ys > 1), MAX(ys), and repeated-X groups."""))
    add(table(["Table: X -> Y", "X groups", "Violations", "Max Y"],[[r["dependency"],r["x_groups"],r["violating_groups"],r["max_distinct_y"]] for r in sorted(fds["rows"],key=lambda r:r["dependency"])],[326,67,67,64]))
    add(p(f"Live job: {fds['job_id']}; {fds['bytes_processed']:,} processed bytes, cache disabled. Every X is unique in this snapshot, so these passing results are weak observational support. The rule's meaning comes from the import contract/ObjectRef semantics. A separate equality audit found zero URI/version mismatches, including zero mismatches between ref.version and CAST(generation AS STRING).", "small"))
    add(p("Rules rejected by the data", "h"))
    rejected_rows=[r for r in rejected["rows"] if not r["candidate_fd"].startswith("product_images")]
    add(table(["Candidate dependency", "Groups", "Violating groups", "Action"],[[r["candidate_fd"],f'{r["determinant_groups"]:,}',f'{r["violating_groups"]:,}',
        "Reject; do not use for keys or decomposition"] for r in sorted(rejected_rows,key=lambda r:r["candidate_fd"])],[230,72,82,140]))
    add(p("Subcategory has one all-NULL group with four categories: the unconditional grouped-column rule fails, but there are no populated subcategories with which to test a taxonomy rule on known values. We do not adopt it. City names span up to 30 states. Among 4,291,030 (order_id, product_id) groups, 25,857 repeat and 19,386 have different unit prices (maximum three). Keep the line ID. SQL and outputs are in sql/phase3/fd-checks.sql and the fd evidence directory."))
    add(p("Participation is not a functional dependency", "h"))
    add(p("A separate live count found 640,900 NULL orders.customer_id values, zero NULL order_items.order_id values and zero NULL item product IDs. A nullable FK does not require a parent for NULL, so the orders-to-customers declaration can have zero orphans while many orders have no attributed customer. Q03 profiles exclude those orders. Pair counts use all orders and can still contain the missing product ID 122."))

    page("Part C. Highest normal form")
    add(p("Classical 1NF requires scalar values. BigQuery ARRAY/STRUCT storage is useful, but copying it does not prove relational 1NF or BCNF. The table below distinguishes the physical nested table from its scalar projection; JSON details are treated as opaque document values with no internal FD claims. Single-valued STRUCTs are expanded into paths for that projection."))
    add(table(["Table / candidate keys", "Non-superkey determinant", "Highest form and stopping point"],[
        ["customers / {customer_id}", "None in F", "BCNF. Atomic attributes and every adopted nontrivial determinant is the key. City -> state was refuted; no partial/transitive FD is invented."],
        ["orders / {order_id}", "None in F", "BCNF under the optional-customer model. One key determines the order; NULL customer IDs affect participation, not decomposition. No partial or transitive FD adopted."],
        ["order_items / {order_item_id}", "None in F", "BCNF. Historical price belongs to the line. Product ID and (order_id, product_id) do not determine it. No partial/transitive FD under F."],
        ["products / {product_id}", "uri <-> image_ref.uri in the scalar projection", "Physical table is below scalar 1NF: keyword and embedding arrays. Scalar projection is 2NF, not 3NF: product_id -> uri -> image_ref.uri is transitive to a non-prime attribute; URI is not a superkey. Single-attribute key excludes partial dependency."],
        ["product_images / {uri}, {ref.uri}", "generation <-> ref.version", "Physical table below scalar 1NF: metadata array. Flattened scalar core is 2NF, not 3NF/BCNF: uri -> generation -> ref.version; neither generation nor version is a semantic superkey, and they are non-prime attributes. No partial dependency on singleton candidate keys."],
        ["product_manuals / {uri}, {ref.uri}", "generation <-> ref.version", "Same structural classification as images even though all nine metadata arrays are empty today. Empty arrays do not remove the repeated-field domain. Scalar-core 2NF; same transitive violation."],
        ["pc_product_pairs / {product_id, related_product_id}", "None in F", "BCNF. Count depends on the whole directed pair; neither component determines it. Storing an aggregate does not itself violate BCNF."],
        ["pc_customer_profiles / {customer_id}", "None at the top level", "Below scalar 1NF: two independent arrays. A customer-key header alone is BCNF; scalar membership children require separate keys. Arrays store sets, not a history with dates or quantities."],
    ],[142,120,262]))
    add(p("Anomalies are concrete", "h"))
    add(p("The image core can be edited so generation and ref.version disagree; the duplicated URI aliases can diverge. Profiles and pair counts can become stale after order/category edits because they are stored summaries, not automatically maintained views. Their repair is a controlled refresh/rebuild plus validation. If the alias invariants are abandoned, remove those FDs and recompute the scalar-core classifications; the physical arrays still prevent the blanket scalar-1NF claim."))

    page("Part D. A decomposition, step by step")
    add(p("Position: keep the imported product_images structure for this application, with alias checks and controlled rebuilds. To test that decision, first normalize its repeated metadata, then remove the generation/version transitive dependency from the scalar core. These are experimental tables beside the original; the application still reads its original eight tables."))
    add(p("Step 1. Extract repeated metadata", "h"))
    add(p("For the scalar expansion of an image, write U=uri, P=metadata position, N=metadata name, W=metadata value; S={generation, content_type, size, md5_hash, updated, ref_uri, ref_version, ref_authorizer, ref_details}. The expanded relation is R(U,P,N,W,S), with identifier {U,P}. Its partial FD U -> S violates 2NF. Choose X={U}: X+={U} union S. Split into ImageCore(U,S) and ImageMetadata(U,P,N,W)."))
    add(p("The intersection is {U}, which determines ImageCore, so the shared-attributes test gives a lossless join for the scalar expansion. U -> S stays in the core, and {U,P} -> {N,W} stays in metadata: dependencies are preserved. Arrays with no entries need a retained core row and an empty array on reconstruction; an inner UNNEST alone would lose them. Ordinals retain duplicate entries and array order rather than assuming names are unique."))
    add(p("Step 2. Remove the transitive version alias", "h"))
    add(p("In the scalar core, choose X={generation}=G and V=ref_version. G+={G,V}; G is not a superkey because multiple object URIs may share a generation value. R1=ImageVersion(G,V). R2=ImageCore'(U,G,content_type,size,md5_hash,updated,ref_uri,ref_authorizer,ref_details)."))
    add(p("R1 intersection R2 = {G}; G -> R1, so this split is lossless. G -> V and V -> G remain in R1. URI <-> ref_uri and URI -> all remaining core attributes remain in R2; URI -> V follows through URI -> G -> V. Thus the listed FDs are dependency-preserving. R1 has candidate keys G and V; R2 has URI and ref_uri; ImageMetadata has {URI,position}. These scalar pieces are BCNF under the stated basis. This does not declare generation globally unique in Cloud Storage [1]."))
    add(code("""-- Executed tables; original product_images is unchanged:
p3_image_core(uri,generation,content_type,size,md5_hash,updated,
              ref_uri,ref_authorizer,ref_details)
p3_image_versions(generation,ref_version)
p3_image_metadata(uri,pos,name,value)
-- Core JOIN versions USING(generation), then LEFT JOIN grouped metadata.
-- Reconstruct ref as STRUCT and metadata as an ordered ARRAY."""))
    add(p("Losslessness conditions and limits", "h"))
    add(p("The build first asserts non-NULL generation/ref and matching aliases, satisfied by all 205 current images. The reconstruction preserves every original field and compares complete row multisets, not only COUNT(*). The successful proof returned 205 original rows, 205 reconstructed rows and zero differing row groups. A future unpinned/NULL ObjectRef version needs an explicit representation change; the current experiment fails its precondition instead of silently losing it."))

    page("Part D. Price and decision")
    before=[r for r in split if r["name"].startswith("q13_before")]
    after=[r for r in split if r["name"].startswith("q13_after")]
    add(p("What the Phase 2 workload pays", "h"))
    add(p("None of Q01-Q12 reads product_images or product_manuals. Therefore this proposed image split adds no joins and <b>0 processed bytes/day</b> to that historical workload. That is the pre-run Part D price; an image-metadata read would newly require a version join and a grouped metadata join. The original image table occupies 74,391 logical bytes in the Phase 2 inventory. No fictitious Q13 frequency is added to the daily total."))
    add(table(["Measured design probe", "Bytes / call", "Three elapsed times (ms)", "Median (ms)"],[
        ["Q13: original full metadata",f'{before[0]["bytes_processed"]:,}',", ".join(str(r["elapsed_ms"]) for r in before),median(r["elapsed_ms"] for r in before)],
        ["Q13: reconstructed split",f'{after[0]["bytes_processed"]:,}',", ".join(str(r["elapsed_ms"]) for r in after),median(r["elapsed_ms"] for r in after)],
    ],[183,94,153,94]))
    add(p("Q13 is an explicitly added design probe, not a Phase 2 workload statement: COUNT(*) plus the byte length of every serialized row forces a full-field read without exporting access-reference payloads. It is run three times per design with cache disabled. Both probes report 205 source rows totaling 125,308 serialized bytes. The predicted direction was more key/join work and no guaranteed latency benefit; observed scan growth is 23,412 bytes (31.47%). Existing workload scan impact remains zero."))
    add(p("The split stores 67,324 + 5,330 + 25,149 = 97,803 logical bytes versus 74,391 originally. Here every generation is distinct and every image has one metadata entry, so removing a duplicate value adds relation keys without meaningful compression. Keep the imported structure; rebuild it from the source and run the URI/version checks after any direct change. If editable image metadata becomes frequent, reassess its anomaly cost and update both aliases in one transaction."))
    add(p("What Phase 2 already bought us", "h"))
    add(table(["November 25 verified statement", "Before bytes -> after bytes", "Median ms before -> after"],[
        ["Q03 / customer 29858","95,138,341 -> 25,402,504","213 -> 342"],
        ["Q05 / product 102","69,084,712 -> 1,026,472","332 -> 175"],
    ],[190,183,151]))
    add(p("Profiles avoid repeatedly joining historical orders/items to find categories and purchased IDs. Pair summaries avoid the item self-join. Historical recurring work falls from 171,855,578,573 to 69,093,560,249 bytes/day including a 164,140,176-byte refresh (59.80%); frequencies are assumptions. Q03 got slower in the three-run sample despite scanning less: scan bytes do not determine scheduling, joins, UNNEST, sort or slot latency. Its larger remaining scan is not a demonstrated cause of the latency increase. These totals describe the exact historical SQL, including its old revenue interpretation."))

    page("Part E. Concurrent changes")
    add(p("Consider two staff members loading the same product and editing it concurrently: an unconditional UPDATE risks a <b>lost update</b>, because the later writer can overwrite a decision made from stale values. Our application uses <b>optimistic concurrency control</b>: a multi-statement transaction compares the loaded name, price and description using IS NOT DISTINCT FROM, updates only that expected version, and ASSERTs exactly one affected row. BigQuery provides ACID transactions with snapshot isolation; concurrent multi-statement transactions mutating the same table can conflict and one aborts. The application surfaces the abort and requires reload/review, rather than blindly retrying a stale edit. If the second transaction starts after the first commits, the expected-value predicate fails and the assertion rolls it back. This prevents this stale-edit lost update but does not establish serializability for arbitrary business invariants; an ABA change can also escape value-token detection. BigQuery's standalone mutating-DML queue (up to two running, twenty pending, and conflict retries) is distinct from explicit-transaction conflict behavior [2,3]."))
    add(p("Scope of the protection", "h"))
    add(p("The token covers the three fields the interface edits. It does not include other catalog fields, a monotonic version number, or automatic summary refresh. A future multi-user application should add a revision token and validate any cross-row invariant in an appropriate atomic operation. The second supported proposal change deletes order items and their order in one transaction; the two DELETEs are one user change. Neither change makes BigQuery enforce declared PK/FKs."))
    add(p("Verified unit-price correction since the baseline", "h"))
    add(p("On December 8 the team confirmed that order_items.price is the historical unit price. Current Q08/Q09A/Q09B therefore use SUM(quantity * price), not SUM(price). Repeated (order,product) lines with different prices are preserved. Catalog price is not substituted. Q03/Q05 SQL is unchanged, so its frozen byte/latency comparison remains applicable. The full historical daily total above is not relabeled as a newly benchmarked workload."))
    rows=[]
    for key in ("q08","q09a","q09b"):
        samples=[r for r in revenue if r["name"].startswith("unit_price_"+key+"_")]
        rows.append([key.upper(),f'{samples[0]["bytes_processed"]:,}',", ".join(str(r["elapsed_ms"]) for r in samples),median(r["elapsed_ms"] for r in samples)])
    add(table(["Corrected query", "Processed bytes", "Three elapsed times (ms)", "Median (ms)"],rows,[115,120,195,94]))
    add(p("For Q08, adding quantity raises scan bytes from 69,075,616 to 103,611,496; Q09 already read quantity, so its byte totals are unchanged. Q08 returns Food 249,790,645.41, Accessories 197,895,430.37, Health &amp; Wellness 140,336,360.98 and Toys 50,415,389.44 (display rounded to two decimals). These retain the source FLOAT64 values and the existing inner join, which excludes lines whose product is absent. They are category totals over the available catalog match, not a complete source-ledger reconciliation."))
    add(p("Reproduction", "h"))
    add(code("""python3 -m experiments.retrospective revenue --project elated-lotus-508716-v7
python3 -m unittest discover -v
# New evidence: evidence/phase3-retrospective/revenue/results.json
# Immutable older SQL: evidence/live-benchmark/verification-manifest.json"""))

    page("Part F. Team and tools")
    add(SystemDiagram())
    add(p("REST queries/results use the selected Cloud project. The MCP server executes team SQL; Vertex receives the visible tool result. The review box is a responsibility, not a deployed service.","small"))
    add(p("Named responsibilities", "h"))
    add(p("Timothy Fan: source selection, seed/reset and integrity checks. Jonathan Ogunfunmi: workload queries and workload interpretation. Leo Nguyen: Part C measurements, application, integration, report assembly and MCP/Vertex agent. Yashas Satheesh: design and concurrency review responsibility. Names on boxes identify these responsibilities."))
    add(p("AI disclosure", "h"))
    disclosure=(ROOT/"docs/AI_DISCLOSURE.txt").read_text().strip()
    add(p(escape(disclosure)+" For the December 8 retrospective, OpenAI Codex also helped inspect the rubric/repository, draft dependency/normalization reasoning, implement the fixed-query MCP server and Vertex host, execute bounded verification, and generate this report. The demonstrated Gemini 3.8 Flash agent chose a tool and summarized public catalog rows through Vertex AI; it did not generate SQL. The historical disclosure is retained for team review, and members remain responsible for the claims and code."))
    add(p("Evidence boundaries and release", "h"))
    add(p("BigQuery data/jobs run in elated-lotus-508716-v7; source files, application, MCP and host run on the laptop. Vertex runs in the same project at the global model endpoint; BigQuery remains US. ADC tokens stay in memory. No credentials are committed. The report/agent release is phase-3-report; the phase-3 demo tag is preserved. No Canvas upload/message has been sent."))
    add(p("Verification: 42 automated tests pass, including the real stdio handshake/rejection boundary, parameter binding, byte-cap rejection, product-ID grounding guard, unit-price semantics and local HTTP routes. Cloud outputs are stored separately from fixtures. Part G pages state predictions and observed results; test fixtures are not presented as Vertex evidence.","small"))

    page("Part G1. AI agent through MCP")
    add(p("Expected before execution: the model should select an allowlisted team query and bind its arguments, with no model-authored SQL. A catalog lookup was expected to scan about 75 kB. No recommendation-quality or latency improvement was assumed. The written pre-run plan is experiments/PLAN.md."))
    add(p("Design and actual transcript", "h"))
    add(p("The host negotiates MCP 2025-11-25 over stdio. Fixed tools: recommend_from_history (Q03-after), frequently_bought_together (Q05-after), catalog_by_budget (Q02). Exact arguments are validated and bound, a dry run precedes execution, a 100,000,000-byte cap applies, cache is disabled, and at most five rows return. No tool accepts SQL or writes data. Gemini 3.8 Flash runs through Vertex AI in the dataset project using ADC [4-7]."))
    add(p("<b>User (verbatim):</b> "+escape(agent["question"])))
    add(code('MODEL -> MCP tools/call: catalog_by_budget({"category":"Toys","budget":50})\nTOOL -> Q02: 75,421 estimated/processed bytes; returned rows below.'))
    payload=agent["tool_result"]["structuredContent"]
    add(table(["Returned product", "ID", "Price", "Rating"],[[r["product_name"],r["product_id"],f'${r["price"]:.2f}',r["average_rating"]] for r in payload["rows"]],[335,53,68,68]))
    add(p("<b>Model (verbatim):</b> "+escape(agent["answer"]["answer"]),"small"))
    usage=[t["response"].get("usageMetadata",{}) for t in agent["model_turns"]]
    add(p(f"Observed: tool/parameter selection 1/1 tested prompt; structured product-ID grounding 5/5; two model turns, {sum(u.get('promptTokenCount',0) for u in usage):,} input tokens and {sum(u.get('candidatesTokenCount',0) for u in usage):,} output tokens. End-to-end time {agent['elapsed_ms']:,} ms; model requests {', '.join(str(t['elapsed_ms']) for t in agent['model_turns'])} ms; BigQuery {payload['elapsed_ms']} ms, {payload['bytes_billed']:,} billed bytes. These are one observation, not p95 latency or general routing accuracy. The full model/tool transcript and SQL hash are in agent/catalog.json; BigQuery job {payload['job_id']}."))
    add(PageBreak())  # Keep the Q05 transcript and its table together on G1's second page.
    add(p("Second live transcript: Q05 co-purchase", "h"))
    cp=copurchase["tool_result"]["structuredContent"]
    cp_usage=[t["response"].get("usageMetadata",{}) for t in copurchase["model_turns"]]
    cp_ids=copurchase["grounding_check"]["returned_ids"]
    add(p("Recorded through the webapp's Agent chat with no earlier turns as context; expected Q05 to scan about 1.03 MB (experiments/PLAN.md). <b>User (verbatim):</b> "+escape(copurchase["question"])))
    add(code(f'MODEL -> MCP tools/call: frequently_bought_together({json.dumps(copurchase["selected_tool"]["args"],separators=(",",":"))})\nTOOL -> Q05-after: {cp["estimate_bytes"]:,} estimated / {cp["bytes_processed"]:,} processed bytes; top 5 of {cp["total_rows"]} rows below.'))
    add(table(["Returned product", "ID", "Category", "Orders together"],[[r["product_name"],r["product_id"],r["category"],f'{r["orders_purchased_together"]:,}'] for r in cp["rows"]],[250,45,120,109]))
    add(p("<b>Model (verbatim):</b> "+escape(copurchase["answer"]["answer"]),"small"))
    add(p(f"Observed: tool/parameter selection 1/1; structured product-ID grounding {len(cp_ids)}/{len(cp['rows'])}; two model turns, {sum(u.get('promptTokenCount',0) for u in cp_usage):,} input tokens and {sum(u.get('candidatesTokenCount',0) for u in cp_usage):,} output tokens. End-to-end time {copurchase['elapsed_ms']:,} ms; model requests {', '.join(str(t['elapsed_ms']) for t in copurchase['model_turns'])} ms; BigQuery {cp['elapsed_ms']} ms, {cp['bytes_billed']:,} billed bytes, cache off. One observation. Transcript: evidence/phase3-webapp-agent/copurchase.json (SHA-256 in that folder's manifest.json); BigQuery job {cp['job_id']}."))
    add(p("Limits and pending evidence", "h"))
    add(p("Across both prompts the model chose the intended tool with the intended arguments 2/2 and every structured product ID was grounded. The guard validates structured IDs; prose still needs review. Source names/descriptions can conflict. recommend_from_history (Q03) has local tests only; no customer-history payload was sent to the model. Billing Account for Education is verified; the user identified a $50 credit, but balance and next-day attribution remain unverified. First success: December 8, 7:29 PM Pacific. Check Billing > Reports after December 9, 7:29 PM; stop if usage is not covered."))
    add(code("""gcloud auth application-default login
python3 -m agent --project elated-lotus-508716-v7 --question 'Find Toys below 50 dollars.'
# Full instructions and saved-transcript option: agent/README.md"""))

    page("Part G2. Build and measure the split")
    add(p("Expected: complete-row reconstruction with zero differences; no impact on the existing Q01-Q12 workload because it never reads images; more key/join work for the added full-metadata probe, with no promised latency benefit. The exact prediction, preconditions and expected 205 rows were saved in split/prediction.json before this run."))
    add(table(["Executed table", "Rows", "Logical bytes"],[[r["table"],r["rows"],f'{r["logical_bytes"]:,}'] for r in sizes],[320,80,124]))
    add(p("One full-row multiset proof", "h"))
    add(code("""WITH reconstructed AS ( /* sql/phase3/reconstruct-images.sql */ ),
a AS (SELECT TO_JSON_STRING(t) row_json, COUNT(*) n
      FROM cmpe138_project.product_images t GROUP BY row_json),
b AS (SELECT TO_JSON_STRING(t) row_json, COUNT(*) n
      FROM reconstructed t GROUP BY row_json)
SELECT (SELECT SUM(n) FROM a) original_rows,
       (SELECT SUM(n) FROM b) reconstructed_rows,
       COUNTIF(IFNULL(a.n,0)!=IFNULL(b.n,0)) differing_row_groups
FROM a FULL OUTER JOIN b USING(row_json);
-- Output: 205 | 205 | 0"""))
    proof=next(r for r in split if r["name"]=="image_multiset_proof")
    add(p(f"Proof job: {proof['job_id']}. All original fields, metadata positions and ref components are compared; identical row counts alone would be insufficient. Null/ref preconditions passed. None of the application's tables was replaced.","small"))
    add(table(["Uncached run", "Original bytes / ms", "Split bytes / ms"],[[i+1,f'{before[i]["bytes_processed"]:,} / {before[i]["elapsed_ms"]}',f'{after[i]["bytes_processed"]:,} / {after[i]["elapsed_ms"]}'] for i in range(3)]+[["Median",f'74,391 / {median(r["elapsed_ms"] for r in before)}',f'97,803 / {median(r["elapsed_ms"] for r in after)}']],[120,202,202]))
    add(p("The 0-byte historical-workload price holds. The added probe confirms the predicted overhead direction, not a numerically predicted timing: 31.47% more scan bytes and median 279 -> 581 ms. This is not a claim that a Phase 2 workload query gained or lost a join. The rubric's affected-workload comparison is vacuous for this table; Q13 is disclosed as an extension and the grader may require a different case for full G2 credit."))
    add(code("""python3 -m experiments.retrospective split --project elated-lotus-508716-v7
# Code: sql/phase3/split-images.sql, reconstruct-images.sql
# Outputs: split/results.json, prediction.json, table-sizes.json"""))

    page("Part G3. Execute the concurrency case")
    add(p("Expected: one of two edits using the same loaded values commits; the other gets a table-write conflict or fails the stale-value assertion. There should be no silent lost update. Restore the exact original fields afterward. This prediction was written before execution in experiments/PLAN.md."))
    add(p("Actual operation", "h"))
    add(p("Two ADC clients, with credentials warmed in memory, wait on a Python threading barrier and submit the application's exact update-product.sql against product 102. Both append [G3] to the same original name without changing price or description. Local submission times differ by 0.14 ms; BigQuery's returned conflict explicitly demonstrates overlapping writes, rather than assuming a barrier proves overlap."))
    add(table(["Session", "Full BigQuery parent job ID", "Observed result"],[[s["session"],s["job_id"],"Committed; returned product 102 with [G3] suffix" if s["status"]=="committed" else "Aborted: concurrent update against products"] for s in conc["sessions"]],[58,300,166]))
    add(code("""Before: product_id=102, name='Ocean Bites Hairball Remedy', price=8.99
After:  product_id=102, name='Ocean Bites Hairball Remedy [G3]', price=8.99
        description unchanged; exactly one guarded update committed
Serial stale follow-up: 'Product changed since loading; reload and review'
Reset:  original name, price and complete description restored
        reset_matches_original = true"""))
    add(p("The committed query processed 3,772,466 bytes and took 4,510 ms. The other session returned BigQuery's concurrent-update error, matching the explicit-transaction expectation [2,3]. After the winner committed, resubmitting the same original expected values failed the application's assertion; this is the serial stale-input comparison. One successful update followed by a rejected stale update produces the same final row. This test does not prove serializable behavior for other operations or cover ABA/revision-token weaknesses."))
    add(p("Reset verification: the restore transaction and a fresh SELECT returned an exact match to the original product fields. The reset job was cmpe138_4f07e601795a413e9462a511476e2202; the fresh verification job was cmpe138_4c8fc94b7cb8402383c0524df70b7c4a. Full before/after descriptions, both returns/errors and local timestamps are in concurrency/concurrency.json. Tokens are absent.","small"))
    add(code("""python3 -m experiments.retrospective concurrency --project elated-lotus-508716-v7
# Do not run while another person edits product 102 or resets the dataset.
# Script restores with a guarded transaction, then checks the exact original row."""))

    page("Part G4. Map the ER diagram to tables")
    add(p("Expected before running: scalar entities map directly; each repeated attribute needs a child relation, increasing table/join count. The mapping program ran and produced <b>15 relations from eight entities</b>, with unique relation names, valid key columns and child-parent references checked. This is the ER-to-relational mapping exercise; it does not claim 15 newly populated Cloud tables."))
    add(p("Steps applied", "h"))
    add(p("1. Strong entity -> relation with its identifier. 2. For 1:N, place the parent identifier in the N-side relation; nullable participation remains nullable. 3. A directed pair has two product roles and a joint key. 4. Expand composite attributes into scalar paths. 5. Map each repeated attribute to a parent-key child relation. Preserve actual array order/duplicates by adding a position identifier (an explicit extension to the usual unordered multivalued-attribute mapping). Nullable STRUCTs also get a presence bit. JSON details remain opaque."))
    add(table(["Actual table", "Mapping result beside it", "Workload decision"],[
        ["customers", "map_customers: same six attributes; PK customer_id", "Keep current scalar table; Q01/Q03 customer lookup needs no new join."],
        ["orders", "map_orders: same six attributes; PK order_id; nullable customer reference", "Keep. Optional customer must not become mandatory; attributed history intentionally excludes NULL."],
        ["order_items", "map_order_items: same five attributes; PK order_item_id; order/product references", "Keep. Preserve multi-line product occurrences and historical unit price; retain/report missing product references."],
        ["products", "map_products: scalar fields + flattened embedding statuses/image_ref + 3 presence bits; three children for search_keywords, description_embedding.result, image_embedding.result. Child PKs (product_id,position).", "Keep nested assets. Current recommendations project catalog scalars and do not need vector/keyword joins. A future scalar-only use may prefer the mapping."],
        ["product_images", "map_product_images: flattened ref + presence bit; map_product_images_metadata(uri,position,name,value).", "Keep imported table. Mapping fixes repetition, but generation/version FD still needs the separate Part D split. Metadata reads add joins."],
        ["product_manuals", "map_product_manuals + map_product_manuals_metadata with the same keys/shapes as images.", "Keep. No current workload reads manuals. Empty metadata today does not eliminate the child relation's domain."],
        ["pc_product_pairs", "map_pc_product_pairs: unchanged three attributes; PK (product_id,related_product_id).", "Keep stored aggregate for Q05. Two product-role references remain logical; orphan 122 is not silently declared valid."],
        ["pc_customer_profiles", "map_pc_customer_profiles(customer_id); separate purchased_product_ids and purchased_categories children, each with customer_id,position,value.", "Keep arrays for Q03 membership reads; mapping needs extra joins. It cannot recreate dates, counts or pair correspondence that the summary never stored."],
    ],[108,247,169]))
    add(p("All column types, full generated child names, keys, mapping steps and differences are in mapping/mapping.json. The seven children are three product arrays, two object metadata arrays and two profile arrays. No store/supplier or product-to-manual table is invented. Source FK declarations and nullable participation are not automatic enforcement. This mapping preserves representation; it is not by itself a BCNF proof.","small"))
    add(code("python3 -m experiments.retrospective mapping --project elated-lotus-508716-v7"))

    page("Part G5. Check unenforced constraints")
    add(p("Expected: all valid declared relationships and application keys pass, inherited product orphans remain visible, and one controlled duplicate is caught. sql/phase3/check-design.sql is one executable statement covering eight logical keys, both ObjectRef URI alternate keys, all eight modeled reference paths, six non-key FDs and the object alias invariants. No customer PII is saved."))
    add(p("Execution and deliberate bad change", "h"))
    add(code("""-- Build an isolated product copy WITHOUT declared keys:
CREATE OR REPLACE TABLE cmpe138_project.p3_check_products AS
SELECT * FROM cmpe138_project.products;
-- One bad direct statement; all other application tables stay unchanged:
INSERT INTO cmpe138_project.p3_check_products
SELECT * FROM cmpe138_project.products WHERE product_id=102;
-- Run the same complete check script with the product reference redirected
-- to this copy. Reset the copy from products, then rerun the checks."""))
    check_records={r["name"]:r for r in checks}
    add(table(["Check", "Application", "Bad copy", "Reset copy"],[
        ["product key duplicate groups",0,1,0],
        ["Other chosen/alternate key duplicates or NULLs",0,0,0],
        ["Declared FK orphan rows (each)",0,0,0],
        ["Items -> products orphan rows",25535,25535,25535],
        ["Pair anchor -> products orphan rows",205,205,205],
        ["Pair related -> products orphan rows",205,205,205],
        ["Remaining modeled reference orphans",0,0,0],
        ["Six non-key FD violating groups (each)",0,0,0],
    ],[299,75,75,75]))
    for label,name in [("Application","checks_application"),("Bad copy","checks_bad_fixture"),("Reset copy","checks_reset_fixture")]:
        add(p(f"{label}: {check_records[name]['job_id']} ({len(check_records[name]['rows'])} output checks)","small"))
    add(p("Both valid declared FKs pass. The missing catalog product is retained and its FK remains undeclared. NULL customer IDs are allowed, so they are not counted as dangling references. The duplicate is tested in an isolated copy to avoid lying to the optimizer about the application's declared key; this is a controlled fixture, not a claim that the production table was corrupted. A fresh application check and the restored-copy check agree on all pre-existing issues."))
    add(code("""python3 -m experiments.retrospective constraints --project elated-lotus-508716-v7
# The isolated copy is reset even if the deliberate-bad-case assertion fails.
# Output: evidence/phase3-retrospective/constraints/results.json"""))

    page("References and remaining review")
    refs=[
        ("1","ObjectRef schema: URI and version/generation semantics","https://docs.cloud.google.com/bigquery/docs/work-with-objectref"),
        ("2","BigQuery concurrent DML: standalone queues versus explicit transactions","https://docs.cloud.google.com/bigquery/docs/data-manipulation-language#concurrent_jobs"),
        ("3","BigQuery transactions: snapshot isolation and conflict/rollback behavior","https://docs.cloud.google.com/bigquery/docs/transactions"),
        ("4","MCP 2025-11-25 lifecycle and capability negotiation","https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle"),
        ("5","MCP tools/list, tools/call and result schemas","https://modelcontextprotocol.io/specification/2025-11-25/server/tools"),
        ("6","Vertex model lifecycle and supported model IDs","https://docs.cloud.google.com/gemini/platform/models/model-versions"),
        ("7","Vertex Gemini function calling","https://docs.cloud.google.com/gemini/platform/models/tools/function-calling"),
        ("8","BigQuery unenforced primary/foreign keys","https://docs.cloud.google.com/bigquery/docs/primary-foreign-keys"),
    ]
    for n,label,url in refs:
        add(p(f'[{n}] <link href="{url}" color="#174f49">{escape(label)}</link>. Accessed December 8, 2026.',"small"))
    add(p("Repository evidence map", "h"))
    add(p("The November 25 42-job manifest/CSV is under evidence/live-benchmark. The new schema, FD/participation checks, three-run unit-price measurements, split/proof, simultaneous writes, key-check fixture, mapping output and ADC/Vertex transcript are under evidence/phase3-retrospective. experiments/PLAN.md and split/prediction.json record expectations. Scripts are in experiments/, SQL in sql/phase3/, and agent code in agent/. PDF content is generated from those saved inputs and never submits a Cloud job."))
    add(p("Still required before calling this submitted", "h"))
    add(p("Use phase-3-report for the report, agent and extra-credit evidence, and phase-3 for the preserved demo release. Confirm the ER symbols against the November 24 class material (the exact class slides were not supplied); this report uses Chen rectangles, attribute ovals and relationship diamonds with min..max/double-line participation. Review the adopted URI import invariant and final AI paragraph as a team. Verify education-credit attribution in Billing > Reports after December 9, 7:29 PM Pacific. The report does not claim those review/billing steps are complete or that optional points are guaranteed; G2's added probe is explicitly not a historical workload query."))
    add(p("Design metrics where team input would help", "h"))
    add(table(["Input needed", "Metric / useful next measurement"],[
        ["Label 10-20 representative questions with the expected tool and arguments.","Routing accuracy and argument accuracy; the current live sample is 1/1, insufficient for a reliability claim."],
        ["Judge the relevance of the five returned products per test customer/question.","Precision@5 or another agreed relevance measure. Product-ID grounding does not establish useful recommendations."],
        ["Set a response-time target, expected concurrent users and query/model budget per request.","Collect enough independent runs for p50/p95 latency, failure rate, tokens/request and Cloud cost/request. One agent run cannot supply p95."],
        ["Choose how stale recommendations may be after an order/category edit.","Refresh interval, measured refresh cost and freshness lag; compare daily rebuild with a requested SLA."],
    ],[258,266]))
    add(p("No additional private credentials or API key is needed. The remaining billing step needs the education account's credit/charge view, not a credential export.","small"))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    doc=BaseDocTemplate(str(OUT),pagesize=letter,leftMargin=44,rightMargin=44,
                        topMargin=46,bottomMargin=44,title="Cymbal Pets - Phase 3 design retrospective",
                        author="Timothy Fan, Leo Nguyen, Jonathan Ogunfunmi, Yashas Satheesh")
    for name,size in [("portrait",letter),("diagram",landscape(A3))]:
        w,h=size
        doc.addPageTemplates(PageTemplate(id=name,pagesize=size,onPage=footer,
            frames=[Frame(44,44,w-88,h-92,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)]))
    # Export editable text from the exact flowables before build consumes the list.
    from .part_c import write_editable_section
    write_editable_section(story,ROOT/"docs/PHASE3_REPORT.md")
    doc.build(story)
    shutil.copyfile(OUT,OUT.with_name("CMPE138-Phase3-Technical-Report.pdf"))
    print(OUT)


if __name__=="__main__":
    build()
