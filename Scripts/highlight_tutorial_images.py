"""Add deterministic SVG annotation layers without altering screenshot pixels."""
from pathlib import Path
import base64
import struct

root = Path(__file__).resolve().parents[1] / 'AirAR/Documentation.docc/Resources/Images'
# Rectangles use the original screenshot's pixel coordinates (x, y, width, height).
regions = {
    'chapter1-1-1-2.png': [(1368, 730, 570, 61), (1368, 858, 570, 56),
                            (1368, 970, 570, 250)],
    'chapter1-1-1-3.png': [(30, 258, 540, 52), (603, 535, 296, 56),
                            (940, 246, 125, 53), (1755, 830, 620, 62)],
    'chapter1-1-2-1.png': [(600, 9, 86, 53), (360, 202, 1428, 45),
                            (360, 534, 1428, 40)],
    'chapter1-2-3-1.png': [(1945, 88, 455, 57), (1335, 1565, 375, 101)],
    'chapter2-4-3-1.png': [(200, 1400, 794, 135), (612, 1582, 427, 150)],
}
# Fractional rectangles extend the same highlighting to stages 3 and 5.
fractional_regions = {
    'chapter1-3-3-1.png': [(0.135, 0.54, 0.73, 0.06)],
    'chapter1-3-3-2.png': [(0.04, 0.435, 0.92, 0.102), (0.36, 0.555, 0.28, 0.045)],
    'chapter2-5-3-1.PNG': [(0.21, 0.45, 0.58, 0.165)],
    'chapter2-5-3-2.PNG': [(0.135, 0.705, 0.73, 0.06)],
    'chapter2-5-3-3.PNG': [(0.20, 0.24, 0.55, 0.19)],
    'chapter2-5-3-4.PNG': [(0.04, 0.085, 0.92, 0.135), (0.31, 0.875, 0.38, 0.07)],
}
for name, boxes in fractional_regions.items():
    raw = (root / name).read_bytes()
    width, height = struct.unpack('>II', raw[16:24])
    regions[name] = [(round(x*width), round(y*height), round(w*width), round(h*height)) for x,y,w,h in boxes]
for name, boxes in regions.items():
    raw = (root / name).read_bytes()
    width, height = struct.unpack('>II', raw[16:24])
    image = base64.b64encode(raw).decode('ascii')
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           f'<image width="{width}" height="{height}" xlink:href="data:image/png;base64,{image}"/>']
    for x, y, w, h in boxes:
        assert x >= 0 and y >= 0 and x+w <= width and y+h <= height, name
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#ff3b30" stroke-width="8"/>')
    svg.append('</svg>')
    (root / (Path(name).stem + '-highlighted.svg')).write_text('\n'.join(svg))
