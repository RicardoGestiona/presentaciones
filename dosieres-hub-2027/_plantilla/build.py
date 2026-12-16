#!/usr/bin/env python3
"""Build the Hub TD ecityclic 2027 training dossiers.

Each course lives in <course>/dosier.json (content, Catalan) and is rendered to
<course>/index.html with the shared template (_plantilla/dosier.css + dosier.js).
Teacher bios are shared in _plantilla/docents.json.

Usage (from anywhere; the local venv provides segno for the PDF QR codes):
    python3 -m venv dosieres-hub-2027/_plantilla/.venv
    dosieres-hub-2027/_plantilla/.venv/bin/pip install -r dosieres-hub-2027/_plantilla/requirements.txt
    dosieres-hub-2027/_plantilla/.venv/bin/python -I dosieres-hub-2027/_plantilla/build.py          # HTML only
    dosieres-hub-2027/_plantilla/.venv/bin/python -I dosieres-hub-2027/_plantilla/build.py --pdf    # HTML + PDF

Content strings are trusted HTML authored in this repo (inline tags only).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import unicodedata
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import segno
except ImportError:  # QR codes degrade to a [PENDENT] note; see Usage
    segno = None

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "_plantilla"
CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
]
REQUIRED_KEYS = ("slug", "title", "subtitle", "description", "facts", "context",
                 "objectives", "audience", "teachers", "methodology", "modules",
                 "itinerary", "calendar", "info", "order")
PENDING = '<span class="pendent">[PENDENT]</span>'
LOCATION = """
    <h3 class="d-subtitle">Com arribar al Hub</h3>
    <p>Les sessions presencials se celebren a les oficines centrals d'ecityclic, al Parc Agrobiotech de Lleida (Parc de Gardeny).</p>
    <figure class="d-figure">
        <img src="../_plantilla/img/mapa-hub.jpg" alt="Mapa de situació del Parc Agrobiotech de Lleida" loading="lazy">
        <figcaption><a href="https://www.google.com/maps/search/?api=1&amp;query=Parc+Agrobiotech+Lleida">Obre la ubicació a Google Maps</a></figcaption>
    </figure>
    <dl class="d-kv">
        <dt>Adreça</dt><dd>Parc Agrobiotech, edifici H2 1B — 25003 Lleida</dd>
        <dt>Telèfon</dt><dd><a href="tel:+34973931001">+34 973 93 10 01</a></dd>
    </dl>"""


def log(event: str, **fields: object) -> None:
    """Structured JSON log line on stderr."""
    print(json.dumps({"event": event, **fields}, ensure_ascii=False), file=sys.stderr)


def load_course(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        raise ValueError(f"{path}: missing keys {missing}")
    return data


def items(tag_class: str, values: list[str]) -> str:
    lis = "\n".join(f"        <li>{v}</li>" for v in values)
    return f'    <ul class="{tag_class}">\n{lis}\n    </ul>'


def paragraphs(values: list[str], indent: str = "    ") -> str:
    return "\n".join(f"{indent}<p>{v}</p>" for v in values)


def slugify(text: str) -> str:
    plain = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def teacher_photo(name: str) -> str:
    """<img> if _plantilla/img/docents/<slug>.jpg exists, else an initials placeholder (filled by dosier.js)."""
    photo = TEMPLATE / "img" / "docents" / f"{slugify(name)}.jpg"
    if photo.exists():
        return f'<img class="d-teacher__photo" src="../_plantilla/img/docents/{photo.name}" alt="">'
    return '<div class="d-teacher__photo"></div>'


def initials_free_teacher(name: str, bios: dict) -> str:
    bio = bios.get(name) or f'<span class="pendent">[PENDENT: biografia de {name}]</span>'
    return (f'        <article class="d-teacher">{teacher_photo(name)}<div>\n'
            f'            <h4 class="d-teacher__name">{name}</h4>\n'
            f'            <p class="d-teacher__bio">{bio}</p>\n'
            f'        </div></article>')


def section(sid: str, title: str, body: str, nav: str | None = None, extra_class: str = "") -> str:
    nav_attr = f' data-nav="{nav}"' if nav else ""
    cls = f"d-section {extra_class}".strip()
    return (f'<section class="{cls}" id="{sid}"{nav_attr}>\n'
            f'    <h2 class="d-title">{title}</h2>\n{body}\n</section>')


def render_letter(c: dict, hub: dict) -> str:
    """Presentation: shared welcome to the Hub (hub.json) + why this programme matters (dosier.json)."""
    hub_body = "\n".join(f"        <p>{p}</p>" for p in hub["paragraphs"])
    values = "\n".join(f'        <div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in hub["values"])
    context = "\n".join(f"        <p>{p}</p>" for p in c["context"])
    return section("presentacio", "Benvinguts al Hub", f"""    <div class="d-letter__head">
        <div class="d-portrait" data-name="Mireia Puig" aria-hidden="true"></div>
        <p class="d-letter__who"><span class="d-letter__name">Mireia Puig</span><span class="d-letter__role">Directora del Hub de Transformació Digital d'ecityclic</span></p>
    </div>
    <p class="pendent">[PENDENT: validar el text amb Mireia Puig i afegir-ne la foto]</p>
    <div class="d-letter__body">
        <h3 class="d-subtitle">{hub["title"]}</h3>
{hub_body}
    </div>
    <dl class="d-values">
{values}
    </dl>
    <div class="d-letter__body">
        <h3 class="d-subtitle">Per què aquest programa</h3>
{context}
        <p>Us hi esperem.</p>
    </div>
    <p class="d-letter__sign">Mireia Puig</p>""", nav="Presentació", extra_class="d-letter")


def render_objectives(c: dict) -> str:
    o = c["objectives"]
    parts = []
    if o.get("intro"):
        parts.append(paragraphs([o["intro"]]))
    grid = " d-checks--grid" if len(o["items"]) > 3 else ""
    parts.append(items(f"d-checks{grid}", o["items"]))
    return section("objectius", "Objectius", "\n".join(p for p in parts if p))


def render_audience(c: dict) -> str:
    a = c["audience"]
    parts = [paragraphs([a["intro"]]), items("d-tags", a["tags"])]
    if a.get("requirements"):
        title = a.get("requirements_title", "Requisits d'accés")
        parts.append(f'    <h3 class="d-subtitle">{title}</h3>')
        if a.get("requirements_intro"):
            parts.append(paragraphs([a["requirements_intro"]]))
        parts.append(items("d-checks", a["requirements"]))
    return section("destinataris", "A qui va adreçat", "\n".join(parts), nav="A qui va adreçat")


def render_teachers(c: dict, bios: dict) -> str:
    t = c["teachers"]
    cards = "\n".join(initials_free_teacher(n, bios) for n in t["names"])
    body = (f"{paragraphs([t['intro']])}\n"
            "    <!-- Foto: afegir _plantilla/img/docents/<nom-en-minuscules-amb-guions>.jpg i regenerar -->\n"
            f'    <div class="d-teachers">\n{cards}\n    </div>')
    return section("professorat", "Professorat", body)


def render_methodology(c: dict) -> str:
    m = c["methodology"]
    return section("metodologia", m["title"], m["html"], nav="Metodologia")


def module_list(values: list[str] | None) -> str:
    if not values:
        return ""
    lis = "\n".join(f"            <li>{v}</li>" for v in values)
    return f'        <ul class="d-checks">\n{lis}\n        </ul>'


def render_modules(c: dict) -> str:
    m = c["modules"]
    parts = [paragraphs([m["intro"]])] if m.get("intro") else []
    for i, mod in enumerate(m["items"], 1):
        parts.append(f"""    <article class="d-module">
        <div class="d-module__num">{mod.get("num", i)}</div>
        <div class="d-module__body">
        <h3 class="d-module__title"><small>{mod["kicker"]}</small>{mod["title"]}</h3>
{paragraphs(mod["paragraphs"], "        ")}
{module_list(mod.get("list"))}
        </div>
    </article>""")
    return section("continguts", m.get("title", "Continguts formatius"), "\n".join(parts))


def render_itinerary(c: dict) -> str:
    it = c["itinerary"]
    lis = []
    for step in it["items"]:
        cls = ' class="is-onsite"' if step.get("onsite") else ""
        lis.append(f"""        <li{cls}>
            <h3 class="d-timeline__title">{step["title"]}</h3>
            <p>{step["text"]}</p>
        </li>""")
    body = (f"{paragraphs([it['intro']])}\n"
            '    <ul class="d-legend" aria-label="Llegenda"><li>En línia</li><li class="is-onsite">Presencial</li></ul>\n'
            f'    <ol class="d-timeline">\n' + "\n".join(lis) + "\n    </ol>")
    return section("itinerari", "Itinerari formatiu", body)


def render_rows(rows: list[list[str]]) -> str:
    out = []
    for row in rows:
        if row[0] == "phase":
            out.append(f'                <tr class="d-phase"><td colspan="3">{row[1]}</td></tr>')
        else:
            date, time, desc = (v or PENDING for v in row[1:4])
            out.append(f"                <tr><td>{date}</td><td>{time}</td><td>{desc}</td></tr>")
    return "\n".join(out)


def render_calendar(c: dict) -> str:
    cal = c["calendar"]
    groups = cal["groups"]
    tables = []
    for i, g in enumerate(groups, 1):
        table = f"""        <table class="d-table">
            <thead><tr><th scope="col">Data</th><th scope="col">Horari</th><th scope="col">Sessió</th></tr></thead>
            <tbody>
{render_rows(g["rows"])}
            </tbody>
        </table>"""
        if len(groups) > 1:
            tables.append(f'        <div class="d-table-wrap" role="tabpanel" id="grup-{i}" aria-labelledby="tab-grup-{i}" tabindex="0">\n'
                          f'        <h3 class="d-subtitle d-print-only">{g["name"]}</h3>\n{table}\n        </div>')
        else:
            tables.append(f'        <div class="d-table-wrap">\n{table}\n        </div>')
    if len(groups) > 1:
        buttons = "\n".join(f'            <button type="button" role="tab" id="tab-grup-{i}" aria-controls="grup-{i}">{g["name"]}</button>'
                            for i, g in enumerate(groups, 1))
        inner = (f'    <div data-tabs>\n        <div class="d-tabs" role="tablist" aria-label="{cal.get("tabs_label", "Grups")}">\n{buttons}\n        </div>\n'
                 + "\n".join(tables) + "\n    </div>")
    else:
        inner = tables[0]
    return section("calendari", cal.get("title", "Calendari de sessions"), f"{paragraphs(cal['intro'])}\n{inner}")


HUB_URL = "https://www.ecityclic.com/ca/hub-de-transformacio-digital-lleida"


def enrolment_url(c: dict) -> str:
    return c.get("enrolment_url", "")


def render_qr(c: dict) -> str:
    """Print-only QR to the enrolment form (falls back to the Hub page while the form is pending)."""
    url = enrolment_url(c) or HUB_URL
    note = "" if enrolment_url(c) else (
        "<span class=\"pendent\">[PENDENT: enllaç d'inscripció; ara apunta a la web del Hub]</span>")
    if segno is None:
        log("qr_skipped", course=c["slug"], reason="segno not installed")
        code = '<span class="pendent">[PENDENT: instal·lar segno per generar el QR]</span>'
    else:
        code = segno.make(url, error="m").svg_inline(scale=4, border=0, dark="#2f3031",
                                                    omitsize=True, svgclass="d-qr__code")
    return f"""<figure class="d-qr d-print-only">
        {code}
        <figcaption><strong>Inscriu-te</strong> Escaneja el codi per accedir a la inscripció. {note}</figcaption>
    </figure>"""


def render_info(c: dict) -> str:
    info = c["info"]
    kv = "\n".join(f"        <dt>{k}</dt><dd>{v}</dd>" for k, v in info["schedule"])
    parts = [
        '    <h3 class="d-subtitle">Inscripció i pla d\'aprenentatge</h3>',
        paragraphs(info["enrolment"]),
        '    <h3 class="d-subtitle">Horaris</h3>',
        f'    <dl class="d-kv">\n{kv}\n    </dl>',
        LOCATION,
    ]
    for block in info.get("extra", []):
        parts.append(f'\n    <h3 class="d-subtitle">{block["title"]}</h3>\n{paragraphs(block["paragraphs"])}')
    return section("informacio", "Informació d'interès", "\n".join(parts), nav="Informació pràctica")


SECTION_RE = re.compile(r'<section class="[^"]*" id="([^"]+)"[^>]*>\n    <h2 class="d-title">(.*?)</h2>')


def section_titles(sections_html: str) -> list[tuple[str, str]]:
    return SECTION_RE.findall(sections_html)


def render_contents(c: dict, titles: list[tuple[str, str]], pages: dict[str, int]) -> str:
    """Index (print only) + course summary sheet (print and screen)."""
    toc = "\n".join(
        f'            <li><a href="#{sid}">{title}</a><span class="d-toc__page">{pages.get(sid, "")}</span></li>'
        for sid, title in titles)
    facts = "\n".join(f"            <div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in c["facts"])
    place = "" if any(k == "Lloc" for k, _ in c["facts"]) else (
        "            <div><dt>Lloc</dt><dd>Hub de Transformació Digital d'ecityclic, Parc Agrobiotech (Lleida)</dd></div>")
    return f"""<div class="d-contents">
    <div class="d-print-only">
        <h2 class="d-title">Índex</h2>
        <ol class="d-toc">
{toc}
        </ol>
    </div>
    <aside class="d-summary" aria-labelledby="fitxa-titol">
        <h2 class="d-summary__title" id="fitxa-titol">Fitxa del curs</h2>
        <dl class="d-summary__facts">
{facts}
{place}
        </dl>
        {render_qr(c)}
    </aside>
