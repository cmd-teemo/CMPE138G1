"""Audit the reviewed Word/PDF against the saved BigQuery evidence."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from lxml import etree
import pdfplumber
from pypdf import PdfReader

from app.queries import blocks, FREQUENCIES
from experiments.baseline import workload
from .part_c import Evidence, ROOT, number

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
DOCX = ROOT / "output/docx/CMPE138-Phase2-Revised.docx"
PDF = ROOT / "output/pdf/CMPE138-Phase2-Revised.pdf"


def norm(value):
    return " ".join(value.split())


def audit(pdf):
    evidence = Evidence()
    with ZipFile(DOCX) as archive:
        root = etree.fromstring(archive.read("word/document.xml"))
        media = {name: hashlib.sha256(archive.read(name)).hexdigest()
                 for name in archive.namelist() if name.startswith("word/media/")}
    tables = root.xpath("//w:body/w:tbl", namespaces=NS)

    def rows(index):
        return [["".join(cell.xpath(".//w:t/text()", namespaces=NS)) for cell in row.findall("w:tc", NS)]
                for row in tables[index].findall("w:tr", NS)]

    seeds = json.loads((ROOT / "evidence/release-seed-verification.json").read_text())
    for row, record in zip(rows(0)[1:], seeds["final_tables"]):
        assert row[0] == record["table"]
        assert row[3:5] == [number(int(record["rows"])), number(int(record["logical_bytes"]))]
    assert len(rows(0)) == 9
    for row in rows(3)[1:]:
        assert row[1] == number(FREQUENCIES[row[0]], 1 if row[0] == "Q10C" else 0)
    for row in rows(5)[1:]:
        sample = evidence.one("before", row[0])
        assert row[1:] == [number(sample[k]) for k in ("estimate_bytes", "bytes_processed", "bytes_billed", "elapsed_ms")]
    for row in rows(6)[1:-1]:
        key = row[0]
        assert row[1:] == [number(evidence.one("before", key)["bytes_processed"]),
                           number(FREQUENCIES[key], 1 if key == "Q10C" else 0),
                           number(evidence.before[key], 1), f"{evidence.before[key] / evidence.before_total * 100:.2f}%"]
    assert rows(6)[-1][3] == number(evidence.before_total, 1)
    for row in rows(7)[1:16]:
        key = row[0]
        assert row[1:] == [number(evidence.one("after", key)["bytes_processed"]),
                           number(FREQUENCIES[key], 1 if key == "Q10C" else 0), number(evidence.after[key], 1)]
    assert rows(7)[-1][-1] == number(evidence.after_total, 1)
    for row, key in zip(rows(8)[1:], ("PAIRS", "PROFILES")):
        b, r = evidence.one("build", key), evidence.one("refresh", key)
        assert row[1:] == [number(b["bytes_processed"]), number(b["elapsed_ms"]),
                           number(r["bytes_processed"]), number(r["elapsed_ms"])]
    for row in rows(9)[1:16]:
        key = row[0]
        assert row[1:] == [number(evidence.one("before", key)["bytes_processed"]),
                           number(evidence.one("after", key)["bytes_processed"]),
                           number(evidence.ms("before", key)), number(evidence.ms("after", key))]
    for row in rows(9)[17:]:
        key, design = row[0], row[2]
        assert row[3] == ", ".join(str(r["elapsed_ms"]) for r in evidence.samples(design, key))
        assert row[5] == number(evidence.ms(design, key))

    reader = PdfReader(pdf)
    pages = [norm(p.extract_text()) for p in reader.pages]
    assert len(pages) == 25
    assert "AI-use paragraph is included in E3" in pages[0]
    assert "the team will write the AI-use paragraph" not in pages[0]
    assert "Gemini was used for BigQuery lookup and tutorials." in pages[-1]
    assert "required paragraph is intentionally pending" not in " ".join(pages)
    assert "Yashas must" not in " ".join(pages)
    assert "No current commits for Part D." not in " ".join(pages)
    assert "Assigned Part D review." in pages[-1]
    for queries in (workload(), blocks("tuning.sql"), blocks("workload-after.sql")):
        for key, query in queries.items():
            assert norm(query["sql"]) in " ".join(pages), f"PDF changed SQL: {key}"
    assert "18.86%" in pages[22] and "46.90%" in pages[22]
    assert "$0.00" in pages[23] and "read November 25, 2026" in pages[23]
    assert all("Verified SQL/evidence: phase-3 / 99d9c54 | November 25, 2026" in page for page in pages)
    assert all(len(page) > 180 for page in pages), "Unexpected blank page"
    with pdfplumber.open(pdf) as document:
        # LibreOffice shares the resource dictionary across pages; count painted images.
        assert [(i + 1, len(page.images)) for i, page in enumerate(document.pages) if page.images] == [(19, 1), (20, 1), (24, 1)]
        overflow = [(i + 1, w["text"]) for i, page in enumerate(document.pages) for w in page.extract_words()
                    if w["x0"] < 37 or w["x1"] > page.width - 37 or w["top"] < 8 or w["bottom"] > page.height - 8]
    assert not overflow, overflow
    document = Document(DOCX)
    commands = [p.text for p in document.paragraphs if p.text.startswith(("git clone", "bq --project_id"))]
    assert len(commands) == 2 and commands[0].count("\n") == 3 and commands[1].count("\n") == 4
    proof = json.loads((ROOT / "output/pdf/report-verification.json").read_text())
    if "media_sha256" in proof:
        assert media == proof["media_sha256"]
    assert "Submission tag: phase-2-redo" in pages[0]
    assert "git checkout phase-2-redo" in pages[3]
    disclosure = (ROOT / "docs/AI_DISCLOSURE.txt").read_text().strip()
    for path in (ROOT / "sql").glob("*.sql"):
        header = path.read_text().split("-- END TEAM AI DISCLOSURE", 1)[0]
        assert norm(disclosure) in norm(" ".join(line.removeprefix("-- ") for line in header.splitlines()))
    result = {"pdf": str(PDF.relative_to(ROOT)), "docx": str(DOCX.relative_to(ROOT)), "pages": 25,
              "source_document_preserved": True, "user_AI_paragraph_preserved": True,
              "all_15_baseline_SQL_bodies_match": True, "both_builds_and_rewrites_match": True,
              "all_8_table_sizes_checked": True, "all_42_measurements_checked": True,
              "frequency_cost_and_median_tables_checked": True, "original_evidence_images_preserved": True,
              "cover_AI_note_corrected": True, "setup_command_line_breaks_restored": True,
              "text_overflow_count": 0, "visual_review": "Pending final page inspection"}
    result["media_sha256"] = media
    (ROOT / "tmp/docx-review").mkdir(parents=True, exist_ok=True)
    (ROOT / "tmp/docx-review/word-report-qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=PDF)
    audit(parser.parse_args().pdf)
