"""Build the published site: copy the files listed in site-files.txt into
an output folder and make every one of them as small as possible.

- HTML, CSS, JS and SVG are minified
- Font Awesome is reduced to the icons the page uses: CSS rules and fonts.
  The reduced fonts are renamed, because the SIL OFL reserves the name
  "Font Awesome" for the unmodified fonts
- Questrial is reduced to the characters the page uses
- JPEG and PNG images are recompressed without loss: same pixels

The files in the repository are left untouched and readable.

Requires: tools/requirements.txt
Usage:    python tools/build-site.py [output folder, default _site]
"""
import html
import io
import re
import shutil
import sys
from pathlib import Path

import minify_html
import mozjpeg_lossless_optimization
import rcssmin
import rjsmin
import zopfli
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
FA = "vendor/fontawesome-free"
FA_CSS = f"{FA}/css/all.css"            # readable source of all.min.css
FA_FONTS = {                            # style class -> font file
    "fa-solid": "fa-solid-900.woff2",
    "fa-regular": "fa-regular-400.woff2",
    "fa-brands": "fa-brands-400.woff2",
}
FA_RENAME = {                           # OFL: reserved name -> new name
    "Font Awesome 7 Free": "Zabini Icons",
    "Font Awesome 7 Brands": "Zabini Icons Brands",
}
QUESTRIAL = "fonts/questrial/questrial-latin.woff2"
QUESTRIAL_OUT = "fonts/questrial/questrial-subset.woff2"


# --- CSS parsing (enough for Font Awesome's flat stylesheet) ---------------

