"""Populate the supplied PD2 template from the retained historical PD2 PDF.

Requires requirements-docs.txt; PDF export also needs LibreOffice.
This transfers the November 18 draft, including pending evidence. It does not
reassess the deployed app or invent screenshots, credentials or signatures.
"""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import hashlib
import json
import re
import shutil
import subprocess

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.shared import RGBColor

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "scripts/report_assets/pd2"
TEMPLATE = ASSETS / "PD-Completion-Report-Template.docx"


def replace_paragraph(paragraph, text):
    """Keep native paragraph/run formatting while replacing a placeholder."""
    runs = paragraph.runs
    first = runs[0] if runs else paragraph.add_run()
    first.text = text
    first.font.color.rgb = RGBColor(0, 0, 0)
    first.font.italic = False
    for run in runs[1:]:
        run.text = ""


def fill_label(paragraph, value):
    """Retain the template's bold label and its regular value run."""
    runs = paragraph.runs
    value_run = runs[1] if len(runs) > 1 else paragraph.add_run()
    value_run.text = value
    value_run.font.bold = False
    value_run.font.color.rgb = RGBColor(0, 0, 0)
    for run in runs[2:]:
        run.text = ""


def hyperlink(paragraph, url):
    """Use the existing run properties for a full, visible clickable URL."""
    properties = deepcopy(paragraph.runs[0]._r.rPr)
    replace_paragraph(paragraph, "")
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), paragraph.part.relate_to(
        url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
    run = OxmlElement("w:r")
    properties = properties if properties is not None else OxmlElement("w:rPr")
    color = properties.find(qn("w:color"))
    if color is None:
        color = OxmlElement("w:color")
        properties.append(color)
    color.set(qn("w:val"), "0563C1")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.append(underline)
    run.append(properties)
    text = OxmlElement("w:t")
    text.text = url
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def fill_table(table, rows, *, header=True):
    while len(table.rows) < len(rows):
        table._tbl.append(deepcopy(table.rows[-1]._tr))
    if len(table.rows) != len(rows):
        raise ValueError("Unexpected source table size; inspect the template.")
    for row, values in zip(table.rows, rows):
        if len(row.cells) != len(values):
            raise ValueError("Unexpected source column count.")
        properties = row._tr.get_or_add_trPr()
        properties.append(OxmlElement("w:cantSplit"))
        for cell, value in zip(row.cells, values):
            paragraph = cell.paragraphs[0]
            replace_paragraph(paragraph, value)
            if value.startswith("https://"):
                hyperlink(paragraph, value)
            for extra in cell.paragraphs[1:]:
                replace_paragraph(extra, "")
    if header:
        table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def preserve_package(destination):
    """Restore untouched template parts, including styles, numbering/footer."""
    editable = {"word/document.xml", "word/_rels/document.xml.rels",
                "[Content_Types].xml", "docProps/core.xml"}
    generated = destination.read_bytes()
    with ZipFile(TEMPLATE) as source, ZipFile(BytesIO(generated)) as filled, \
            ZipFile(destination, "w") as output:
        for entry in filled.infolist():
            content = (source.read(entry.filename)
                       if entry.filename in source.namelist() and entry.filename not in editable
                       else filled.read(entry.filename))
            if entry.filename == "word/settings.xml":
                if b"<w:updateFields" in content:
                    content = re.sub(rb'<w:updateFields[^>]*/>',
                                     b'<w:updateFields w:val="true"/>', content)
                else:
                    content = content.replace(b"</w:settings>",
                        b'<w:updateFields w:val="true"/></w:settings>')
            output.writestr(entry, content)


def build(destination, data):
    for name, key in (("source-report.pdf", "source_sha256"),
                      ("supplied-template.pdf", "template_pdf_sha256"),
                      (TEMPLATE.name, "native_template_sha256")):
        if hashlib.sha256((ASSETS / name).read_bytes()).hexdigest() != data[key]:
            raise ValueError(f"Source changed: {name}. Review provenance before filling.")
    document = Document(TEMPLATE)
    if len(document.tables) != 11 or len(document.paragraphs) != 42:
        raise ValueError("The original template structure has changed.")
    paragraphs = document.paragraphs
    content = data["paragraphs"]
    for index, key in ((3, "notice"), (7, "overview"), (10, "justification"),
                       (14, "core_heading")):
        # Heading 2 retains its template color, unlike blue input placeholders.
        if index == 14:
            paragraphs[index].runs[0].text = content[key]
        else:
            replace_paragraph(paragraphs[index], content[key])
    for index, key in ((8, "core"), (15, "description"), (40, "name"), (41, "date")):
        fill_label(paragraphs[index], content[key])
    for index, value in zip((19, 20, 21), content["steps"]):
        replace_paragraph(paragraphs[index], value)
    for index, value in zip((30, 31), content["screenshots"]):
        replace_paragraph(paragraphs[index], value)
    for index in (6, 9, 13, 18, 27, 29, 33, 35, 37):
        element = paragraphs[index]._element
        element.getparent().remove(element)
    for index, rows in enumerate(data["tables"]):
        fill_table(document.tables[index], rows, header=index != 0)
    for index in (16, 17, 22, 23, 24, 25, 26, 28):
        paragraphs[index].paragraph_format.keep_with_next = True
    # Keep the unsigned declaration together rather than strand the name/date.
    paragraphs[39].paragraph_format.keep_with_next = True
    paragraphs[40].paragraph_format.keep_with_next = True
    document.core_properties.title = "WeFiles PD2 Implementation / Completion Report"
    document.core_properties.author = "Jumao-as, John Nimuel A."
    document.core_properties.subject = "Historical PD2 draft snapshot, November 18, 2026"
    document.save(destination)
    preserve_package(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs")
    parser.add_argument("--docx-only", action="store_true")
    parser.add_argument("--soffice", help="Explicit LibreOffice executable for PDF export.")
    arguments = parser.parse_args()
    data = json.loads((ASSETS / "report-data.json").read_text())
    output_dir = arguments.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="wefiles-pd2-report-") as temporary:
        docx = Path(temporary) / f"{data['output_name']}.docx"
        build(docx, data)
        shutil.copy2(docx, output_dir / docx.name)
        if not arguments.docx_only:
            office = arguments.soffice or shutil.which("libreoffice") or shutil.which("soffice")
            if not office:
                raise SystemExit("Use --docx-only or --soffice /path/to/soffice.")
            profile = (Path(temporary) / "office-profile").as_uri()
            subprocess.run([office, f"-env:UserInstallation={profile}", "--headless",
                            "--convert-to", "pdf", "--outdir", str(output_dir), str(docx)],
                           check=True)
            pdf = output_dir / f"{data['output_name']}.pdf"
            if not pdf.exists() or pdf.stat().st_size < 1000:
                raise SystemExit("LibreOffice did not produce the expected PDF.")
    kind = "Word report" if arguments.docx_only else "PDF/Word report"
    print(f"Saved PD2 {kind} in {output_dir}; all six template sections retained.")


if __name__ == "__main__":
    main()
