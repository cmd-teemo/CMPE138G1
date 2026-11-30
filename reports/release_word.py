"""Prepare the reviewed Word report and SQL disclosure for phase-2-redo."""
import re
import textwrap
from zipfile import ZipFile

from lxml import etree

from .team_word import ROOT, NS

W = NS["w"]
DOCX = ROOT / "output/docx/CMPE138-Phase2-Revised.docx"
REPLACEMENTS = (
    ("Review copy", "Submission copy"),
    ("Team completion before submission:", "Submission:"),
    ("the AI-use paragraph is included in E3 and must also be mirrored in the SQL.",
     "the AI-use paragraph is included in E3 and mirrored in the SQL."),
    (" The report revision is local and is not included in the existing phase-3 tag.", ""),
    ("A phase-2-redo submission tag has not been created.", "Submission tag: phase-2-redo"),
    ("git checkout phase-3", "git checkout phase-2-redo"),
    ("Revised report files are local.", "Revised report files are included in this release."),
)


def replace(root, old, new):
    nodes = root.xpath("//w:t", namespaces=NS)
    joined = "".join(node.text or "" for node in nodes)
    start = joined.find(old)
    if start < 0:
        return
    assert joined.count(old) == 1, old
    end, offset, inserted = start + len(old), 0, False
    for node in nodes:
        value = node.text or ""
        a, b = max(start - offset, 0), min(end - offset, len(value))
        if a < b:
            node.text = value[:a] + (new if not inserted else "") + value[b:]
            inserted = True
        offset += len(value)


def main():
    with ZipFile(DOCX) as archive:
        infos = archive.infolist()
        members = {info.filename: archive.read(info.filename) for info in infos}
    root = etree.fromstring(members["word/document.xml"])
    body = root.find(f"{{{W}}}body")
    paragraphs = body.findall(f"{{{W}}}p")
    text = lambda node: "".join(node.xpath(".//w:t/text()", namespaces=NS))
    disclosure = next(text(p) for p in paragraphs if text(p).startswith("Verified context for that paragraph:"))
    for old, new in REPLACEMENTS:
        replace(root, old, new)
    submission = next(p for p in paragraphs if text(p) == "Submission tag: phase-2-redo")
    repository = next(p for p in paragraphs if text(p).startswith("Repository:"))
    body.remove(submission)
    body.insert(body.index(repository) + 1, submission)
    members["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with ZipFile(DOCX, "w") as archive:
        for info in infos:
            archive.writestr(info, members[info.filename])
    header = ("-- BEGIN TEAM AI DISCLOSURE (report Part E3)\n" +
              "\n".join("-- " + line for line in textwrap.wrap(disclosure, width=88)) +
              "\n-- END TEAM AI DISCLOSURE\n\n")
    for path in sorted((ROOT / "sql").glob("*.sql")):
        original = path.read_text()
        original = re.sub(r"\A-- BEGIN TEAM AI DISCLOSURE.*?-- END TEAM AI DISCLOSURE\n\n",
                          "", original, flags=re.S)
        path.write_text(header + original)
    (ROOT / "docs/AI_DISCLOSURE.txt").write_text(disclosure + "\n")
    # Keep the editable Markdown cover/team section consistent with the reviewed Word.
    for path in (ROOT / "docs/PHASE2_REVISED.md", ROOT / "docs/PART_A_REVISED.md"):
        value = path.read_text()
        value = value.replace("Review copy", "Submission copy").replace("git checkout phase-3", "git checkout phase-2-redo")
        if path.name == "PHASE2_REVISED.md":
            value = re.sub(r"\*\*Team completion before submission:\*\*[^\n]+",
                           "**Submission tag: phase-2-redo.** The AI-use paragraph is included in E3 and mirrored in SQL.", value)
        path.write_text(value)
    part_e = ROOT / "docs/PART_E_REVISED.md"
    value = part_e.read_text()
    start, end = value.index("## E3."), value.index("## E4.")
    value = value[:start] + "## E3. AI disclosure\n\n" + disclosure + "\n\n" + value[end:]
    value = value.replace("Revised report files are local.", "Revised report files are included in this release.")
    part_e.write_text(value)
    full = ROOT / "docs/PHASE2_REVISED.md"
    value = full.read_text()
    value = value[:value.index("## Part E.")] + part_e.read_text().replace("# Part E.", "## Part E.", 1)
    full.write_text(value)
    print("Prepared phase-2-redo cover and matching disclosure in all SQL files.")


if __name__ == "__main__":
    main()
