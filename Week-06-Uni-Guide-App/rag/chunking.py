"""Step 3-4: split text into meaningful chunks and keep metadata.

Strategy: blocks already follow the document's headings, so each section is
kept together when it is small. Long sections are split on paragraph/line
boundaries into ~max_chars pieces with a small overlap so facts that straddle
a boundary are not lost. Every chunk is prefixed with its heading so the
embedding "knows" which section it belongs to.
"""
from __future__ import annotations


def _split_long(text: str, max_chars: int, overlap_lines: int) -> list[str]:
    lines = [l for l in text.split("\n") if l.strip()]
    pieces, current, size = [], [], 0
    for line in lines:
        if current and size + len(line) > max_chars:
            pieces.append("\n".join(current))
            current = current[-overlap_lines:] if overlap_lines else []
            size = sum(len(l) for l in current)
        current.append(line)
        size += len(line) + 1
    if current:
        pieces.append("\n".join(current))
    return pieces


def chunk_blocks(blocks: list[dict], source: str, max_chars: int = 900, overlap_lines: int = 1) -> list[dict]:
    chunks: list[dict] = []
    for block in blocks:
        text = block["text"].strip()
        if not text:
            continue
        pieces = [text] if len(text) <= max_chars else _split_long(text, max_chars, overlap_lines)
        for piece in pieces:
            chunks.append(
                {
                    "id": len(chunks),
                    "text": f"{block['heading']}\n{piece}",
                    "source": source,
                    "section": block["heading"],
                    "page": block.get("page"),
                }
            )
    return chunks
