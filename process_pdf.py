"""Translate the Comment cells of one shop assembly PDF in place.

Usage: python3 process_pdf.py INPUT.pdf [OUTPUT.pdf] [--backend claude|stub|auto]

Detects comment lines per page, translates plain-language English to Spanish (codes/
measurements left verbatim), and writes the Spanish into the white space beside each
comment. Skips pages already translated (idempotent). Pure-code lines are left as-is.
"""
import sys

import fitz

import detect
import place
import translate


def process_doc(doc: "fitz.Document", backend: str = "auto") -> dict:
    """Translate an open PyMuPDF document in place; returns counts. Shared by file + bytes paths."""
    # gather every comment line across pages, then translate in one batch
    per_page: list[list] = []
    all_lines: list[str] = []
    for i in range(len(doc)):
        vals = detect.find_comment_values(doc[i])
        per_page.append(vals)
        all_lines.extend(v.text for v in vals)

    table = translate.translate_lines(all_lines, backend=backend)

    placed = pages_done = skipped = 0
    for i, vals in enumerate(per_page):
        if not vals:
            continue
        if place.already_translated(doc[i]):
            skipped += 1
            continue
        did = False
        for v in vals:
            es = table.get(v.text, v.text)
            if es == v.text:                 # pure code / nothing to translate
                continue
            if place.place_translation(doc[i], v.rect, es):
                placed += 1
                did = True
        pages_done += 1 if did else 0
    return {"pages": len(doc), "comment_pages": sum(1 for v in per_page if v),
            "placed": placed, "pages_written": pages_done, "pages_skipped": skipped}


def process(in_path: str, out_path: str, backend: str = "auto") -> dict:
    doc = fitz.open(in_path)
    stats = process_doc(doc, backend)
    doc.save(out_path, garbage=3, deflate=True)
    return stats


def process_bytes(data: bytes, backend: str = "auto") -> tuple[bytes, dict]:
    """Translate a PDF given as bytes; return (new_bytes, stats). Used by the Drive watcher."""
    doc = fitz.open(stream=data, filetype="pdf")
    stats = process_doc(doc, backend)
    out = doc.tobytes(garbage=3, deflate=True)
    return out, stats


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    backend = "auto"
    for a in sys.argv[1:]:
        if a.startswith("--backend"):
            backend = a.split("=", 1)[1] if "=" in a else "auto"
    if not args:
        sys.exit("usage: process_pdf.py INPUT.pdf [OUTPUT.pdf] [--backend=claude|stub|auto]")
    inp = args[0]
    out = args[1] if len(args) > 1 else inp.rsplit(".", 1)[0] + ".translated.pdf"
    print(process(inp, out, backend), "->", out)