</div>"""


def render_course(c: dict, bios: dict, hub: dict, pages: dict[str, int] | None = None) -> str:
    sections = "\n\n".join([
        render_letter(c, hub), render_objectives(c), render_audience(c), render_teachers(c, bios),
        render_methodology(c), render_modules(c), render_itinerary(c), render_calendar(c), render_info(c),
    ])
    contents = render_contents(c, section_titles(sections), pages or {})
    return f"""<!DOCTYPE html>
<html lang="ca">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Generat amb _plantilla/build.py a partir de dosier.json: no editar a mà. -->
<title>{c["title"]} — Hub de Transformació Digital · Primer semestre 2027</title>
<meta name="description" content="{c["description"]}">
<link rel="stylesheet" href="../_plantilla/dosier.css">
</head>
<body class="dosier" data-brand="ecityclic">
<a class="d-skip" href="#contingut">Salta al contingut</a>

<header class="d-hero">
    <div class="d-hero__inner">
        <div>
            <p class="d-hero__edition">Hub de Transformació Digital · Primer semestre 2027</p>
            <h1 class="d-hero__title">{c["title"]}</h1>
            <p class="d-hero__subtitle">{c["subtitle"]}</p>
        </div>
        <img class="d-hero__logo" src="../_plantilla/img/ecityclic-logo-white.svg" alt="ecityclic esPublico">
    </div>
