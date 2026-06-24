"""English->Spanish translation for comment lines, leaving part/product codes verbatim.

A "code-like" token (RTKR, UBPO-11SC, CDM-WBMD50, PEG-16, RDWR ...) is left exactly as-is;
only the plain-language words around it are translated. Pure measurements (33 1/4, 1 1/2in)
are also preserved. Backend is pluggable: 'claude' (production) or 'stub' (offline tests).
"""
import os
import re

# A token is code-like if it is all upper-case letters/digits/hyphens, length >= 2,
# and is not an ordinary word (we treat any all-caps A-Z0-9(-) run as a code).
_CODE = re.compile(r"^[A-Z0-9]+(?:[-/][A-Z0-9]+)*$")
_HAS_LETTER = re.compile(r"[A-Za-z]")


def is_code(token: str) -> bool:
    t = token.strip(".,:;()")
    if len(t) < 2 or not _HAS_LETTER.search(t):
        return False
    return bool(_CODE.match(t)) and t.upper() == t


def translatable(line: str) -> bool:
    """True if a line has at least one ordinary (non-code, alphabetic) word worth translating."""
    for tok in line.split():
        if _HAS_LETTER.search(tok) and not is_code(tok):
            return True
    return False


# ---------------------------------------------------------------- backends
def _stub(lines: list[str]) -> dict[str, str]:
    """Offline dictionary for the phrases seen in sample data (for tests/demo only)."""
    d = {
        "Blind panel": "Panel ciego",
        "Shelf support": "Soporte de estante",
        "Mid stile to floor with return": "Montante central al piso con retorno",
        "No stretchers": "Sin travesaños",
        "DW Stretcher": "Travesaño LV",
        "Loose DW Appl Panel": "Panel de electrodoméstico LV suelto",
        "And DW Toe Skin": "Y zócalo de LV",
        "Drawer fronts OL 15/16 at mullion": "Frentes de cajón SE 15/16 en el parteluz",
        "2 - PEG-16 Peg drawer inserts": "2 - PEG-16 insertos de clavija para cajón",
        "Install 2 front to back dividers in both drawers":
            "Instalar 2 divisores de adelante hacia atrás en ambos cajones",
        "33 1/4 mid stile to floor with return": "33 1/4 montante central al piso con retorno",
        "Left shaker panel end": "Extremo de panel shaker izquierdo",
        "Install drawer stretchers": "Instalar travesaños de cajón",
        "Vertical dividers": "Divisores verticales",
        "Right shaker panel end": "Extremo de panel shaker derecho",
        "Cabinet on the left": "Gabinete a la izquierda",
        "Left Flat Panel End": "Extremo de panel plano izquierdo",
        "Loose right finished back": "Espalda acabada derecha suelta",
        "1 1/2in thick unfinished back": "Espalda sin acabar de 1 1/2in de grosor",
        "Removable floor recessed like normal": "Piso removible empotrado como normal",
        "Do not attach removable floor": "No fijar el piso removible",
        "Install cleats for removable floor": "Instalar listones para el piso removible",
    }
    return {ln: d.get(ln, ln) for ln in lines}


def _claude(lines: list[str]) -> dict[str, str]:
    """Translate via the Anthropic API. Requires ANTHROPIC_API_KEY and the `anthropic` SDK."""
    import json
    import anthropic

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    sys = (
        "You translate cabinet-shop assembly notes from English to Mexican Spanish for "
        "shop-floor workers. Rules: keep part/product codes and measurements EXACTLY as-is "
        "(e.g. RTKR, UBPO-11SC, PEG-16, 33 1/4, 1 1/2in); translate only plain-language words; "
        "keep it short and imperative. Return a JSON object mapping each input line to its "
        "Spanish translation, nothing else."
    )
    msg = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=2000,
        system=sys,
        messages=[{"role": "user", "content": json.dumps(lines, ensure_ascii=False)}],
    )
    text = msg.content[0].text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    return json.loads(text)


def translate_lines(lines: list[str], backend: str = "auto") -> dict[str, str]:
    """Map each input line -> Spanish. Lines with no translatable words are returned unchanged."""
    todo = sorted({ln for ln in lines if translatable(ln)})
    passthrough = {ln: ln for ln in lines if ln not in todo}
    if not todo:
        return passthrough
    if backend == "auto":
        backend = "claude" if os.environ.get("ANTHROPIC_API_KEY") else "stub"
    out = _claude(todo) if backend == "claude" else _stub(todo)
    # ensure every line is present
    for ln in todo:
        out.setdefault(ln, ln)
    out.update(passthrough)
    return out
