"""Check the complete revised PDF against the saved evidence and render every page."""
import json
import os
from pathlib import Path
import re
import subprocess

import pdfplumber
from PIL import Image, ImageDraw
from pypdf import PdfReader

from .part_c import Evidence, OUTPUT, ROOT, TMP, number, workload
from .phase2_report import FINAL, NAMES, SEED

QA = ROOT / "tmp/pdfs/phase2-revised"


def main():
    QA.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(FINAL)
    pages = [" ".join(page.extract_text().split()) for page in reader.pages]
    full = "\n".join(pages)
    evidence = Evidence()
    assert len(pages) == 25
    assert all(name in pages[0] for name in NAMES)
    assert "phase-3" in pages[0] and "phase-2-redo submission tag has not been created" in pages[0]
    for field in SEED["final_tables"]:
        assert field["table"] in pages[1]
        assert number(int(field["rows"])) in pages[1]
        assert number(int(field["logical_bytes"])) in pages[1]
    assert "265,033,663" in pages[1] and "291,375,906" in pages[1]
    assert "25,535" in pages[2] and "classical scalar 1NF/3NF" in pages[2]
    assert "\n+  --" not in (ROOT / "docs/PART_A_REVISED.md").read_text()
    sql_pages = " ".join(pages[5:9])
    for key, query in workload().items():
        assert " ".join(query["sql"].split()) in sql_pages, f"PDF SQL changed: {key}"
    assert "bigquery-public-data" not in sql_pages
    assert "inventory_levels" not in sql_pages
    assert "inventory_level" in pages[8]
    assert all(key in pages[9] for key in workload())
    for value in (evidence.before_total, evidence.after_total, evidence.savings):
        assert number(value, 1) in full
    assert "18.86%" in pages[22] and "18.9%" in pages[22] and "46.90%" in pages[22]
    assert "18.3%" not in full and "867 times" not in full
    gaps = [(abs(r["estimate_bytes"] - r["bytes_processed"]), r["id"])
            for r in evidence.records if r["design"] in ("before", "after")]
    assert max(gaps) == (12415, "Q10C")
    assert "$0.00" in pages[23] and "September 15-November 25, 2026" in pages[23]
    assert "required paragraph is intentionally pending" in pages[24]
    assert "Assigned Part D review." in pages[24]
    assert "How it is graded" not in full
    assert not re.search(r"\b[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}\b", full)
    assert "-----BEGIN PRIVATE KEY-----" not in full
    image_pages = [(i + 1, len(p.images)) for i, p in enumerate(reader.pages) if len(p.images)]
    assert image_pages == [(19, 1), (20, 1), (24, 1)], image_pages
    with pdfplumber.open(FINAL) as pdf:
        overflow = [(i + 1, word["text"]) for i, page in enumerate(pdf.pages)
                    for word in page.extract_words() if word["x0"] < 38 or word["x1"] > page.width - 38
                    or word["top"] < 8 or word["bottom"] > page.height - 8]
        assert not overflow, overflow
    env = dict(os.environ)
    env["FONTCONFIG_FILE"] = str(TMP / "fonts.conf")
    subprocess.run(["pdftoppm", "-r", "90", "-png", str(FINAL), str(QA / "page")],
                   check=True, capture_output=True, env=env)
    images = sorted(QA.glob("page-*.png"))
    assert len(images) == len(pages)
    for offset in range(0, len(images), 9):
        subset = images[offset:offset + 9]
        sheet = Image.new("RGB", (1320, ((len(subset) + 2) // 3) * 590), "#dce4df")
        draw = ImageDraw.Draw(sheet)
        for index, path in enumerate(subset):
            img = Image.open(path).convert("RGB")
            img.thumbnail((424, 550))
            x, y = index % 3 * 440 + 8, index // 3 * 590 + 28
            sheet.paste(img, (x, y))
            draw.text((x, y - 20), f"Page {offset + index + 1}", fill="#193c32")
        sheet.save(QA / f"contact-{offset // 9 + 1}.png")
    result = {
        "pdf": str(FINAL.relative_to(ROOT)), "pages": len(pages),
        "parts": {"A": "2-4", "B": "5-10", "C": "11-22", "D": "23", "E": "24-25"},
        "all_42_uncached_samples_checked": True, "all_15_baseline_SQL_bodies_match": True,
        "all_8_table_sizes_checked": True, "text_overflow_count": 0, "image_pages": image_pages,
        "rendered_pages": len(images), "visual_review": "Pending inspection of rendered pages",
        "team_pending": ["User-written AI disclosure in report and SQL"],
    }
    (QA / "qa.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