def css_blocks(css):
    """Yield (prelude, body) for each top-level block; skip comments."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    i = 0
    while True:
        start = css.find("{", i)
        if start < 0:
            return
        depth, j = 1, start + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        prelude = css[i:start].strip().lstrip("}").strip()
        yield prelude, css[start + 1:j - 1]
        i = j


def split_top(text):
    """Split on commas that are not inside parentheses."""
    parts, depth, cur = [], 0, ""
    for ch in text:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return [p for p in parts + [cur.strip()] if p]


def keep_selector(selector, used):
    """Keep a selector only if every class in it is used by the page."""
    def filter_is(match):
        inner = [s for s in split_top(match.group(1)) if keep_selector(s, used)[0]]
        return f":is({','.join(inner)})" if inner else ":is(.__unused__)"
    selector = re.sub(r":is\(([^()]*)\)", filter_is, selector)
    return all(c in used for c in re.findall(r"\.([\w-]+)", selector)), selector


def filter_css(css, used, fonts):
    out = []
    for prelude, body in css_blocks(css):
        if prelude.startswith("@font-face"):
            family = re.search(r"font-family:\s*\"([^\"]+)\"", body).group(1)
            src = re.search(r"webfonts/([\w.-]+)", body).group(1)
            if family in FA_RENAME and src in fonts:
                out.append(f"@font-face{{{body}}}")
        elif prelude.startswith("@keyframes"):
            continue
        elif prelude.startswith("@"):
            inner = filter_css(body, used, fonts)
            if inner:
                out.append(f"{prelude}{{{inner}}}")
        else:
            kept = [s for keep, s in (keep_selector(s, used)
                                      for s in split_top(prelude)) if keep]
            if kept:
                out.append(f"{','.join(kept)}{{{body}}}")
    return "\n".join(out)


# --- builders ---------------------------------------------------------------

def page_classes(text):
    return {c for attr in re.findall(r'class="([^"]*)"', text) for c in attr.split()}


def page_text(text):
    """Characters a visitor can see, in both cases (CSS may change case)."""
    text = re.sub(r"<(script|style)\b.*?</\1>", "", text, flags=re.S)
    attrs = " ".join(re.findall(r'data-coming-soon="([^"]*)"', text))
    text = html.unescape(re.sub(r"<[^>]*>", " ", text) + " " + attrs)
    return set(text) | set(text.upper()) | set(text.lower()) | {" ", " "}


def subset_font(src, dst, unicodes, rename=None):
    options = subset.Options()
    options.flavor = "woff2"
    options.name_IDs = ["*"]           # keep copyright and license records
    options.name_languages = ["*"]
    font = TTFont(src)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=unicodes)
    subsetter.subset(font)
    if rename:
        old, new = rename
        for record in font["name"].names:
            value = record.toUnicode()
            value = value.replace(old, new)
            value = value.replace(old.replace(" ", ""), new.replace(" ", ""))
            record.string = value
    dst.parent.mkdir(parents=True, exist_ok=True)
    font.save(dst)


def build_font_awesome(out, used):
    css = (ROOT / FA_CSS).read_text(encoding="utf-8")
    banner = re.match(r"/\*!.*?\*/", css, flags=re.S).group(0)
    fonts = {f for cls, f in FA_FONTS.items() if cls in used}
    css = filter_css(css, used, fonts)
    unicodes = {int(h, 16) for h in re.findall(r'--fa:\s*"\\([0-9a-f]+)"', css)}
    for old, new in FA_RENAME.items():
        css = css.replace(f'"{old}"', f'"{new}"').replace(f"'{old}'", f"'{new}'")
    note = ("/*! Reduced to the icons used by this site; the fonts are renamed "
            "as the SIL OFL requires for modified versions. */")
    css = banner + note + rcssmin.cssmin(css)
    target = out / FA / "css/all.min.css"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(css, encoding="utf-8", newline="\n")
    for name in fonts:
        family = next(f for f in FA_RENAME
                      if ("Brands" in f) == ("brands" in name))
        subset_font(ROOT / FA / "webfonts" / name, out / FA / "webfonts" / name,
                    unicodes, rename=(family, FA_RENAME[family]))


def build_questrial(out, chars):
    font = TTFont(ROOT / QUESTRIAL)
    missing = {c for c in chars if ord(c) not in font.getBestCmap() and c.strip()}
    if missing:
        sys.exit(f"Questrial latin has no glyph for: {''.join(sorted(missing))}")
    subset_font(ROOT / QUESTRIAL, out / QUESTRIAL_OUT, {ord(c) for c in chars})
    css = ("@font-face{font-family:'Questrial';font-style:normal;font-weight:400;"
           f"src:url(../{QUESTRIAL_OUT}) format('woff2')}}")
    (out / "css/questrial.css").write_text(css, encoding="utf-8", newline="\n")


def optimize_image(path):
    data = path.read_bytes()
    if path.suffix.lower() in (".jpg", ".jpeg"):
        smaller = mozjpeg_lossless_optimization.optimize(data)
    else:
        image = Image.open(io.BytesIO(data))
        if image.mode == "RGB" and all(
                ImageChops.difference(image.getchannel(0), image.getchannel(i))
                .getbbox() is None for i in (1, 2)):
            buffer = io.BytesIO()
            image.getchannel(0).save(buffer, "PNG")     # grey: same pixels
            data_in = buffer.getvalue()
        else:
            data_in = data
        png = zopfli.ZopfliPNG()
        png.iterations = 30
        smaller = png.optimize(data_in)
    before = Image.open(io.BytesIO(data)).convert("RGBA")
    after = Image.open(io.BytesIO(smaller)).convert("RGBA")
    if ImageChops.difference(before, after).getbbox() is not None:
        sys.exit(f"{path}: optimisation changed the pixels")
    if len(smaller) < len(data):
        path.write_bytes(smaller)


def minify(path):
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8") if suffix in (
        ".html", ".css", ".js", ".svg") else None
    if suffix == ".html":
        text = minify_html.minify(text, minify_css=True, minify_js=True)
    elif suffix == ".css":
        text = rcssmin.cssmin(text, keep_bang_comments=True)
    elif suffix == ".js":
        text = rjsmin.jsmin(text, keep_bang_comments=True)
    elif suffix == ".svg":
        text = re.sub(r">\s+<", "><", text).strip()
    elif suffix in (".jpg", ".jpeg", ".png"):
        optimize_image(path)
    if text is not None:
        path.write_text(text, encoding="utf-8", newline="\n")


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "_site").resolve()
    if out.exists():
        shutil.rmtree(out)
    paths = [p.strip() for p in (ROOT / "site-files.txt").read_text().splitlines()]
    special = {f"{FA}/css/all.min.css", "css/questrial.css"}
    for rel in filter(None, paths):
        if rel in special:
            continue
        src, dst = ROOT / rel, out / rel
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    if f"{FA}/css/all.min.css" in paths:
        build_font_awesome(out, page_classes(index))
    if "css/questrial.css" in paths:
        build_questrial(out, page_text(index))
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        if not path.match("*.min.css"):
            minify(path)
    total_in = total_out = 0
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        rel = path.relative_to(out).as_posix()
        source = ROOT / rel
        size_in = source.stat().st_size if source.exists() else 0
        total_in, total_out = total_in + size_in, total_out + path.stat().st_size
        print(f"{size_in:>9} {path.stat().st_size:>9}  {rel}")
    print(f"{total_in:>9} {total_out:>9}  total")


if __name__ == "__main__":
    main()
