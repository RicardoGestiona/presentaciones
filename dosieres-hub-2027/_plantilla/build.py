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
REQUIRED_KEYS = ("slug", "title", "subtitle", "description", "sheet", "context",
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


SOON = "Pròximament"
SELF_PACED = "Al vostre ritme"  # calendar.sessions modality that is not a session (Academy courses)


def is_soon(c: dict) -> bool:
    """A programme without dates yet: no editions, a teaser instead of the calendar."""
    return bool(c.get("coming_soon"))


def soon_sessions(c: dict) -> list[list[str]]:
    """calendar.sessions: [modality, duration, description] per session, without dates."""
    return c["calendar"].get("sessions", [])


PILOT_ARROW = ('<svg class="d-pilot__arrow" aria-hidden="true" focusable="false" viewBox="0 0 120 60">'
               '<path d="M4 44c30 14 70 10 104-28" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>'
               '<path d="M92 14l17 1-3 17" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def pilot_block(c: dict, compact: bool = False, indent: str = "    ") -> str:
    """Call to join as a pilot entity, styled like the product flyer (pilot: question, title, link_text, url).
    The course page adds a QR code to the form; the catalog card stays compact."""
    p = c.get("pilot")
    if not p:
        return ""
    link = (f'<a class="d-pilot__cta" href="{p["url"]}" target="_blank" rel="noopener">'
            f'{p["link_text"]}<span aria-hidden="true"> →</span></a>')
    qr = ""
    if not compact and segno is not None:
        code = segno.make(p["url"], error="m").svg_inline(scale=4, border=0, dark="#2f3031", omitsize=True,
                                                         svgclass="d-pilot__code")
        qr = f'{PILOT_ARROW}<a class="d-pilot__qr" href="{p["url"]}" target="_blank" rel="noopener" aria-label="{p["link_text"]}">{code}</a>'
    elif not compact:
        log("qr_skipped", course=c["slug"], reason="segno not installed", target="pilot")
    cls = "d-pilot d-pilot--compact" if compact else "d-pilot"
    return f"""{indent}<aside class="{cls}" aria-label="{p["question"]}">
{indent}    <div class="d-pilot__body">
{indent}        <p class="d-pilot__question">{p["question"]}</p>
{indent}        <p class="d-pilot__title">{p["title"]}</p>
{indent}        {link}
{indent}    </div>{qr}
{indent}</aside>"""


def soon_card(c: dict) -> str:
    """Catalog card while dates are pending: "Pròximament" plus key facts as tiles (duration, places, sessions)."""
    duration = (course_duration(c, []) or "").replace(" hores", " h")
    facts = [(duration, "Durada"), (c["sheet"].get("places", ""), "Places"),
             (str(sum(1 for r in soon_sessions(c) if r[0] != SELF_PACED) or ""), "Sessions")]
    tiles = "".join(f'<li class="d-soon__stat"><strong>{v}</strong><span>{k}</span></li>' for v, k in facts if v)
    return f"""<div class="d-soon d-soon--card">
                <p class="d-soon__head"><span class="d-soon__title">{SOON}</span><span class="d-soon__note">Dates per anunciar</span></p>
                <ul class="d-soon__stats">{tiles}</ul>
{pilot_block(c, compact=True, indent="                ")}
            </div>"""


def render_soon_calendar(c: dict) -> str:
    """Calendar section while dates are pending: a short note and the sessions (modality, duration), no editions."""
    cal = c["calendar"]
    text = paragraphs(cal.get("intro", []), "        ").replace("<p>", '<p class="d-soon__text">')
    rows = render_rows([["row", *r] for r in soon_sessions(c)])
    table = f"""    <div class="d-table-wrap">
        <table class="d-table">
            <thead><tr><th scope="col">Modalitat</th><th scope="col">Durada</th><th scope="col">Sessió</th></tr></thead>
            <tbody>
{rows}
            </tbody>
        </table>
    </div>""" if rows else ""
    body = f"""    <div class="d-soon">
        <p class="d-soon__head"><span class="d-soon__title">{SOON}</span><span class="d-soon__note">Dates per anunciar</span></p>
{text}
    </div>
{table}
{pilot_block(c)}"""
    return section("calendari", cal.get("title", "Calendari de sessions"), body)


def render_calendar(c: dict) -> str:
    cal = c["calendar"]
    if is_soon(c):
        return render_soon_calendar(c)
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


HOURS_BY_ONSITE_DAYS = {1: 25, 2: 40}


def course_duration(c: dict, groups: list[dict]) -> str | None:
    """Total hours: sheet.duration if given; otherwise by the on-site days per edition (1 → 25 h, 2 → 40 h)."""
    if c["sheet"].get("duration"):
        return c["sheet"]["duration"]
    counts = {len(g["days"]) for g in groups if g["days"]}
    hours = HOURS_BY_ONSITE_DAYS.get(next(iter(counts))) if len(counts) == 1 else None
    if hours is None:
        log("duration_unresolved", course=c["slug"], onsite_days=sorted(counts))
    return f"{hours} hores" if hours else None


def render_sheet(c: dict) -> str:
    """Course sheet: the seven fixed fields, paired by row in the two-column grid (two-line Structure beside Kick-off, one-line Duration beside Places). Teachers, duration and kickoff days come from the rest of the dossier."""
    sh = c["sheet"]
    names = c["teachers"].get("names", [])
    groups = schedule(c)
    kickoffs = SOON if is_soon(c) else "<br>".join(f'<strong>{g["name"]}:</strong> {long_date(g["kickoff"]) if g["kickoff"] else PENDING}'
                           for g in groups if g["has_kickoff"])
    structure = f'{sh["structure"]["online"]}<br>{sh["structure"]["onsite"]}'
    fields = [("Direcció del curs", sh.get("direction")),
              ("Docents especialistes", ", ".join(names)),
              ("Estructura", structure),
              ("Kick-off", kickoffs),
              ("Durada", course_duration(c, groups)),
              ("Places", sh.get("places")),
              ("Perfil de l'alumnat", sh.get("profile"))]
    return "\n".join(f'            <div><dt>{k}</dt><dd>{v or PENDING}</dd></div>' for k, v in fields)


def render_contents(titles: list[tuple[str, str]], pages: dict[str, int]) -> str:
    """Index (print only)."""
    toc = "\n".join(
        f'            <li><a href="#{sid}">{title}</a><span class="d-toc__page">{pages.get(sid, "")}</span></li>'
        for sid, title in titles)
    return f"""<div class="d-contents d-print-only">
    <h2 class="d-title">Índex</h2>
    <ol class="d-toc">
{toc}
    </ol>
</div>"""


def render_summary(c: dict) -> str:
    """Course sheet, its own section right after the presentation (print adds the enrolment QR)."""
    return section("fitxa", "Fitxa del curs", f"""    <div class="d-summary">
        <dl class="d-summary__facts">
{render_sheet(c)}
        </dl>
        {render_qr(c)}
    </div>""")


def render_course(c: dict, bios: dict, hub: dict, pages: dict[str, int] | None = None) -> str:
    sections = "\n\n".join([
        render_letter(c, hub), render_summary(c), render_objectives(c), render_audience(c), render_teachers(c, bios),
        render_methodology(c), render_modules(c), render_itinerary(c), render_calendar(c), render_info(c),
    ])
    contents = render_contents(section_titles(sections), pages or {})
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
            <p class="d-hero__edition">Hub de Transformació Digital · Primer semestre 2027{soon_badge(c)}</p>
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
    <a class="d-nav__pdf" href="{c["slug"]}.pdf" download><svg aria-hidden="true" focusable="false" viewBox="0 0 16 16"><path d="M8 2v8m0 0L4.5 6.5M8 10l3.5-3.5M3 13h10" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>Descarrega el dossier en PDF</a>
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


def filter_chip(value: str, content: str, label: str = "") -> str:
    aria = f' aria-label="{label}"' if label else ""
    pressed = "true" if not value else "false"
    return (f'<button type="button" class="d-filter__chip" data-value="{value}"{aria} '
            f'aria-pressed="{pressed}">{content}</button>')


def render_filters() -> str:
    """Product filter with the official logos: hidden until cataleg.js runs, so without JS every programme shows."""
    chips = [filter_chip("", "Tots")]
    chips += [filter_chip(v, f'<img src="_plantilla/img/productes/{v}.jpg" alt="">', name) for v, name in PRODUCTS.items()]
    return f"""    <div class="d-filter" hidden>
        <div class="d-filter__group" role="group" aria-labelledby="filtre-producte">
            <span class="d-filter__label" id="filtre-producte">Filtra per producte</span>{"".join(chips)}
        </div>
        <p class="d-filter__count" aria-live="polite"></p>
    </div>
"""


MONTH_ABBR = ("gen.", "febr.", "març", "abr.", "maig", "juny", "jul.", "ag.", "set.", "oct.", "nov.", "des.")
MONTH_NAMES = ("gener", "febrer", "març", "abril", "maig", "juny",
               "juliol", "agost", "setembre", "octubre", "novembre", "desembre")
DATE_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")


def schedule(c: dict) -> list[dict]:
    """Per edition/promotion: kickoff and on-site days, read from the calendar rows (no duplicated data).

    A phase row may carry a kind as third item: ["phase", "Arrencada", "kickoff"] or
    ["phase", "Formació presencial", "presencial"]. Rows under a kickoff phase give the kickoff
    (None while its date is pending); rows under a presencial phase give the on-site days.
    """
    out = []
    for g in c["calendar"]["groups"]:
        kind, kickoff, days, has_kickoff = None, None, [], False
        for row in g["rows"]:
            if row[0] == "phase":
                kind = row[2] if len(row) > 2 else None
                continue
            m = DATE_RE.search(row[1])
            d = dt.date(int(m[3]), int(m[2]), int(m[1])) if m else None
            if kind == "kickoff" and not has_kickoff:
                has_kickoff, kickoff = True, d
            elif kind == "presencial" and d and d not in days:
                days.append(d)
        if days or has_kickoff:
            out.append({"name": g["name"], "has_kickoff": has_kickoff, "kickoff": kickoff, "days": sorted(days)})
    return out


def long_date(d: dt.date) -> str:
    month = MONTH_NAMES[d.month - 1]
    return f"{d.day} d'{month}" if month[0] in "aeiou" else f"{d.day} de {month}"


def date_tile(d: dt.date | None, kind: str) -> str:
    """Tear-off calendar tile: month band on top, day below; a kickoff without date reads "per fixar"."""
    if kind == "kickoff":
        if d is None:
            return ('<li class="d-dates__tile d-dates__tile--kickoff is-pending">'
                    '<span class="d-dates__band">Kick-off</span><span class="d-dates__tbd">per fixar</span></li>')
        return (f'<li class="d-dates__tile d-dates__tile--kickoff"><span class="d-dates__band">Kick-off</span>'
                f'<time class="d-dates__day" datetime="{d.isoformat()}" aria-label="Kick-off, {long_date(d)}">'
                f'{d.day} <small>{MONTH_ABBR[d.month - 1]}</small></time></li>')
    return (f'<li class="d-dates__tile"><span class="d-dates__band">{MONTH_ABBR[d.month - 1]}</span>'
            f'<time class="d-dates__day" datetime="{d.isoformat()}" aria-label="Jornada presencial, {long_date(d)}">{d.day}</time></li>')


def soon_badge(c: dict) -> str:
    return f' <span class="d-soon-badge">{SOON}</span>' if is_soon(c) else ""


def dates_block(c: dict) -> str:
    """One row per edition: its kickoff and its on-site days, in order (a teaser while dates are pending)."""
    if is_soon(c):
        return soon_card(c)
    groups = schedule(c)
    if not groups:
        return ""
    rows = []
    for g in groups:
        tiles = ([date_tile(g["kickoff"], "kickoff")] if g["has_kickoff"] else []) + [date_tile(d, "presencial") for d in g["days"]]
        rows.append(f'<li class="d-dates__group"><span class="d-dates__name">{g["name"]}</span>'
                    f'<ol class="d-dates__seq">{"".join(tiles)}</ol></li>')
    body = f'<ul class="d-dates__groups">{"".join(rows)}</ul>'
    return (f'<div class="d-dates">\n'
            f'                {body}\n'
            f'            </div>')


def card_head(c: dict) -> str:
    """Programme pictogram (inline SVG, inherits the brand colours)."""
    svg = (TEMPLATE / "img" / "pictogrames" / f"{c['pictogram']}.svg").read_text(encoding="utf-8").strip()
    svg = svg.replace("<svg ", '<svg class="d-course__icon" aria-hidden="true" focusable="false" ', 1)
    return f'<div class="d-course__pict">{svg}</div>'


def render_catalog(courses: list[tuple[Path, dict]]) -> str:
    cards = []
    for folder, c in courses:
        pdf = f"{folder.name}/{c['slug']}.pdf"
        tags = f'data-producte="{" ".join(c.get("products", []))}"'
        soon = " d-course--soon" if is_soon(c) else ""
        cards.append(f"""        <li class="d-course{soon}" {tags}>
            {card_head(c)}
            <h3 class="d-course__title"><a href="{folder.name}/index.html">{c["title"]}</a></h3>
            <p class="d-course__text">{c["subtitle"]}</p>
            {dates_block(c)}
            <p class="d-course__links"><a href="{folder.name}/index.html">Consulta el dossier</a><a href="{pdf}" download>Descarrega el PDF</a></p>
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