</header>

<div class="d-layout">
<nav class="d-nav" aria-label="Capítols del dossier">
    <p class="d-nav__label">En aquest dossier</p>
    <ol data-nav></ol>
    <a class="d-nav__cta" href="{enrolment_url(c) or '#informacio'}">Inscriu-te</a>
</nav>

<main class="d-main" id="contingut">

{contents}

{sections}

</main>
</div>

<footer class="d-footer">
    <div>
        <p class="d-footer__title">Hub de Transformació Digital d'ecityclic</p>
        <address>
            Parc Agrobiotech, edifici H2 1B, 25003 Lleida<br>
            <a href="tel:+34973931001">+34 973 93 10 01</a><br>
            <a href="mailto:hub@ecityclic.com">hub@ecityclic.com</a>
        </address>
    </div>
    {render_qr(c)}
    <img class="d-footer__logo" src="../_plantilla/img/ecityclic-logo-white.svg" alt="ecityclic esPublico">
</footer>

<script src="../_plantilla/dosier.js"></script>
</body>
</html>
"""


# ---------- Catalog card visuals ----------
PRODUCTS = {"gestiona": "Gestiona", "ava": "AVA", "drag": "DRAG"}
PROFILES = {"administratiu": "Administratiu", "tecnic": "Tècnic", "politic": "Polític", "policia": "Agent de policia"}


def filter_group(key: str, label: str, options: dict[str, str]) -> str:
    """One single-choice filter group (radio-like toggle buttons); "Tots" clears it."""
    buttons = [f'<button type="button" class="d-filter__chip" data-filter="{key}" data-value="" aria-pressed="true">Tots</button>']
    buttons += [f'<button type="button" class="d-filter__chip" data-filter="{key}" data-value="{v}" aria-pressed="false">{name}</button>'
                for v, name in options.items()]
    return (f'<div class="d-filter__group" role="group" aria-labelledby="filtre-{key}">'
            f'<span class="d-filter__label" id="filtre-{key}">{label}</span>{"".join(buttons)}</div>')


def render_filters() -> str:
    """Filter bar: hidden until cataleg.js runs, so without JS every programme simply shows."""
    return f"""    <div class="d-filter" hidden>
        {filter_group("perfil", "Perfil", PROFILES)}
        {filter_group("producte", "Producte", PRODUCTS)}
        <p class="d-filter__count" aria-live="polite"></p>
    </div>"""
SEMESTER = (dt.date(2027, 2, 1), dt.date(2027, 5, 31))
MONTHS = ((dt.date(2027, 2, 1), "febr."), (dt.date(2027, 3, 1), "març"),
          (dt.date(2027, 4, 1), "abr."), (dt.date(2027, 5, 1), "maig"))
MONTH_NAMES = ("gener", "febrer", "març", "abril", "maig", "juny",
               "juliol", "agost", "setembre", "octubre", "novembre", "desembre")
DATE_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")


def presencial_dates(c: dict) -> list[list[dt.date]]:
    """On-site days per edition/promotion, read from the calendar rows (no duplicated data)."""
    groups = []
    for g in c["calendar"]["groups"]:
        days = []
        for row in g["rows"]:
            m = DATE_RE.search(row[1]) if row[0] == "row" else None
            if m:
                d = dt.date(int(m[3]), int(m[2]), int(m[1]))
                if d not in days:
                    days.append(d)
        if days:
            groups.append(days)
    return groups


def long_date(d: dt.date) -> str:
    month = MONTH_NAMES[d.month - 1]
    return f"{d.day} d'{month}" if month[0] in "aeiou" else f"{d.day} de {month}"


def semester_chart(c: dict) -> str:
    """Feb–May strip with the on-site days: lone dots are alternative dates, joined dots one promotion."""
    groups = presencial_dates(c)
    if not groups:
        return ""
    start, end = SEMESTER
    span = (end - start).days

    def x(d: dt.date) -> str:
        return f"{4 + 92 * (d - start).days / span:.2f}%"

    paired = any(len(g) > 1 for g in groups)
    marks = []
    for lane, days in enumerate(groups):
        lane_class = " d-sem__lane2" if paired and lane % 2 else ""
        if len(days) > 1:
            width = f"{92 * (days[-1] - days[0]).days / span:.2f}%"
            marks.append(f'<span class="d-sem__link{lane_class}" style="left:{x(days[0])};width:{width}"></span>')
        for d in days:
            pair = " d-sem__dot--pair" if len(days) > 1 else ""
            marks.append(f'<span class="d-sem__dot{pair}{lane_class}" style="left:{x(d)}">{d.day}</span>')
    ticks = "".join(f'<span class="d-sem__month" style="left:{x(d)}">{name}</span>' for d, name in MONTHS)
    if paired:
        legend = f"{len(groups)} promocions de {len(groups[0])} jornades presencials"
        spoken = "; ".join(" i ".join(long_date(d) for d in g) for g in groups)
    else:
        legend = f"{len(groups)} dates de jornada presencial a triar" if len(groups) > 1 else "1 jornada presencial"
        spoken = " o ".join(long_date(g[0]) for g in groups)
    track = "d-sem__track d-sem__track--lanes" if paired else "d-sem__track"
    return (f'<div class="d-sem">\n'
            f'                <div class="{track}" role="img" aria-label="Jornades presencials: {spoken}">{ticks}{"".join(marks)}</div>\n'
            f'                <p class="d-sem__legend">{legend}</p>\n'
            f'            </div>')


def card_head(c: dict) -> str:
    """Programme pictogram (inline SVG, inherits the brand colours)."""
    svg = (TEMPLATE / "img" / "pictogrames" / f"{c['pictogram']}.svg").read_text(encoding="utf-8").strip()
    svg = svg.replace("<svg ", '<svg class="d-course__icon" aria-hidden="true" focusable="false" ', 1)
    return f'<div class="d-course__pict">{svg}</div>'


def card_products(c: dict) -> str:
    """Product plate at the foot of the card: official logos of the products the programme covers."""
    logos = "".join(f'<img src="_plantilla/img/productes/{p}.jpg" alt="{PRODUCTS[p]}" class="d-product d-product--{p}">'
                    for p in c.get("products", []))
    return f'<p class="d-course__products">{logos}</p>' if logos else ""


def render_catalog(courses: list[tuple[Path, dict]]) -> str:
    cards = []
    for folder, c in courses:
        pdf = f"{folder.name}/{c['slug']}.pdf"
        tags = f'data-perfil="{" ".join(c.get("profiles", []))}" data-producte="{" ".join(c.get("products", []))}"'
        cards.append(f"""        <li class="d-course" {tags}>
            {card_head(c)}
            <h3 class="d-course__title"><a href="{folder.name}/index.html">{c["title"]}</a></h3>
            <p class="d-course__text">{c["subtitle"]}</p>
            {semester_chart(c)}
            <p class="d-course__links"><a href="{folder.name}/index.html">Consulta el dossier</a><a href="{pdf}" download>Descarrega el PDF</a></p>
            {card_products(c)}
        </li>""")
    return f"""<!DOCTYPE html>
