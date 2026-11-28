"""Small, dependency-free builders for NexKore's supported final file formats."""
from __future__ import annotations

import csv
import io
import re
import zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET


MIME_TYPES = {
    "markdown": "text/markdown",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "web": "application/zip",
}
EXTENSIONS = {"markdown": ".md", "docx": ".docx", "xlsx": ".xlsx", "web": ".zip"}


def detect_output_format(task: dict) -> str:
    text = " ".join(str(task.get(key) or "") for key in ("title", "description", "acceptance_criteria")).lower()
    web_task = re.search(r"\b(website|web site|webpage|web page|landing page|web app|simple web|frontend|front-end|html/css|html,? css|javascript source|web source code)\b|\.(html|css|js)\b", text)
    implementation_task = re.search(r"\b(build|create|implement|develop|code|source|write|produce)\b", text)
    architecture_task = re.search(r"\b(architecture|technical lead|api contract|design contract|technical specification)\b", text)
    if web_task and implementation_task and not architecture_task:
        return "web"
    if re.search(r"\b(spreadsheet|workbook|worksheet|excel|xlsx|xls sheet|xlsheet)\b", text):
        return "xlsx"
    if re.search(r"\b(docx|word document|word file|document file|written report|proposal|business plan|resume|cv|policy document)\b", text):
        return "docx"
    return "markdown"


def output_instructions(output_format: str) -> str:
    if output_format == "docx":
        return "Create polished document content. Return Markdown with a clear title, useful section headings, readable paragraphs, and lists where appropriate. NexKore will convert it into a real .docx file."
    if output_format == "xlsx":
        return "Create a useful spreadsheet. Return CSV only: the first row must contain concise column headers, followed by data rows. Quote fields correctly. Do not use Markdown fences, formulas that require external data, or prose outside the CSV. NexKore will package it as a real .xlsx workbook."
    if output_format == "web":
        return "Create a small, runnable website using plain HTML, CSS, and JavaScript. Return exactly three files, each as a label on its own line followed by a fenced code block: FILE: index.html, FILE: styles.css, FILE: script.js. The HTML must link to styles.css and script.js. Keep all code self-contained and use no build tools or external packages. NexKore will package the files into a .zip source project."
    return "Return a reviewable Markdown deliverable."


def render_output(output_format: str, title: str, content: str) -> bytes | str:
    if output_format == "markdown":
        return content
    if output_format == "docx":
        return _make_docx(title, content)
    if output_format == "xlsx":
        return _make_xlsx(content)
    if output_format == "web":
        return _make_web_zip(content)
    raise ValueError("Unsupported deliverable format.")


