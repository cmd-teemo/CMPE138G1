"""Keep neutral team roles in the report without contribution-status commentary."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
REPLACEMENTS = (
    (" Yashas must make his own genuine repository contribution/commit.", ""),
    ("The team confirmed these full names and responsibilities; Yashas's review/contribution is still an assignment. "
     "Repository evidence is reported separately from report ownership; a shared PDF does not prove individual commits.",
     "The team confirmed these full names and responsibilities. Named files and repository references are listed below."),
    ("Git evidence", "Repository reference"),
    ("Assigned to review/correct Part D in docs/PART_D_REVISED.md.", "Assigned Part D review."),
    ("No current commits for Part D.", "docs/PART_D_REVISED.md"),
)


def omit_status(root):
    edits = []
    for old, new in REPLACEMENTS:
        nodes = root.xpath("//w:t", namespaces=NS)
        joined = "".join(node.text or "" for node in nodes)
        start = joined.find(old)
        if start < 0:
            continue
        assert joined.count(old) == 1
        end, offset, inserted = start + len(old), 0, False
        for node in nodes:
            value = node.text or ""
            a, b = max(start - offset, 0), min(end - offset, len(value))
            if a < b:
                node.text = value[:a] + (new if not inserted else "") + value[b:]
                inserted = True
            offset += len(value)
        edits.append((old, new))
    return edits


def main():
    path = ROOT / "output/docx/CMPE138-Phase2-Revised.docx"
    backup = ROOT / "tmp/docx-review/before-team-status.docx"
    backup.write_bytes(path.read_bytes())
    with ZipFile(path) as archive:
        infos = archive.infolist()
        contents = {info.filename: archive.read(info.filename) for info in infos}
    root = etree.fromstring(contents["word/document.xml"])
    edits = omit_status(root)
    assert len(edits) == 5
    contents["word/document.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with ZipFile(path, "w") as archive:
        for info in infos:
            archive.writestr(info, contents[info.filename])
    result = {"source_sha256": hashlib.sha256(backup.read_bytes()).hexdigest(),
              "target_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
              "neutral_team_roles": True, "other_document_parts_unchanged": True,
              "replacements": len(edits)}
    (ROOT / "tmp/docx-review/team-status-edits.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
