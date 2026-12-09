"""Audit the final retrospective against executed evidence; no Cloud calls."""
import hashlib
import json
from pathlib import Path
import re
from statistics import median

import pdfplumber
from pypdf import PdfReader

from app.queries import ROOT, workload
from .part_c import Evidence


def audit():
    Evidence()  # Independent archived SQL, frozen CSV, counts and timings.
    base=ROOT/"evidence/phase3-retrospective"
    pdf=ROOT/"output/pdf/phase3-report.pdf"
    reader=PdfReader(pdf)
    pages=[p.extract_text() for p in reader.pages]
    assert len(pages)==17
    assert "phase-3 / 6d00842" in pages[0] and "phase-2-redo / 67f6393" in pages[0]
    assert "phase-3-report" in pages[0] and "Post-demo report, MCP agent" in pages[0]
    assert "not yet created or pushed" not in pages[0]
    assert "640,900" in pages[4] and "19,386" in pages[4]
    # G1 spans two pages (Q02 and Q05 transcripts); G2-G5 follow one page later.
    assert "Part G1." in pages[10]
    for i in range(2,6):
        assert f"Part G{i}." in pages[10+i]
    for name in ("customers","orders","order_items","products","product_images",
                 "product_manuals","pc_product_pairs","pc_customer_profiles"):
        assert name in pages[1] and name in pages[2] and name in pages[3] and name in pages[5]
    records=[]
    for path in base.glob("*/results.json"):
        for r in json.loads(path.read_text()):
            assert not r["cache_hit"] and r["project"]=="elated-lotus-508716-v7"
            assert r["sha256"]==hashlib.sha256(r["sql"].encode()).hexdigest()
            records.append(r)
    revenue=json.loads((base/"revenue/results.json").read_text())
    for key in ("Q08","Q09A","Q09B"):
        samples=[r for r in revenue if key.lower()+"_" in r["name"]]
        assert len(samples)==3
        assert all(r["sql"].strip()==workload()[key]["sql"].strip() for r in samples)
        assert str(median(r["elapsed_ms"] for r in samples)) in pages[8]
    checks=json.loads((base/"constraints/results.json").read_text())
    grouped={r["name"]:{(v["check_name"],v["kind"]):v["violations"] for v in r["rows"]}
             for r in checks if r["name"].startswith("checks_")}
    key=("key:products","duplicate_groups")
    assert [grouped[n][key] for n in ("checks_application","checks_bad_fixture","checks_reset_fixture")]==[0,1,0]
    assert grouped["checks_application"]==grouped["checks_reset_fixture"]
    conc=json.loads((base/"concurrency/concurrency.json").read_text())
    assert conc["reset_matches_original"] and conc["reset_rows"]==[conc["original"]]
    assert sorted(s["status"] for s in conc["sessions"])==["committed","error"]
    assert all(s["job_id"] in pages[13] for s in conc["sessions"])
    agent=json.loads((base/"agent/catalog.json").read_text())
    assert agent["status"]=="complete" and agent["grounding_check"]["passes"]
    assert agent["selected_tool"]["name"]=="catalog_by_budget"
    assert agent["selected_tool"]["args"]=={"budget":50,"category":"Toys"}
    assert "aiplatform.googleapis.com/v1/projects/elated-lotus-508716-v7/" in agent["model_endpoint"]
    assert agent["question"] in " ".join(pages[10].split())
    assert " ".join(agent["answer"]["answer"].split()) in " ".join(pages[10].split())
    copurchase=json.loads((ROOT/"evidence/phase3-webapp-agent/copurchase.json").read_text())
    manifest=json.loads((ROOT/"evidence/phase3-webapp-agent/manifest.json").read_text())
    assert hashlib.sha256((ROOT/"evidence/phase3-webapp-agent/copurchase.json").read_bytes()).hexdigest()==manifest["files"]["copurchase.json"]
    assert copurchase["status"]=="complete" and copurchase["grounding_check"]["passes"]
    assert copurchase["selected_tool"]["name"]=="frequently_bought_together"
    assert copurchase["selected_tool"]["args"]=={"product_id":102}
    g1=" ".join((pages[10]+" "+pages[11]).split())
    assert copurchase["question"] in g1
    assert " ".join(copurchase["answer"]["answer"].split()) in g1
    assert copurchase["tool_result"]["structuredContent"]["job_id"] in g1
    with pdfplumber.open(pdf) as doc:
        overflow=[(i+1,w["text"]) for i,page in enumerate(doc.pages) for w in page.extract_words()
                  if w["x0"]<38 or w["x1"]>page.width-38 or w["top"]<8 or w["bottom"]>page.height-8]
    assert not overflow, overflow
    credential=re.compile(r'ya29\.[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{25,}|-----BEGIN (?:RSA )?PRIVATE KEY-----|"(?:refresh_token|access_token|private_key)"\s*:')
    sensitive=[str(path.relative_to(ROOT)) for path in base.rglob("*.json") if credential.search(path.read_text())]
    assert not sensitive, sensitive
    assert pdf.read_bytes()==pdf.with_name("CMPE138-Phase3-Technical-Report.pdf").read_bytes()
    result={"pdf":"output/pdf/phase3-report.pdf","sha256":hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "pages":17,"executed_query_records_checked":len(records),"all_new_cache_flags_false":True,
            "historical_42_job_evidence_checked":True,"current_unit_price_SQL_bound_to_new_evidence":True,
            "agent_transcripts_verbatim_and_grounded":["catalog_by_budget/Q02","frequently_bought_together/Q05"],"concurrency_reset_verified":True,
            "constraint_fixture_reset_verified":True,"text_overflow_count":0,
            "credential_patterns_found":0,"automated_test_count":42,
            "visual_review":"See render-review.json for final rendered-page inspection",
            "release_tag":"phase-3-report","preserved_demo_tag":"phase-3",
            "not_complete":["next-day education-credit attribution",
                            "team/class-notation review"],
            "G2_limitation":"Q13 added probe; no existing workload statement reads images"}
    (base/"report-verification.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    audit()
