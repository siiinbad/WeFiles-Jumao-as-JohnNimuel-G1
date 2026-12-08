"""Fill the supplied PD3 template from captured local and read-only hosted evidence.

Requires requirements-docs.txt; PDF export also needs LibreOffice.
The source template is never modified; screenshots are not fabricated.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
ASSETS = ROOT / "scripts/report_assets/pd3"
TEMPLATE = ASSETS / "PD3-Hardening-Report-Template.docx"


def replace_paragraph(paragraph, text):
    runs = paragraph.runs
    first = runs[0] if runs else paragraph.add_run()
    first.text = text
    first.font.color.rgb = RGBColor(0, 0, 0)
    first.font.italic = False
    for run in runs[1:]:
        run.text = ""


def fill_table(table, rows):
    while len(table.rows) < len(rows):
        table._tbl.append(deepcopy(table.rows[-1]._tr))
    for row, values in zip(table.rows, rows):
        for cell, value in zip(row.cells, values):
            replace_paragraph(cell.paragraphs[0], value)
            for paragraph in cell.paragraphs[1:]:
                replace_paragraph(paragraph, "")
    # Repeat the original header on continuation pages without changing styles.
    header = table.rows[0]._tr.get_or_add_trPr()
    if not header.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tblHeader"):
        header.append(OxmlElement("w:tblHeader"))


def insert_screenshot(paragraph, specification):
    replace_paragraph(paragraph, specification["caption"])
    paragraph.paragraph_format.keep_with_next = True
    if specification.get("new_page"):
        paragraph.paragraph_format.page_break_before = True
    element = OxmlElement("w:p")
    paragraph._p.addnext(element)
    figure = Paragraph(element, paragraph._parent)
    figure.paragraph_format.space_after = Pt(8)
    shape = figure.add_run().add_picture(str(ASSETS / specification["file"]), width=Inches(6.4))
    if crop := specification.get("crop"):
        # Native Word cropping removes only empty browser whitespace; the
        # original PNG remains embedded unchanged and verified by its hash.
        rectangle = OxmlElement("a:srcRect")
        for side, value in crop.items():
            rectangle.set(side, str(value))
        shape._inline.graphic.graphicData.pic.blipFill.insert(1, rectangle)
    properties = shape._inline.docPr
    properties.set("descr", specification["caption"])


def hyperlink(cell, label, url):
    paragraph = cell.paragraphs[0]
    replace_paragraph(paragraph, label)
    paragraph.add_run().add_break()
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
    run = OxmlElement("w:r")
    if paragraph.runs[0]._r.rPr is not None:
        run.append(deepcopy(paragraph.runs[0]._r.rPr))
    properties = run.find(qn("w:rPr"))
    if properties is None:
        properties = OxmlElement("w:rPr")
        run.insert(0, properties)
    color = properties.find(qn("w:color"))
    if color is None:
        color = OxmlElement("w:color")
        properties.append(color)
    color.set(qn("w:val"), "0563C1")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.append(underline)
    text = OxmlElement("w:t")
    text.text = url
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def build(destination):
    log = (ASSETS / "checklist-test-results.txt").read_text()
    result = re.search(r"Ran (\d+) tests in ([\d.]+)s", log)
    if not result or "\nOK\n" not in log or "FAILED" in log or "skipped=" in log:
        raise ValueError("The captured complete test run must pass with no skipped tests.")
    count, seconds = result.groups()
    data = json.loads((ASSETS / "report-data.json").read_text())
    captures = json.loads((ASSETS / "screenshots/capture-results.json").read_text())
    captured = {item["filename"]: item for item in captures["screenshots"]}
    for specification in data["screenshots"].values():
        path = ASSETS / specification["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != captured[path.name]["sha256"]:
            raise ValueError("Report screenshots must match the verified original captures.")
    github = json.loads((ASSETS / "github-evidence.json").read_text())
    prs = {item["number"]: item for item in github["pull_requests"]}
    for number in (5, 6, 7, 8, 9, 15, 16, 17):
        if not prs[number]["merged"]:
            raise ValueError("Recheck PR evidence before claiming the recorded merges.")
    hosted = json.loads((ASSETS / "hosted-readonly-results.json").read_text())
    checks = {item["path"]: item for item in hosted["checks"]}
    if not (checks["/health/"]["health_ok"] and checks["/pd3-nonexistent-page/"]["custom_404"]):
        raise ValueError("Hosted evidence must include successful health and custom 404 checks.")

    document = Document(TEMPLATE)
    headings = [p.text for p in document.paragraphs if p.style.name.startswith("Heading")]
    for number, rows in data["tables"].items():
        fill_table(document.tables[int(number)], rows)
    for number, descriptions in data["checklist"].items():
        table = document.tables[int(number)]
        if len(descriptions) != len(table.rows) - 1:
            raise ValueError("Every source checklist item must have evidence.")
        for row, description in zip(table.rows[1:], descriptions):
            replace_paragraph(row.cells[1].paragraphs[0], "Done")
            replace_paragraph(row.cells[2].paragraphs[0], description)
    branches = data["branches"]
    current = data["current_pr"]
    fill_table(document.tables[6], [
        ["Branch", "Merged Into", "Pull Request Link", "What it contains"],
        *[[prs[number]["head"], prs[number]["base"] + (" (merged)" if prs[number]["merged"] else " (not merged)"), "", scope]
          for number, scope in branches],
        [current["branch"], current["target"] + " (pending)", "", "Current follow-up: safe error pages, updated report and screenshots. PR status pending verification."],
    ])
    for row, (number, _) in zip(document.tables[6].rows[1:], branches):
        hyperlink(row.cells[2], f"PR #{number}", prs[number]["url"])
    hyperlink(document.tables[6].rows[-1].cells[2], current["label"], current["url"])
    note_element = OxmlElement("w:p")
    document.tables[6]._tbl.addnext(note_element)
    note = Paragraph(note_element, document._body)
    replace_paragraph(note, current["note"])
    note.paragraph_format.space_before = Pt(6)
    for row_index, number in ((1, 16), (2, 17), (3, 8)):
        hyperlink(document.tables[1].rows[row_index].cells[4], f"PR #{number}", prs[number]["url"])
    for paragraph in document.paragraphs:
        text = paragraph.text
        capture = next((value for key, value in data["screenshots"].items() if text.startswith(key)), None)
        replacement = next((value for key, value in data["paragraphs"].items() if text.startswith(key)), None)
        if capture is not None:
            insert_screenshot(paragraph, capture)
        elif replacement is not None:
            replacement = replacement.format(count=count, seconds=seconds)
            if text.startswith(("Test file location:", "Test run result:")):
                label, _, details = replacement.partition(": ")
                replace_paragraph(paragraph, label + ": ")
                run = paragraph.add_run(details)
                run.font.bold = False
                run.font.color.rgb = RGBColor(0, 0, 0)
            else:
                replace_paragraph(paragraph, replacement)
        elif text.startswith("Name:") or text.startswith("Date:"):
            replace_paragraph(paragraph,
                "Name: " + data["student"]["name"] if text.startswith("Name:")
                else "Date: " + data["student"]["date"])
        elif text.startswith(("Copy every", "For each item", "List your Django", "Paste a screenshot", "List every branch", "Paste labeled", "Work still needed", "Known bugs", "One working account")):
            paragraph._element.getparent().remove(paragraph._element)
    document.add_paragraph(data["closing_note"])
    document.core_properties.title = "WeFiles PD3 Hardening Report"
    document.core_properties.author = data["student"]["name"]
    document.core_properties.subject = "Local checklist and read-only hosted evidence reviewed 2026-12-01"
    if headings != [p.text for p in document.paragraphs if p.style.name.startswith("Heading")]:
        raise ValueError("Every original section and heading must be retained.")
    for paragraph in document.paragraphs:
        if re.match(r"^\d+(?:\.\d+)?[. ]", paragraph.text):
            paragraph.paragraph_format.keep_with_next = True
        if paragraph.text == "5. Evidence Screenshots":
            paragraph.paragraph_format.page_break_before = True
    document.save(destination)
    # Restore every preserve-only package part byte-for-byte after python-docx.
    editable = {"word/document.xml", "word/_rels/document.xml.rels", "[Content_Types].xml", "docProps/core.xml"}
    from io import BytesIO
    package = destination.read_bytes()
    with ZipFile(TEMPLATE) as source, ZipFile(BytesIO(package)) as filled, ZipFile(destination, "w") as output:
        for entry in filled.infolist():
            content = source.read(entry.filename) if entry.filename in source.namelist() and entry.filename not in editable else filled.read(entry.filename)
            if entry.filename == "word/settings.xml":
                # Preserve the source settings bytes except the Word field
                # refresh flag. PAGE fields then update when opened in Word.
                if b"<w:updateFields" in content:
                    content = re.sub(rb'<w:updateFields[^>]*/>', b'<w:updateFields w:val="true"/>', content)
                else:
                    content = content.replace(b"</w:settings>", b'<w:updateFields w:val="true"/></w:settings>')
            output.writestr(entry, content)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DOCS)
    parser.add_argument("--docx-only", action="store_true")
    parser.add_argument("--soffice", help="Explicit LibreOffice executable for PDF export.")
    arguments = parser.parse_args()
    output_name = json.loads((ASSETS / "report-data.json").read_text())["output_name"]
    output_dir = arguments.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="wefiles-pd3-report-") as temporary:
        docx = Path(temporary) / f"{output_name}.docx"
        count = build(docx)
        shutil.copy2(docx, output_dir / docx.name)
        if not arguments.docx_only:
            office = arguments.soffice or shutil.which("libreoffice") or shutil.which("soffice")
            if not office:
                raise SystemExit("Use --docx-only or supply --soffice /path/to/soffice for PDF export.")
            profile = (Path(temporary) / "office-profile").as_uri()
            subprocess.run([office, f"-env:UserInstallation={profile}", "--headless", "--convert-to", "pdf", "--outdir", str(output_dir), str(docx)], check=True)
            output = output_dir / f"{output_name}.pdf"
            if not output.exists() or output.stat().st_size < 1000:
                raise SystemExit("LibreOffice did not produce the expected PDF.")
    print(f"Saved filled PD3 report in {output_dir} with all nine sections and {count} passing tests.")


if __name__ == "__main__":
    main()
