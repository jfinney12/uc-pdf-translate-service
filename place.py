"""Place Spanish text beside each English comment line (Option A): in the white space to the
right (or left, whichever is wider) of the centered comment, shrink-to-fit, in a distinct color.
Idempotent: a page already carrying the Spanish marker color is left untouched.
"""
import fitz

SPANISH_COLOR = (0.05, 0.15, 0.6)   # dark blue marker (also the idempotency signal)
GAP = 12                            # pt gap between English and Spanish
MARGIN = 13                         # pt page-edge margin for the comment cell
MIN_SIZE = 6.0
MAX_SIZE = 11.0
FONT = "helv"


def _fit_size(text: str, max_w: float, max_h: float) -> float:
    size = MAX_SIZE
    while size > MIN_SIZE:
        if (fitz.get_text_length(text, fontname=FONT, fontsize=size) <= max_w
                and size * 1.15 <= max_h):
            return size
        size -= 0.5
    return MIN_SIZE


def place_translation(page, line_rect: fitz.Rect, spanish: str) -> bool:
    """Draw `spanish` beside the comment line at `line_rect`. Returns True if placed."""
    left_edge = page.rect.x0 + MARGIN
    right_edge = page.rect.x1 - MARGIN
    right_avail = right_edge - (line_rect.x1 + GAP)
    left_avail = (line_rect.x0 - GAP) - left_edge

    if right_avail >= left_avail:
        max_w, anchor_x, align_left = right_avail, line_rect.x1 + GAP, True
    else:
        max_w, anchor_x, align_left = left_avail, left_edge, True

    if max_w < 24:                       # genuinely no room on either side
        return False
    size = _fit_size(spanish, max_w, line_rect.height + 2)
    text_w = fitz.get_text_length(spanish, fontname=FONT, fontsize=size)
    x = anchor_x if align_left else anchor_x
    if not align_left:
        x = anchor_x - text_w
    # baseline: vertically center on the English line
    y = line_rect.y1 - (line_rect.height - size) / 2 - size * 0.18
    page.insert_text((x, y), spanish, fontname=FONT, fontsize=size, color=SPANISH_COLOR)
    return True


def already_translated(page) -> bool:
    """Detect our blue marker text so re-runs don't double-translate."""
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                c = s.get("color", 0)
                r, g, bl = (c >> 16) & 255, (c >> 8) & 255, c & 255
                if abs(r - 13) < 12 and abs(g - 38) < 12 and abs(bl - 153) < 18:
                    return True
    return False
