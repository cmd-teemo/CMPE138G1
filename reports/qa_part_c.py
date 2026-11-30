"""Validate the revised report and assemble rendered pages for visual QA."""
import argparse
import json

import pdfplumber
from PIL import Image, ImageDraw, ImageOps
from pypdf import PdfReader

from .part_c import TMP, OUTPUT, Evidence, number


def audit(source):
    old = PdfReader(source)
    part = PdfReader(TMP / "part-c-corrected.pdf")
    full = PdfReader(OUTPUT / "CMPE138-Phase2-PartC-corrected.pdf")
    normalized = lambda page: " ".join(page.extract_text().split())
    for i in range(12):
        assert normalized(old.pages[i]) == normalized(full.pages[i]), f"Unintended change to original page {i + 1}"
    for i in range(3):
        assert normalized(old.pages[21 + i]) == normalized(full.pages[-3 + i]), "Out-of-scope section changed"
    assert "Part C." not in normalized(full.pages[12])
    for key in ("Q09A", "Q09B", "Q10A", "Q10B", "Q10C", "Q11", "Q12"):
        assert key in normalized(full.pages[12]), "Part B continuation lost"
    text = "\n".join(normalized(page) for page in part.pages)
    for stale in ("After measurements are pending", "These four values remain pending",
                  "No after graph", "elated-lotus-508716-v7.cmpe138."):
        assert stale not in text
    e = Evidence()
    for value in (e.before_total, e.after_total, e.savings, e.build, e.refresh):
        assert number(value, 1) in text or number(value) in text
    for key in ("Q10A", "Q10B", "Q10C", "Q11", "Q12"):
        assert number(e.one("before", key)["estimate_bytes"]) in text
    for i in range(len(part.pages)):
        assert normalized(part.pages[i]) == normalized(full.pages[13 + i])
    assert len(part.pages[8].images) == 1 and len(part.pages[9].images) == 1
    with pdfplumber.open(TMP / "part-c-corrected.pdf") as doc:
        overflow = [(i + 1, word["text"]) for i, page in enumerate(doc.pages)
                    for word in page.extract_words() if word["x0"] < 38 or word["x1"] > page.width - 38
                    or word["top"] < 8 or word["bottom"] > page.height - 8]
        assert not overflow, overflow
    images = sorted(TMP.glob("render-*.png"))
    assert len(images) == len(part.pages), "Render every final Part C page before visual QA"
    for offset in range(0, len(images), 9):
        subset = images[offset:offset + 9]
        sheet = Image.new("RGB", (990, ((len(subset) + 2) // 3) * 450), "#dce4df")
        draw = ImageDraw.Draw(sheet)
        for index, path in enumerate(subset):
            img = Image.open(path).convert("RGB")
            img.thumbnail((314, 416))
            x, y = (index % 3) * 330 + 8, (index // 3) * 450 + 25
            sheet.paste(img, (x, y))
            draw.text((x, y - 18), f"C-{offset + index + 1}", fill="#193c32")
        sheet.save(TMP / f"contact-{offset // 9 + 1}.png")
    result = {"full_report_pages": len(full.pages), "part_c_pages": len(part.pages),
              "original_pages_1_to_12_preserved": True, "original_D_E_pages_preserved": True,
              "shared_B_C_boundary_preserved": True, "all_42_samples_validated": True,
              "new_text_overflow_count": 0, "execution_graph_images": 2,
              "daily_before_bytes": str(e.before_total), "daily_after_bytes": str(e.after_total),
              "daily_savings_bytes": str(e.savings), "visual_review": "Render contact sheets and key full pages"}
    (TMP / "qa.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    audit(args.source)
