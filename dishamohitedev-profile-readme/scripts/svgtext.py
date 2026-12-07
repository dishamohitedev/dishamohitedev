"""Turn text into SVG paths so fonts render correctly inside GitHub README images."""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
_cache = {}

def _face(name):
    if name not in _cache:
        f = TTFont(os.path.join(FONT_DIR, name))
        _cache[name] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"])
    return _cache[name]

def width(font, s, size, spacing=0.0):
    f, gs, cmap, upm, hmtx = _face(font)
    w = 0.0
    for ch in s:
        g = cmap.get(ord(ch)) or ".notdef"
        w += hmtx[g][0] * size / upm + spacing
    return w - (spacing if s else 0)

def text(font, s, size, x, y, fill, anchor="start", spacing=0.0, opacity=None):
    """Return an SVG <path> for text with baseline at y."""
    f, gs, cmap, upm, hmtx = _face(font)
    total = width(font, s, size, spacing)
    if anchor == "middle": x -= total / 2
    elif anchor == "end": x -= total
    k = size / upm
    parts, cx = [], x
    for ch in s:
        g = cmap.get(ord(ch)) or ".notdef"
        pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
        d = pen.getCommands()
        if d: parts.append(d)
        cx += hmtx[g][0] * k + spacing
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return f'<path fill="{fill}"{op} d="{"".join(parts)}"/>', total
