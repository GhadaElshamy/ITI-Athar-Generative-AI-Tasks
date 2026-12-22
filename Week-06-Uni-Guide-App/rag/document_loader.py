"""Step 2 of the RAG pipeline: extract readable text from an uploaded document.

DOCX is the required format; TXT and PDF (via optional pypdf) are extensions.
The output is a list of "blocks": {"heading": str, "text": str, "page": int | None}
so later stages can keep section / page metadata.
"""
from __future__ import annotations

import io
import os
from typing import BinaryIO

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def _iter_block_items(doc):
    """Yield paragraphs and tables in true document order."""
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, doc)
        elif child.tag.endswith("}tbl"):
            yield Table(child, doc)


def _table_to_lines(table: Table) -> list[str]:
    """Turn each table row into one readable line: 'Col A: x | Col B: y'.

    Keeping the header name next to each value makes a row such as
    'CS301 | Machine Learning | 3 | CS102, STAT201' self-explanatory to the embedder.
    """
    rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in table.rows]
    if not rows:
        return []
    header, body = rows[0], rows[1:]
    if not body:
        return [" | ".join(header)]
    lines = []
    for r in body:
        parts = [f"{h}: {v}" if h else v for h, v in zip(header, r) if v]
        lines.append(" | ".join(parts))
    return lines


def load_docx(file: BinaryIO | str) -> list[dict]:
    doc = Document(file)
    blocks: list[dict] = []
    current_heading = "Introduction"
    buffer: list[str] = []

    def flush():
        if buffer:
            blocks.append({"heading": current_heading, "text": "\n".join(buffer), "page": None})
            buffer.clear()

    for item in _iter_block_items(doc):
        if isinstance(item, Paragraph):
            text = item.text.strip()
            if not text:
                continue
            style = (item.style.name or "").lower() if item.style is not None else ""
            if style.startswith("heading") or style == "title":
                flush()
                current_heading = text
            else:
                buffer.append(text)
        else:
            buffer.extend(_table_to_lines(item))
    flush()
    return blocks


def load_txt(data: bytes) -> list[dict]:
    text = data.decode("utf-8", errors="ignore")
    return [{"heading": "Document", "text": text, "page": None}]


def load_pdf(data: bytes) -> list[dict]:
    try:
        from pypdf import PdfReader
    except ImportError as e:  # optional extension
        raise RuntimeError("PDF support needs `pip install pypdf`.") from e
    reader = PdfReader(io.BytesIO(data))
    blocks = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            blocks.append({"heading": f"Page {i}", "text": text, "page": i})
    return blocks


def load_document(filename: str, data: bytes) -> list[dict]:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".docx":
        return load_docx(io.BytesIO(data))
    if ext == ".txt":
        return load_txt(data)
    if ext == ".pdf":
        return load_pdf(data)
    raise ValueError(f"Unsupported file type: {ext}")
