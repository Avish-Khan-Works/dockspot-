"""Turn the map in a DockSpot HTML report into a PNG for the README.

Handles only the shapes DockSpot draws (rect, circle, line, text). Needs Pillow.
Usage: python scripts/svg_to_png.py docs/example_report.html docs/example_map.png
"""

import colorsys
import re
import sys

from PIL import Image, ImageDraw, ImageFont

SCALE = 2


def colour(value):
    m = re.match(r"hsl\((\d+),(\d+)%,(\d+)%\)", value)
    if m:
        h, s, l = (int(x) for x in m.groups())
        r, g, b = colorsys.hls_to_rgb(h / 360, l / 100, s / 100)
        return tuple(round(x * 255) for x in (r, g, b))
    return value


def attrs(tag):
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))


def main(src, dst):
    page = open(src, encoding="utf-8").read()
    svg = re.search(r"<svg.*?</svg>", page, re.S).group(0)
    head = attrs(re.match(r"<svg[^>]*>", svg).group(0))
    w, h = int(head["width"]), int(head["height"])
    img = Image.new("RGB", (w * SCALE, h * SCALE), "white")
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=11 * SCALE)
    for m in re.finditer(r"<(rect|circle|line|text)([^>]*)>([^<]*)", svg):
        kind, a, inner = m.group(1), attrs(m.group(2)), m.group(3)
        f = lambda k: float(a[k]) * SCALE  # noqa: E731
        if a.get("visibility") == "hidden":
            continue
        if kind == "rect":
            d.rectangle([f("x"), f("y"), f("x") + f("width") - 1, f("y") + f("height") - 1],
                        fill=colour(a["fill"]))
        elif kind == "circle":
            r = f("r")
            d.ellipse([f("cx") - r, f("cy") - r, f("cx") + r, f("cy") + r],
                      fill=colour(a["fill"]), outline=a.get("stroke"),
                      width=int(float(a.get("stroke-width", 0)) * SCALE))
        elif kind == "line":
            d.line([f("x1"), f("y1"), f("x2"), f("y2")], fill=a["stroke"],
                   width=int(float(a["stroke-width"]) * SCALE))
        elif kind == "text":
            d.text((f("x"), f("y") - 4 * SCALE), inner, fill=a["fill"], font=font, anchor="mm")
    img.save(dst)


if __name__ == "__main__":
    main(*sys.argv[1:3])