<html lang="ca">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<!-- Generat amb _plantilla/build.py: no editar a mà. -->
<title>Programa formatiu primer semestre 2027 — Hub de Transformació Digital ecityclic</title>
<link rel="stylesheet" href="_plantilla/dosier.css">
<style>.d-hero {{ background-image: url("_plantilla/img/hub-facana.jpg"); min-height: min(70vh, 40rem); }}</style>
</head>
<body class="dosier" data-brand="ecityclic">
<header class="d-hero">
    <div class="d-hero__inner">
        <div>
            <p class="d-hero__edition">Hub de Transformació Digital d'ecityclic</p>
            <h1 class="d-hero__title">Programa formatiu primer semestre 2027</h1>
            <p class="d-hero__subtitle">Programes formatius per a professionals de l'administració pública que treballen amb tecnologies del Grup esPublico.</p>
        </div>
        <img class="d-hero__logo" src="_plantilla/img/ecityclic-logo-white.svg" alt="ecityclic esPublico">
    </div>
</header>
<main class="d-catalog">
{render_filters()}
    <ul class="d-courses">
{chr(10).join(cards)}
    </ul>
    <p class="d-filter__empty" hidden>Cap programa coincideix amb aquests filtres. <button type="button" class="d-filter__reset">Mostra tots els programes</button></p>
