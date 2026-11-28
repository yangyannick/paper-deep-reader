#!/usr/bin/env python3
"""Assemble a self-contained single-file HTML monograph from body HTML, SVGs, and skill assets.

Includes safe zero-dependency CSS minification and SVG coordinate/whitespace optimization
for fast page load and low DOM memory footprint.

Usage:
  python scripts/assemble_html.py \
    --title "Paper Title — Deep Reading" \
    --body workdir/body.html \
    --out output/paper-deep-read.html \
    --frag WIDGET_1=workdir/widget1.html \
    --svg SVG_PLOT1=workdir/plot1.svg \
    --img IMG_FIG1=workdir/crops/fig1.png \
    --extra-css workdir/widget1.css \
    --extra-js workdir/widget1.js \
    [--cdn-katex] [--no-minify]
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import html
import io
import re
import time
import urllib.request
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    Image = None

SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_ROOT / "assets"
BUNDLED_KATEX_DIR = ASSETS_DIR / "katex"
KATEX_VERSION = "0.16.11"
KATEX_CDN = f"https://cdn.jsdelivr.net/npm/katex@{KATEX_VERSION}/dist"
KATEX_MIRRORS = [
    f"https://cdn.jsdelivr.net/npm/katex@{KATEX_VERSION}/dist",
    f"https://s4.zstatic.net/ajax/libs/KaTeX/{KATEX_VERSION}",
    f"https://cdn.bootcdn.net/ajax/libs/KaTeX/{KATEX_VERSION}",
    f"https://cdnjs.cloudflare.com/ajax/libs/KaTeX/{KATEX_VERSION}",
    f"https://unpkg.com/katex@{KATEX_VERSION}/dist",
]
DEFAULT_KATEX_CACHE = Path.home() / ".cache" / "paper-deep-reader" / f"katex-{KATEX_VERSION}"

AUTO_RENDER_CALL = (
    "renderMathInElement(document.body, {"
    "delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],"
    "ignoredTags:['script','noscript','style','textarea','pre','code','svg'],"
    "throwOnError:false});"
)

_FLOAT_RE = re.compile(r"(-?\d+\.\d{3,})")


def _round_svg_attr_floats(match: re.Match) -> str:
    attr_name, quote, val = match.group(1), match.group(2), match.group(3)

    def _fmt(m: re.Match) -> str:
        num = f"{float(m.group(1)):.2f}".rstrip("0").rstrip(".")
        return "0" if num == "-0" else num

    return f"{attr_name}={quote}{_FLOAT_RE.sub(_fmt, val)}{quote}"


def minify_css(css_text: str) -> str:
    """Safe zero-dependency CSS minifier preserving strings and calc() spacing."""
    strings: list[str] = []

    def _stash(m: re.Match) -> str:
        strings.append(m.group(0))
        return f"__CSS_STR_{len(strings) - 1}__"

    s = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', _stash, css_text)
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([{}:;,>~])\s*", r"\1", s)
    s = s.replace(";}", "}")
    # Restore space after ':' inside media queries/selectors where safe and restore stashed strings
    for i, raw in enumerate(strings):
        s = s.replace(f"__CSS_STR_{i}__", raw)
    return s.strip()


def clean_and_prefix_svg(svg_text: str, prefix: str, optimize: bool = True) -> str:
    if "<svg" in svg_text:
        svg_text = svg_text[svg_text.find("<svg"):]
    svg_text = re.sub(r"<metadata>.*?</metadata>", "", svg_text, flags=re.S)
    svg_text = re.sub(r"<!--.*?-->", "", svg_text, flags=re.S)

    ids = set(re.findall(r'\bid="([^"]+)"', svg_text))
    for old_id in sorted(ids, key=len, reverse=True):
        if old_id.startswith(prefix):
            continue
        new_id = f"{prefix}{old_id}"
        svg_text = svg_text.replace(f'id="{old_id}"', f'id="{new_id}"')
        svg_text = svg_text.replace(f"url(#{old_id})", f"url(#{new_id})")
        svg_text = svg_text.replace(f'href="#{old_id}"', f'href="#{new_id}"')
        svg_text = svg_text.replace(f'xlink:href="#{old_id}"', f'xlink:href="#{new_id}"')

    def _normalize_svg_open(m: re.Match) -> str:
        attrs = re.sub(r'\s+(?:width|height)="[^"]*"', "", m.group(1))
        return f'<svg{attrs} width="100%">'

    svg_text = re.sub(r"<svg([^>]*)>", _normalize_svg_open, svg_text, count=1)

    if optimize:
        # Round excessive 3+ decimal coordinate floats in geometric attrs (cuts Matplotlib SVG bloat 30-50%)
        svg_text = re.sub(
            r'\b(d|points|x|y|x1|y1|x2|y2|cx|cy|r|rx|ry|width|height|transform)=(["\'])([^"\']+)\2',
            _round_svg_attr_floats,
            svg_text,
        )
        # Collapse inter-tag newlines/indentation without touching <text> content
        svg_text = re.sub(r">\s*\n\s*<", "><", svg_text)

    return svg_text.strip()


def encode_image_data_uri(img_path: Path, optimize: bool = True) -> str:
    """Read a raster image (PNG/JPG/WebP) and return a compact base64 data URI."""
    raw = img_path.read_bytes()
    ext = img_path.suffix.lower().lstrip(".")
    mime_map = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}
    mime = mime_map.get(ext, "image/png")

    if optimize and Image is not None and ext in ("png", "bmp", "tif", "tiff") and len(raw) > 180_000:
        try:
            with Image.open(io.BytesIO(raw)) as im:
                # Prefer sharp high-quality WebP when substantially smaller than raw PNG
                webp_buf = io.BytesIO()
                im.save(webp_buf, format="WEBP", quality=88, method=4)
                webp_bytes = webp_buf.getvalue()
                if len(webp_bytes) < len(raw) * 0.78:
                    raw, mime = webp_bytes, "image/webp"
                else:
                    png_buf = io.BytesIO()
                    im.save(png_buf, format="PNG", optimize=True)
                    png_bytes = png_buf.getvalue()
                    if len(png_bytes) < len(raw):
                        raw, mime = png_bytes, "image/png"
        except Exception:
            pass

    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def replace_asset_token(body_html: str, token: str, payload: str) -> tuple[str, bool]:
    bare = token.strip("@").strip()
    primary = token if token.startswith("@@") else f"@@{bare}@@"
    if primary in body_html:
        return body_html.replace(primary, payload), True
    # Graceful fallback if caller wrote HTML comment token <!-- TOKEN -->
    comment_re = re.compile(rf"<!--\s*{re.escape(bare)}\s*-->")
    if comment_re.search(body_html):
        return comment_re.sub(lambda _: payload, body_html), True
    return body_html, False


_PREFERRED_MIRROR: list[str] = []


def _download_if_missing(rel_path: str, dest: Path) -> bytes:
    if dest.exists() and dest.stat().st_size > 0:
        return dest.read_bytes()
    dest.parent.mkdir(parents=True, exist_ok=True)
    ordered = list(_PREFERRED_MIRROR) + [m for m in KATEX_MIRRORS if m not in _PREFERRED_MIRROR]
    last_err = None
    for base in ordered:
        url = f"{base}/{rel_path}"
        for attempt in range(2):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "paper-deep-reader/1.4.0"})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = resp.read()
                if data:
                    dest.write_bytes(data)
                    if not _PREFERRED_MIRROR or _PREFERRED_MIRROR[0] != base:
                        _PREFERRED_MIRROR[:] = [base]
                    return data
            except Exception as exc:
                last_err = exc
                time.sleep(0.3 * (attempt + 1))
    raise RuntimeError(
        f"Failed to download KaTeX asset '{rel_path}' from all mirrors ({last_err}). "
        f"Provide a pre-populated directory via --katex-cache or omit --offline-katex."
    )


def build_offline_katex_bundle(cache_dir: Path) -> tuple[str, str]:
    """Download/cache KaTeX once and inline WOFF2-only CSS + JS for compact 100% air-gapped HTML."""
    css_bytes = _download_if_missing("katex.min.css", cache_dir / "katex.min.css")
    js_bytes = _download_if_missing("katex.min.js", cache_dir / "katex.min.js")
    ar_bytes = _download_if_missing("contrib/auto-render.min.js", cache_dir / "contrib" / "auto-render.min.js")

    css_text = css_bytes.decode("utf-8")
    css_text = re.sub(
        r",url\(fonts/[^)]+\.(?:woff|ttf)\)format\([^)]+\)",
        "",
        css_text,
    )

    woff2_names = sorted(set(re.findall(r"url\(fonts/([^)]+\.woff2)\)", css_text)))
    with ThreadPoolExecutor(max_workers=6) as pool:
        font_data = list(
            pool.map(lambda fn: (fn, _download_if_missing(f"fonts/{fn}", cache_dir / "fonts" / fn)), woff2_names)
        )
    for fname, fbytes in font_data:
        b64 = base64.b64encode(fbytes).decode("ascii")
        css_text = css_text.replace(f"url(fonts/{fname})", f"url(data:font/woff2;base64,{b64})")

    head_block = f"  <style data-katex-offline>\n{css_text}\n  </style>"
    js_block = (
        f"  <script data-katex-offline>\n{js_bytes.decode('utf-8')}\n"
        f"{ar_bytes.decode('utf-8')}\n"
        f"document.addEventListener('DOMContentLoaded', function() {{ {AUTO_RENDER_CALL} }});\n"
        f"  </script>"
    )
    return head_block, js_block


def main() -> None:
    ap = argparse.ArgumentParser(description="Assemble standalone Warm Paper Morandi HTML monograph.")
    ap.add_argument("--title", required=True, help="HTML document <title>.")
    ap.add_argument("--lang", default="zh-CN", help="HTML lang attribute (default: zh-CN).")
    ap.add_argument("--body", required=True, help="Path to HTML body fragment (content inside <body>).")
    ap.add_argument("--out", required=True, help="Output standalone HTML path.")
    ap.add_argument("--frag", action="append", default=[], help="HTML fragment token replacement as TOKEN=path/to/frag.html (replaces @@TOKEN@@; repeatable).")
    ap.add_argument("--svg", action="append", default=[], help="SVG token replacement as TOKEN=path/to/file.svg (replaces @@TOKEN@@).")
    ap.add_argument("--img", action="append", default=[], help="Raster image data-URI replacement as TOKEN=path/to/crop.png (replaces @@TOKEN@@, auto-optimizes large PNGs).")
    ap.add_argument("--extra-css", action="append", default=[], help="Optional path to page/widget-specific incremental CSS (repeatable).")
    ap.add_argument("--extra-js", action="append", default=[], help="Optional path to page/widget-specific JS (repeatable).")
    ap.add_argument(
        "--offline-katex",
        action="store_true",
        help="Inline offline KaTeX JS/CSS and WOFF2 fonts (default behavior; kept for backward compatibility).",
    )
    ap.add_argument(
        "--cdn-katex",
        action="store_true",
        help="Use external CDN KaTeX links instead of bundled offline KaTeX (smaller file size for hosted demos).",
    )
    ap.add_argument(
        "--katex-cache",
        help=f"Optional KaTeX directory override (default: bundled assets/katex/ or {DEFAULT_KATEX_CACHE}).",
    )
    ap.add_argument("--no-minify", action="store_true", help="Disable CSS/SVG whitespace & float optimization.")
    args = ap.parse_args()

    theme_css = (ASSETS_DIR / "theme-morandi.css").read_text(encoding="utf-8")
    widgets_js = (ASSETS_DIR / "widgets.js").read_text(encoding="utf-8")
    body_html = Path(args.body).read_text(encoding="utf-8")

    extra_css_parts = [Path(p).read_text(encoding="utf-8") for p in args.extra_css if p]
    extra_js_parts = [Path(p).read_text(encoding="utf-8") for p in args.extra_js if p]
    extra_css = "\n\n".join(part.strip() for part in extra_css_parts if part.strip())
    extra_js = "\n;\n".join(part.strip() for part in extra_js_parts if part.strip())

    optimize = not args.no_minify
    if optimize:
        theme_css = minify_css(theme_css)
        if extra_css.strip():
            extra_css = minify_css(extra_css)

    unmatched_tokens: list[str] = []
    for spec in args.frag:
        if "=" not in spec:
            raise ValueError(f"--frag must be TOKEN=PATH, got: {spec}")
        token, frag_path = spec.split("=", 1)
        frag_html = Path(frag_path).read_text(encoding="utf-8").strip()
        body_html, matched = replace_asset_token(body_html, token, frag_html)
        if not matched:
            unmatched_tokens.append(token)
    for idx, spec in enumerate(args.svg, start=1):
        if "=" not in spec:
            raise ValueError(f"--svg must be TOKEN=PATH, got: {spec}")
        token, svg_path = spec.split("=", 1)
        prefix = f"s{idx}_"
        cleaned = clean_and_prefix_svg(Path(svg_path).read_text(encoding="utf-8"), prefix, optimize=optimize)
        body_html, matched = replace_asset_token(body_html, token, cleaned)
        if not matched:
            unmatched_tokens.append(token)

    for spec in args.img:
        if "=" not in spec:
            raise ValueError(f"--img must be TOKEN=PATH, got: {spec}")
        token, img_path = spec.split("=", 1)
        data_uri = encode_image_data_uri(Path(img_path), optimize=optimize)
        body_html, matched = replace_asset_token(body_html, token, data_uri)
        if not matched:
            unmatched_tokens.append(token)

    if unmatched_tokens:
        print(f"WARN: Unmatched asset token(s) not found in body HTML: {unmatched_tokens}")

    use_offline = not args.cdn_katex
    katex_body_js = ""
    if use_offline:
        if args.katex_cache:
            katex_dir = Path(args.katex_cache).expanduser().resolve()
        elif (BUNDLED_KATEX_DIR / "katex.min.css").exists():
            katex_dir = BUNDLED_KATEX_DIR
        else:
            katex_dir = DEFAULT_KATEX_CACHE
        try:
            katex_head, katex_body_js = build_offline_katex_bundle(katex_dir)
        except Exception as exc:
            print(f"WARN: Offline KaTeX unavailable ({exc}); falling back to CDN links.")
            use_offline = False
    if not use_offline:
        katex_head = (
            f'  <link rel="stylesheet" href="{KATEX_CDN}/katex.min.css">\n'
            f'  <script defer src="{KATEX_CDN}/katex.min.js"></script>\n'
            f'  <script defer src="{KATEX_CDN}/contrib/auto-render.min.js"\n'
            f'    onload="{AUTO_RENDER_CALL}"></script>'
        )

    css_joined = f"{theme_css}\n{extra_css}" if extra_css.strip() else theme_css
    page = (
        f"<!DOCTYPE html>\n"
        f'<html lang="{args.lang}">\n'
        f"<head>\n"
        f'  <meta charset="UTF-8" />\n'
        f'  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"  <title>{html.escape(args.title)}</title>\n"
        f"{katex_head}\n"
        f"  <style>\n{css_joined}\n  </style>\n"
        f"</head>\n"
        f"<body>\n"
        f"{body_html}\n"
        + (f"{katex_body_js}\n" if katex_body_js else "")
        + f"  <script>\n{widgets_js}\n  </script>\n"
        + (f"  <script>\n{extra_js}\n  </script>\n" if extra_js.strip() else "")
        + "</body>\n</html>\n"
    )

    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    mode = "offline-katex" if use_offline else "cdn-katex"
    print(f"ASSEMBLED_OK | {out_path} ({len(page.encode('utf-8')):,} bytes, {mode})")


if __name__ == "__main__":
    main()