def _make_docx(title: str, markdown: str) -> bytes:
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    ET.register_namespace("w", ns)
    tag = lambda name: f"{{{ns}}}{name}"
    document = ET.Element(tag("document"))
    body = ET.SubElement(document, tag("body"))

    def paragraph(text: str, *, bold: bool = False, style: str | None = None) -> None:
        p = ET.SubElement(body, tag("p"))
        if style:
            ppr = ET.SubElement(p, tag("pPr"))
            pstyle = ET.SubElement(ppr, tag("pStyle"))
            pstyle.set(tag("val"), style)
        run = ET.SubElement(p, tag("r"))
        if bold:
            ET.SubElement(ET.SubElement(run, tag("rPr")), tag("b"))
        node = ET.SubElement(run, tag("t"))
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        node.text = text

    paragraph(title, bold=True, style="Title")
    for raw in markdown.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = re.match(r"^(#{1,3})\s+(.+)$", line)
        if heading:
            paragraph(heading.group(2).strip(), bold=True, style=f"Heading{len(heading.group(1))}")
        elif re.match(r"^[-*+]\s+", line):
            paragraph("• " + re.sub(r"^[-*+]\s+", "", line))
        else:
            paragraph(re.sub(r"^\d+[.)]\s+", "• ", line).replace("**", "").replace("`", ""))
    sect = ET.SubElement(body, tag("sectPr"))
    ET.SubElement(sect, tag("pgSz"), {tag("w"): "12240", tag("h"): "15840"})
    ET.SubElement(sect, tag("pgMar"), {tag("top"): "1440", tag("right"): "1440", tag("bottom"): "1440", tag("left"): "1440"})

    content_types = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'''
    root_rels = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", content_types)
        package.writestr("_rels/.rels", root_rels)
        package.writestr("word/document.xml", ET.tostring(document, encoding="utf-8", xml_declaration=True))
    return output.getvalue()


def _make_xlsx(raw_csv: str) -> bytes:
    csv_text = re.sub(r"^\s*```(?:csv)?\s*|\s*```\s*$", "", raw_csv.strip(), flags=re.IGNORECASE)
    rows = list(csv.reader(io.StringIO(csv_text)))
    rows = [row for row in rows if any(cell.strip() for cell in row)]
    if not rows:
        raise ValueError("The spreadsheet output was empty. Retry the task to generate CSV rows.")
    if len(rows) > 10000 or max(map(len, rows)) > 100:
        raise ValueError("The requested spreadsheet exceeds NexKore's size limit.")

    main_ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ET.register_namespace("", main_ns)
    ET.register_namespace("r", rel_ns)
    tag = lambda name: f"{{{main_ns}}}{name}"
    sheet = ET.Element(tag("worksheet"))
    data = ET.SubElement(sheet, tag("sheetData"))
    for row_index, values in enumerate(rows, 1):
        row = ET.SubElement(data, tag("row"), {"r": str(row_index)})
        for column_index, value in enumerate(values, 1):
            column = ""
            number = column_index
            while number:
                number, remainder = divmod(number - 1, 26)
                column = chr(65 + remainder) + column
            cell = ET.SubElement(row, tag("c"), {"r": f"{column}{row_index}", "t": "inlineStr"})
            inline = ET.SubElement(cell, tag("is"))
            text = ET.SubElement(inline, tag("t"))
            if value != value.strip():
                text.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            text.text = value

    content_types = '''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'''
    root_rels = '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'''
    workbook = '''<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Deliverable" sheetId="1" r:id="rId1"/></sheets></workbook>'''
    workbook_rels = '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'''
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("[Content_Types].xml", content_types)
        package.writestr("_rels/.rels", root_rels)
        package.writestr("xl/workbook.xml", workbook)
        package.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        package.writestr("xl/worksheets/sheet1.xml", ET.tostring(sheet, encoding="utf-8", xml_declaration=True))
    return output.getvalue()


def _make_web_zip(markdown: str) -> bytes:
    pattern = re.compile(r"^\s*FILE:\s*([^\r\n]+?)\s*\r?\n```[A-Za-z0-9_-]*\s*\r?\n(.*?)```", re.MULTILINE | re.DOTALL | re.IGNORECASE)
    files: dict[str, str] = {}
    for name, body in pattern.findall(markdown):
        safe_name = name.strip().replace("\\", "/")
        path = PurePosixPath(safe_name)
        if path.name != safe_name or safe_name not in {"index.html", "styles.css", "script.js"}:
            continue
        files[safe_name] = body.strip() + "\n"
    if "index.html" not in files:
        html_match = re.search(r"```html\s*\r?\n(.*?)```", markdown, re.DOTALL | re.IGNORECASE)
        if html_match and "<html" in html_match.group(1).lower():
            files["index.html"] = html_match.group(1).strip() + "\n"
    if not {"index.html", "styles.css", "script.js"}.issubset(files):
        raise ValueError("The website source was incomplete. Retry the task to generate index.html, styles.css, and script.js.")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as package:
        for name, source in files.items():
            package.writestr(name, source)
        package.writestr("README.txt", "NexKore website source. Open index.html in a browser.\n")
    return output.getvalue()
