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

_lnum = {}

def _lining(font):
    """glyph substitutions of the font's 'lnum' (lining figures) feature"""
    if font not in _lnum:
        f = _face(font)[0]; m = {}
        if "GSUB" in f:
            gsub = f["GSUB"].table
            for fr in gsub.FeatureList.FeatureRecord:
                if fr.FeatureTag == "lnum":
                    for li in fr.Feature.LookupListIndex:
                        for st in gsub.LookupList.Lookup[li].SubTable:
                            st = getattr(st, "ExtSubTable", st)
                            if hasattr(st, "mapping"): m.update(st.mapping)
        _lnum[font] = m
    return _lnum[font]

def _glyph(font, ch, lining):
    cmap = _face(font)[2]
    g = cmap.get(ord(ch)) or ".notdef"
    if lining: g = _lining(font).get(g, g)
    return g

def width(font, s, size, spacing=0.0, lining=False):
    f, gs, cmap, upm, hmtx = _face(font)
    w = 0.0
    for ch in s:
        g = _glyph(font, ch, lining)
        w += hmtx[g][0] * size / upm + spacing
    return w - (spacing if s else 0)

def text(font, s, size, x, y, fill, anchor="start", spacing=0.0, opacity=None, lining=False):
    """Return an SVG <path> for text with baseline at y."""
    f, gs, cmap, upm, hmtx = _face(font)
    total = width(font, s, size, spacing, lining)
    if anchor == "middle": x -= total / 2
    elif anchor == "end": x -= total
    k = size / upm
    parts, cx = [], x
    for ch in s:
        g = _glyph(font, ch, lining)
        pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
        d = pen.getCommands()
        if d: parts.append(d)
        cx += hmtx[g][0] * k + spacing
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return f'<path fill="{fill}"{op} d="{"".join(parts)}"/>', total
