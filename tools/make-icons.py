"""Generate the site icons from the "Z" of the Questrial font.

White Z on black, the colours of the site. The large icons (Apple touch
icon, GitHub organisation avatar) also carry the thin white frame of the
site's buttons; the small ones (favicon) leave it out to stay crisp.

Requires: fonttools, brotli, pillow
Usage:    python tools/make-icons.py   (from the repository root)
"""
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts/questrial/questrial-latin.woff2"
SIZE = 512             # design grid
GLYPH_HEIGHT = 0.50    # Z height as a fraction of the icon (framed icons)
SMALL_HEIGHT = 0.72    # Z height for the unframed favicon
SMALL_STROKE = 0.035   # extra stroke that thickens the thin Z when small
FRAME_INSET = 0.12     # frame position as a fraction of the icon
FRAME_WIDTH = 0.025    # frame stroke as a fraction of the icon


class PolygonPen(BasePen):
    """Flattens the glyph outline into polygons for Pillow."""

    def __init__(self, glyphset, steps=24):
        super().__init__(glyphset)
        self.steps = steps
        self.polygons = []

    def _moveTo(self, pt):
        self.polygons.append([pt])

    def _lineTo(self, pt):
        self.polygons[-1].append(pt)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.polygons[-1][-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            mt = 1 - t
            self.polygons[-1].append(tuple(
                mt**3 * a + 3 * mt**2 * t * b + 3 * mt * t**2 * c + t**3 * d
                for a, b, c, d in zip(p0, p1, p2, p3)))

    def _closePath(self):
        pass


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def glyph_transform(font, height):
    """Scale and flip the Z so that it is centred in the design grid."""
    glyphset = font.getGlyphSet()
    name = font.getBestCmap()[ord("Z")]
    bounds = BoundsPen(glyphset)
    glyphset[name].draw(bounds)
    x0, y0, x1, y1 = bounds.bounds
    scale = SIZE * height / (y1 - y0)
    dx = SIZE / 2 - (x0 + x1) / 2 * scale
    dy = SIZE / 2 + (y0 + y1) / 2 * scale
    return glyphset, name, (scale, 0, 0, -scale, dx, dy)


def style(frame):
    """Glyph height and extra stroke for the framed or the small icon."""
    return (GLYPH_HEIGHT, 0) if frame else (SMALL_HEIGHT, SMALL_STROKE)


def svg(font, frame):
    height, stroke = style(frame)
    glyphset, name, transform = glyph_transform(font, height)
    pen = SVGPathPen(glyphset, ntos=num)
    glyphset[name].draw(TransformPen(pen, transform))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}">',
        f'<rect width="{SIZE}" height="{SIZE}" fill="#000"/>',
    ]
    if frame:
        inset, width = SIZE * FRAME_INSET, SIZE * FRAME_WIDTH
        side = SIZE - 2 * inset
        parts.append(
            f'<rect x="{inset:g}" y="{inset:g}" width="{side:g}" height="{side:g}" '
            f'fill="none" stroke="#fff" stroke-width="{width:g}"/>')
    outline = (f' stroke="#fff" stroke-width="{num(SIZE * stroke)}" stroke-linejoin="round"'
               if stroke else "")
    parts.append(f'<path fill="#fff"{outline} d="{pen.getCommands()}"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def png(font, frame, size, supersample=8):
    big = size * supersample
    k = big / SIZE
    image = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(image)
    if frame:
        inset, width = SIZE * FRAME_INSET * k, SIZE * FRAME_WIDTH * k
        half = width / 2
        draw.rectangle([inset - half, inset - half, big - inset + half - 1,
                        big - inset + half - 1], fill=255)
        draw.rectangle([inset + half, inset + half, big - inset - half - 1,
                        big - inset - half - 1], fill=0)
    height, stroke = style(frame)
    glyphset, name, (a, b, c, d, e, f) = glyph_transform(font, height)
    pen = PolygonPen(glyphset)
    glyphset[name].draw(TransformPen(pen, (a * k, b, c, d * k, e * k, f * k)))
    for polygon in pen.polygons:
        draw.polygon(polygon, fill=255)
        if stroke:
            width = round(SIZE * stroke * k)
            draw.line(polygon + polygon[:1], fill=255, width=width, joint="curve")
    mask = image.resize((size, size), Image.LANCZOS)
    return Image.merge("RGB", (mask, mask, mask))


def main():
    font = TTFont(FONT)
    img = ROOT / "img"
    (img / "icon.svg").write_text(svg(font, frame=False), encoding="utf-8")
    (img / "icon-framed.svg").write_text(svg(font, frame=True), encoding="utf-8")
    png(font, True, 180).save(img / "apple-touch-icon.png", optimize=True)
    png(font, True, 512).save(img / "icon-512.png", optimize=True)
    small = [png(font, False, s) for s in (16, 32, 48)]
    small[-1].save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)],
                   append_images=small[:-1])


if __name__ == "__main__":
    main()
