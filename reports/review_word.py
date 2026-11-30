"""Preserve the user's Word edits, correct the cover, and repair PDF pagination."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from lxml import etree

from .part_c import ROOT
from .team_word import omit_status

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W}
OUTPUT = ROOT / "output/docx/CMPE138-Phase2-Revised.docx"
OLD = "the team will write the AI-use paragraph in E3 and mirror it in the SQL."
NEW = "the AI-use paragraph is included in E3 and must also be mirrored in the SQL."

PAGE_STARTS = {
    "Part A. The build", "A2. Relationships and normalization",
    "A3. Reproducible seed and application", "Part B. The workload",
    "B1. Statements (1 of 4)", "B1. Statements (2 of 4)",
    "B1. Statements (3 of 4)", "B1. Statements (4 of 4)", "B2. Frequency model",
    "Part C. Measured workload analysis", "C2. Step 2 - Cost every statement",
    "C3. Step 3 - Multiply by frequency", "C4. Step 4 - Two targeted changes",
    "C5. Step 5 - Re-price the after design", "C5 continued - Builds, refreshes and writes",
    "C6. Step 6 - Before/after measurements", "C6 continued - Interpretation and plan comparison",
    "C6 evidence - Q05 after execution graph", "C evidence index and reproducibility",
    "Part D. What the numbers say", "Part E. Team, spend and tools",
    "E2. Confirmed ownership and repository evidence",
}


def tag(name):
    return f"{{{W}}}{name}"


def child(parent, name, **attrs):
    node = parent.find(tag(name))
    if node is None:
        node = etree.SubElement(parent, tag(name))
    for k, v in attrs.items():
        node.set(tag(k), str(v))
    return node


def text(node):
    return "".join(node.xpath(".//w:t/text()", namespaces=NS))


def footer(width):
    root = etree.Element(tag("ftr"), nsmap={"w": W})
    paragraph = child(root, "p")
    props = child(paragraph, "pPr")
    child(props, "tabs")
    etree.SubElement(props.find(tag("tabs")), tag("tab"),
                     {tag("val"): "right", tag("pos"): str(width - 1760)})
    child(props, "spacing", before=0, after=0, line=180, lineRule="exact")
    run = child(paragraph, "r")
    rp = child(run, "rPr")
    child(rp, "rFonts", ascii="Arial", hAnsi="Arial")
    child(rp, "sz", val=14)
    child(rp, "color", val="596B66")
    child(run, "t").text = "Verified SQL/evidence: phase-3 / 99d9c54 | November 25, 2026"
    tab_run = etree.SubElement(paragraph, tag("r"))
    etree.SubElement(tab_run, tag("tab"))
    field = etree.SubElement(paragraph, tag("fldSimple"), {tag("instr"): " PAGE "})
    page_run = etree.SubElement(field, tag("r"))
    page_run.append(deepcopy(rp))
    etree.SubElement(page_run, tag("t")).text = "1"
    return root


def command_block(paragraph, lines):
    """Restore line breaks lost by PDF-to-Word conversion, preserving commands."""
    props = paragraph.find(tag("pPr"))
    for node in list(paragraph):
        if node is not props:
            paragraph.remove(node)
    child(props, "ind", left=95, right=0)
    child(props, "spacing", after=100, line=185, lineRule="exact")
    for i, line in enumerate(lines):
        run = etree.SubElement(paragraph, tag("r"))
        rp = child(run, "rPr")
        child(rp, "rFonts", ascii="Courier New", hAnsi="Courier New")
        child(rp, "sz", val=14)
        child(rp, "color", val="23332F")
        node = child(run, "t")
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        node.text = line + (" " if i < len(lines) - 1 else "")
        if i < len(lines) - 1:
            etree.SubElement(run, tag("br"))


def edit(source):
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(source) as archive:
        members = {info.filename: archive.read(info.filename) for info in archive.infolist()}
        infos = archive.infolist()
    root = etree.fromstring(members["word/document.xml"])
    original = text(root)
    replacements = 0
    for node in root.xpath("//w:t", namespaces=NS):
        if OLD in (node.text or ""):
            node.text = node.text.replace(OLD, NEW)
            replacements += 1
    assert replacements == 1
    team_edits = omit_status(root)
    body = root.find(tag("body"))
    found = set()
    removed_footers = []
    commands_restored = 0
    for paragraph in list(body.findall(tag("p"))):
        value = text(paragraph).strip()
        if value.startswith("Verified SQL/evidence:"):
            removed_footers.append(value)
            body.remove(paragraph)
            continue
        if value.startswith("git clone https://github.com/cmd-teemo/CMPE138G1.git"):
            command_block(paragraph, [
                "git clone https://github.com/cmd-teemo/CMPE138G1.git", "cd CMPE138G1",
                "git checkout phase-3", "gcloud auth login",
            ])
            commands_restored += 1
        elif value.startswith("bq --project_id=elated-lotus-508716-v7"):
            command_block(paragraph, [
                "bq --project_id=elated-lotus-508716-v7 --location=US query " + chr(92),
                "  --use_legacy_sql=false --maximum_bytes_billed=500000000 < sql/seed.sql",
                "# Run the identical seed command a second time. Then:",
                "python3 -m app check --project elated-lotus-508716-v7",
                "python3 -m app refresh --project elated-lotus-508716-v7",
            ])
            commands_restored += 1
        if value in PAGE_STARTS:
            props = paragraph.find(tag("pPr"))
            if props is None:
                props = etree.Element(tag("pPr")); paragraph.insert(0, props)
            child(props, "pageBreakBefore", val=1)
            found.add(value)
        if paragraph.xpath("./w:pPr/w:sectPr", namespaces=NS):
            props = paragraph.find(tag("pPr"))
            child(props, "spacing", before=0, after=0, line=20, lineRule="exact")
            rp = child(paragraph, "rPr")
            child(rp, "sz", val=2)
    assert found == PAGE_STARTS, PAGE_STARTS - found
    relationships = etree.fromstring(members["word/_rels/document.xml.rels"])
    rels = {rel.get("Id"): rel.get("Target") for rel in relationships}
    footers = {}
    for section in root.xpath("//w:sectPr", namespaces=NS):
        # PDF-to-Word import had a 162pt bottom margin, causing stranded SQL lines.
        child(section, "pgMar", top=920, right=880, bottom=880, left=880,
              header=360, footer=360, gutter=0)
        child(section, "type", val="nextPage")
        width = int(section.find(tag("pgSz")).get(tag("w")))
        for ref in section.findall(tag("footerReference")):
            footers["word/" + rels[ref.get(f"{{{R}}}id")]] = width
    # Keep each row intact and repeat table headers if any later editing causes a split.
    for table in body.findall(tag("tbl")):
        for i, row in enumerate(table.findall(tag("tr"))):
            props = child(row, "trPr")
            child(props, "cantSplit")
            if i == 0:
                child(props, "tblHeader")
    members["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    for name, width in footers.items():
        members[name] = etree.tostring(footer(width), xml_declaration=True, encoding="UTF-8", standalone=True)
    with ZipFile(OUTPUT, "w") as target:
        for info in infos:
            target.writestr(info, members[info.filename])
    assert "Gemini was used for BigQuery lookup and tutorials." in text(root)
    # All original body text remains except the requested cover correction and two imported footers.
    expected = original.replace(OLD, NEW)
    for old, new in team_edits:
        expected = expected.replace(old, new, 1)
    for value in removed_footers:
        expected = expected.replace(value, "", 1)
    assert " ".join(text(root).split()) == " ".join(expected.split())
    assert commands_restored == 2
    result = {"source": str(source), "source_sha256": hashlib.sha256(Path(source).read_bytes()).hexdigest(),
              "output": str(OUTPUT), "cover_corrections": replacements,
              "explicit_section_page_starts": len(found), "duplicate_body_footers_removed": removed_footers,
              "footer_date_corrected": "November 25, 2026", "user_AI_paragraph_preserved": True,
              "setup_command_blocks_restored": commands_restored,
              "all_other_body_words_preserved": True}
    (ROOT / "tmp/docx-review/word-edit-verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    edit(parser.parse_args().source)