</main>
<footer class="d-footer">
    <div>
        <p class="d-footer__title">Hub de Transformació Digital d'ecityclic</p>
        <address>
            Parc Agrobiotech, edifici H2 1B, 25003 Lleida<br>
            <a href="tel:+34973931001">+34 973 93 10 01</a><br>
            <a href="mailto:hub@ecityclic.com">hub@ecityclic.com</a>
        </address>
    </div>
    <img class="d-footer__logo" src="_plantilla/img/ecityclic-logo-white.svg" alt="ecityclic esPublico">
</footer>
<script src="_plantilla/cataleg.js"></script>
</body>
</html>
"""


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        found = shutil.which(candidate) or (candidate if Path(candidate).exists() else None)
        if found:
            return found
    raise FileNotFoundError("Google Chrome not found; install it or add it to CHROME_CANDIDATES")


def export_pdf(chrome: str, html: Path, pdf: Path) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([
            chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
            f"--user-data-dir={profile}", "--virtual-time-budget=5000",
            f"--print-to-pdf={pdf}", html.as_uri(),
        ], check=True, capture_output=True, timeout=120)


def find_section_pages(pdf: Path, titles: list[tuple[str, str]]) -> dict[str, int]:
    """Page where each section title first appears as its own line (after the index page)."""
    if not shutil.which("pdftotext"):
        log("toc_pages_skipped", reason="pdftotext not found")
        return {}
    text = subprocess.run(["pdftotext", str(pdf), "-"], check=True, capture_output=True,
                          text=True, timeout=60).stdout
    page_lines = [[ln.strip() for ln in page.splitlines()] for page in text.split("\f")]
    pages: dict[str, int] = {}
    start = 2  # 0-based: skip cover and index pages
    for sid, title in titles:
        plain = re.sub(r"<[^>]+>", "", title).replace("&amp;", "&").strip()
        for i in range(start, len(page_lines)):
            if plain in page_lines[i]:
                pages[sid] = i + 1
                start = i
                break
    return pages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf", action="store_true", help="also export each dossier to PDF")
    args = parser.parse_args()

    bios = json.loads((TEMPLATE / "docents.json").read_text(encoding="utf-8"))
    hub = json.loads((TEMPLATE / "hub.json").read_text(encoding="utf-8"))
    courses = sorted(((p.parent, load_course(p)) for p in ROOT.glob("*/dosier.json")),
                     key=lambda fc: fc[1]["order"])
    chrome = find_chrome() if args.pdf else ""

    for folder, course in courses:
        html = folder / "index.html"
        html.write_text(render_course(course, bios, hub), encoding="utf-8")
        log("html_written", course=course["slug"], path=str(html.relative_to(ROOT)))
        if args.pdf:
            pdf = folder / f"{course['slug']}.pdf"
            export_pdf(chrome, html, pdf)
            titles = section_titles(html.read_text(encoding="utf-8"))
            pages = find_section_pages(pdf, titles)
            html.write_text(render_course(course, bios, hub, pages), encoding="utf-8")
            export_pdf(chrome, html, pdf)
            missing = [sid for sid, _ in titles if sid not in pages]
            if missing:
                log("toc_pages_missing", course=course["slug"], sections=missing)
            log("pdf_written", course=course["slug"], path=str(pdf.relative_to(ROOT)), bytes=pdf.stat().st_size)

    catalog = ROOT / "index.html"
    catalog.write_text(render_catalog(courses), encoding="utf-8")
    log("catalog_written", courses=len(courses))
    return 0


if __name__ == "__main__":
    sys.exit(main())
