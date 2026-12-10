"""Render a specimen to PNG using HarfBuzz shaping (real OpenType features)."""
import sys, json, subprocess
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

_cache = {}
def load(path):
    if path not in _cache:
        tt = TTFont(path)
        face = hb.Face(hb.Blob.from_file_path(path))
        _cache[path] = (tt, hb.Font(face), tt.getGlyphSet(), tt.getGlyphOrder())
    return _cache[path]

def line_svg(path, text, size, x0, y0, feats, color):
    tt, f, gs, order = load(path)
    upm = tt["head"].unitsPerEm
    s = size / upm
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(f, buf, feats)
    out, x = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        pen = SVGPathPen(gs); gs[name].draw(pen)
        d = pen.getCommands()
        if d:
            gx = x0 + (x + pos.x_offset) * s
            gy = y0 - pos.y_offset * s
            out.append(f'<path d="{d}" transform="translate({gx:.2f},{gy:.2f}) scale({s:.5f},{-s:.5f})" fill="{color}"/>')
        x += pos.x_advance
    return "\n".join(out)

def render(spec, out_png, width=1600, bg="#FFFCF0"):
    parts, y = [], 0
    for item in spec:
        if item.get("label"):
            y += 34
            parts.append(f'<text x="40" y="{y}" font-family="DejaVu Sans" font-size="18" fill="#878580">{item["label"]}</text>')
        size = item.get("size", 48)
        y += size * 1.25
        parts.append(line_svg(item["font"], item["text"], size, 40, y, item.get("feats", {}), item.get("color", "#100F0F")))
        y += size * 0.35
    h = int(y + 40)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}"><rect width="100%" height="100%" fill="{bg}"/>' + "\n".join(parts) + "</svg>"
    open(out_png.replace(".png", ".svg"), "w").write(svg)
    subprocess.run(["rsvg-convert", out_png.replace(".png", ".svg"), "-o", out_png], check=True)

if __name__ == "__main__":
    render(json.load(open(sys.argv[1])), sys.argv[2])
