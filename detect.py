"""Detect the Comment cell value lines in UC shop assembly PDFs.

The four target docs (Outfit, Sort, Drawers, Face Frames) all share one layout:
a bold "Comment" header (font size H), a smaller "Comment" label below it, then the
actual comment value line(s), all smaller than H and centered on the same x as the
label, until the next section header (a line back at size ~H, e.g. "Drawer Box Parts",
"Panel Stock", "Drawer Boxes"). Drawing dimensions that happen to fall between (e.g. a
stray "24") are excluded by a same-column x filter.
"""
from dataclasses import dataclass
import fitz

COL_TOLERANCE = 160      # pt: how far a line's center may sit from the Comment column center
HEADER_RATIO = 0.95      # a line >= H*ratio (and in-column) is the next section header -> stop


@dataclass
class Line:
    text: str
    rect: fitz.Rect
    size: float

    @property
    def cx(self) -> float:
        return (self.rect.x0 + self.rect.x1) / 2


def _lines(page) -> list[Line]:
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            text = " ".join(s["text"] for s in l["spans"]).strip()
            if not text:
                continue
            size = max((s["size"] for s in l["spans"]), default=0.0)
            out.append(Line(text, fitz.Rect(l["bbox"]), size))
    out.sort(key=lambda ln: (round(ln.rect.y0), ln.rect.x0))
    return out


def find_comment_values(page) -> list[Line]:
    """Return the comment value lines on a page (empty list if the Comment cell is blank)."""
    lines = _lines(page)
    comments = [ln for ln in lines if ln.text.strip().lower() == "comment"]
    if not comments:
        return []
    header = max(comments, key=lambda ln: ln.size)      # bold header sets H
    H = header.size
    below = [c for c in comments if c.rect.y0 > header.rect.y0 - 0.5 and c is not header]
    label = min(below, key=lambda ln: ln.rect.y0) if below else header
    start_y = label.rect.y1
    cx = label.cx

    values: list[Line] = []
    for ln in lines:
        if ln.rect.y0 <= start_y:
            continue
        if abs(ln.cx - cx) > COL_TOLERANCE:             # different column (drawing dims) -> ignore
            continue
        if ln.size >= H * HEADER_RATIO:                 # next section header -> stop
            break
        values.append(ln)
    return values
