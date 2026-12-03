"""
build_standalone.py — versión autocontenida (un único .html que funciona sin conexión)
de promo-certificaciones-seminarios/index.html.

Incrusta:
  · ../assets/css/corporate.css y ../assets/js/navigation.js (inline).
  · Roboto 400/500/700 (latin + latin-ext, woff2 variable) como base64.
  · Font Awesome 6.5.1 (CSS + webfont solid; el deck solo usa fa-solid) como base64.
  · Todas las imágenes referenciadas con src="…" (logos, QR, foto IA, GIF de Analítica).

Las fuentes salen de las copias locales del repo (brainstorming-hub/assets), misma versión
que los CDN del deck, así que el build no necesita red.

Salida: promo-certificaciones-seminarios/index-standalone.html

Uso: python3 -I promo-certificaciones-seminarios/.tools/build_standalone.py
"""
from __future__ import annotations

import base64
import json
import mimetypes
import re
import sys
from pathlib import Path

DECK = Path(__file__).resolve().parent.parent
REPO = DECK.parent
ASSETS = REPO / "assets"
FONT_SRC = REPO / "brainstorming-hub" / "assets"
INDEX = DECK / "index.html"
OUT_HTML = DECK / "index-standalone.html"

ROBOTO_RANGES = {
    "roboto-latin-ext.woff2": "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF",
    "roboto-latin.woff2": "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD",
}
ROBOTO_WEIGHTS = (400, 500, 700)


def log(event: str, **fields) -> None:
    print(json.dumps({"event": event, **fields}, ensure_ascii=False), file=sys.stderr)


def data_uri(path: Path) -> str:
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix == ".woff2":
        mime = "font/woff2"
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    log("embed", file=str(path.relative_to(REPO)), kb=path.stat().st_size // 1024)
    return f"data:{mime};base64,{payload}"


def roboto_css() -> str:
    """Un @font-face por peso (mismo woff2 variable): un rango 400–700 cambiaría la
    selección de peso respecto a Google Fonts."""
    blocks = []
    for name, ranges in ROBOTO_RANGES.items():
        uri = data_uri(FONT_SRC / "fonts" / name)
        for weight in ROBOTO_WEIGHTS:
            blocks.append(
                "@font-face{font-family:'Roboto';font-style:normal;"
                f"font-weight:{weight};font-display:swap;"
                f"src:url({uri}) format('woff2');unicode-range:{ranges};}}"
            )
    return "\n".join(blocks)


def font_awesome_css() -> str:
    """Font Awesome con la webfont solid incrustada; regular, brands y v4 fuera (no se usan)."""
    css = (FONT_SRC / "fontawesome" / "all.min.css").read_text(encoding="utf-8")
    solid = data_uri(FONT_SRC / "webfonts" / "fa-solid-900.woff2")

    def rewrite_src(match: re.Match) -> str:
        if "fa-solid-900.woff2" in match.group(0):
            return f'src:url({solid}) format("woff2")'
        return "src:local('none')"

    return re.sub(r"src:url\([^;}]*", rewrite_src, css)


def inline_images(html: str) -> str:
    cache: dict[str, str] = {}

    def repl(match: re.Match) -> str:
        rel = match.group(1)
        if rel not in cache:
            path = (DECK / rel).resolve()
            if not path.is_file():
                raise RuntimeError(f"image not found: {rel}")
            cache[rel] = data_uri(path)
        return f'src="{cache[rel]}"'

    return re.sub(r'src="((?!data:|https?:)[^"]+\.(?:png|jpe?g|gif|svg|webp))"', repl, html)


def build() -> None:
    html = INDEX.read_text(encoding="utf-8")
    corporate = (ASSETS / "css" / "corporate.css").read_text(encoding="utf-8")
    navigation = (ASSETS / "js" / "navigation.js").read_text(encoding="utf-8")

    replacements = [
        (r'\s*<link rel="preconnect"[^>]*>', ""),
        (r'<link href="https://fonts\.googleapis\.com/[^"]*" rel="stylesheet">',
         f"<style>\n{roboto_css()}\n</style>"),
        (r'<link rel="stylesheet" href="https://cdnjs\.cloudflare\.com/ajax/libs/font-awesome/[^"]*">',
         f"<style>\n{font_awesome_css()}\n</style>"),
        (r'<link rel="stylesheet" href="\.\./assets/css/corporate\.css">',
         f"<style>\n{corporate}\n</style>"),
        (r'<script src="\.\./assets/js/navigation\.js"></script>',
         f"<script>\n{navigation}\n</script>"),
    ]
    for pattern, repl in replacements:
        html, n = re.subn(pattern, lambda _m, r=repl: r, html)
        if n == 0:
            raise RuntimeError(f"pattern not found in index.html: {pattern}")

    html = inline_images(html)

    # Solo se permiten enlaces navegables (<a href>) externos; nada que cargue recursos.
    leftovers = re.findall(r'(?:<link[^>]*href|src)="(?!data:)[^"]*"|url\((?!data:|#)[^)]*\)', html)
    if leftovers:
        raise RuntimeError(f"external references left: {leftovers[:5]}")

    OUT_HTML.write_text(html, encoding="utf-8")
    log("done", output=str(OUT_HTML.relative_to(REPO)), kb=OUT_HTML.stat().st_size // 1024)


if __name__ == "__main__":
    build()
