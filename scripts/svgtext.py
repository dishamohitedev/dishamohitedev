"""Turn text into SVG paths so fonts render correctly inside GitHub README images."""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
_cache = {}
_sub_cache = {}

def _face(name):
    if name not in _cache:
        f = TTFont(os.path.join(FONT_DIR, name))
        _cache[name] = (f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"])
    return _cache[name]

def _subst_maps(name, f, features):
    """Return ordered SingleSubst mapping dicts for the requested OpenType GSUB features."""
    if not features or "GSUB" not in f:
        return ()
    key = (name, tuple(features))
    if key not in _sub_cache:
        gsub = f["GSUB"].table
        wanted = set(features)
        idxs = set()
        if gsub.FeatureList:
            for rec in gsub.FeatureList.FeatureRecord:
                if rec.FeatureTag in wanted:
                    idxs.update(rec.Feature.LookupListIndex)
        maps = []
        for idx in sorted(idxs):
            lk = gsub.LookupList.Lookup[idx]
            for st in lk.SubTable:
                target = st.ExtSubTable if lk.LookupType == 7 else st
                if getattr(target, "LookupType", lk.LookupType) == 1 and hasattr(target, "mapping"):
                    maps.append(target.mapping)
        _sub_cache[key] = tuple(maps)
    return _sub_cache[key]

def _glyph(cmap, sub_maps, ch):
    g = cmap.get(ord(ch)) or ".notdef"
    for m in sub_maps:
        g = m.get(g, g)
    return g

def width(font, s, size, spacing=0.0, features=()):
    f, gs, cmap, upm, hmtx = _face(font)
    sub_maps = _subst_maps(font, f, features)
    w = 0.0
    for ch in s:
        g = _glyph(cmap, sub_maps, ch)
        w += hmtx[g][0] * size / upm + spacing
    return w - (spacing if s else 0)

def text(font, s, size, x, y, fill, anchor="start", spacing=0.0, opacity=None, features=()):
    """Return an SVG <path> for text with baseline at y."""
    f, gs, cmap, upm, hmtx = _face(font)
    sub_maps = _subst_maps(font, f, features)
    total = width(font, s, size, spacing, features=features)
    if anchor == "middle": x -= total / 2
    elif anchor == "end": x -= total
    k = size / upm
    parts, cx = [], x
    for ch in s:
        g = _glyph(cmap, sub_maps, ch)
        pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, cx, y)))
        d = pen.getCommands()
        if d: parts.append(d)
        cx += hmtx[g][0] * k + spacing
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return f'<path fill="{fill}"{op} d="{"".join(parts)}"/>', total
