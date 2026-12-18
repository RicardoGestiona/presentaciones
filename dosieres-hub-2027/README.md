# Dosieres Hub de Transformació Digital ecityclic 2027

Dosieres de los cursos del Hub (en catalán), en HTML para consultar online y en PDF para descargar.

- `index.html` (raíz): catálogo de cursos. **Generado.**
- `<curso>/dosier.json`: contenido del curso. **Es lo único que se edita a mano.**
- `<curso>/index.html` y `<curso>/<slug>.pdf`: **generados**, no editar.
- `_plantilla/`: `dosier.css` (web + impresión A4), `dosier.js`, `docents.json` (biografías compartidas), `hub.json` (primera parte de la presentación, común a todos: bienvenida, filosofía y valores del Hub), `img/`, `fonts/`, `build.py`.

```bash
python3 -I dosieres-hub-2027/_plantilla/build.py          # solo HTML
python3 -I dosieres-hub-2027/_plantilla/build.py --pdf    # HTML + PDF (Chrome headless)
```

Los datos que faltan se marcan con `<span class="pendent">[PENDENT…]</span>` y aparecen resaltados en amarillo.
Las fotos `hub-facana.jpg`, `hub-ponent.jpg` y `hub-espai.jpg` proceden de ecityclic.com.

**Fotos del profesorado:** `_plantilla/img/docents/<nombre-sin-acentos-con-guiones>.jpg` (p. ej. `monica-galvez.jpg`). Si existe, el generador la usa; si no, muestra las iniciales. Fuente actual: dosieres de certificación (Analiza y Developers) en `Dosieres certificaciones/`.

## Fitxes del catàleg

Cada `dosier.json` indica `pictogram` (nom d'un SVG de `_plantilla/img/pictogrames/`) i `products` (`gestiona`, `ava`, `drag`: alimenten el filtre del catàleg, que mostra els logotips oficials de `_plantilla/img/productes/`, convertits a sRGB i retallats dels JPG CMYK de marca). El calendari de cada fitxa del catàleg es genera sol a partir de les files del calendari de cada edició o promoció. Les fases porten un tipus com a tercer element: `["phase", "Arrencada", "kickoff"]` per al kick-off i `["phase", "Formació presencial", "presencial"]` per a les jornades presencials. Les dates (dd/mm/aaaa) de les files d'aquestes fases són les que surten a la fitxa. Un kick-off sense data surt com «per fixar». Totes les edicions i promocions tenen kick-off.

## Filtre del catàleg

La pàgina principal es pot filtrar per producte amb els logotips oficials (`_plantilla/cataleg.js`), segons el camp `products` de cada `dosier.json`. El filtre es pot enllaçar: `index.html?producte=drag`.

## Fitxa del curs

La fitxa és una secció pròpia («Fitxa del curs») just després de la presentació, al menú i a l'índex. Cada `dosier.json` porta un bloc `sheet` amb els camps que s'escriuen a mà: `direction` (direcció del curs), `structure.online` i `structure.onsite` (una frase per a la part en línia i una per a la presencial, amb la modalitat dins el text; o un sol text, p. ex. «Per determinar») `places` (total de places ofertades) i `profile` (perfil de l'alumnat). Un camp buit surt com a «[PENDENT]». El kick-off compta com una sessió en línia més dins `structure.online`. La fitxa mostra sempre aquests 7 camps, en aquest ordre: Direcció del curs, Docents especialistes (de `teachers.names`), Estructura, Durada (regla general segons les jornades presencials de cada edició al calendari: 1 → 25 hores, 2 → 40 hores; `sheet.duration` la sobreescriu si cal), Places, Kick-off (data de cada edició, del calendari) i Perfil de l'alumnat.

Tots els programes anomenen els grups del calendari «Edició n/2027», numerats des de 1 dins de cada programa (`tabs_label`: «Edicions»). El bloc de dates del catàleg no porta capçalera.

## Programes sense dates («Pròximament»)

L'enllaç d'inscripció va a `enrolment_url` del `dosier.json` (botó «Inscriu-te» i codis QR del PDF) i a `info.enrolment` (text, amb `&amp;`). Sense ell, el botó porta a «Informació d'interès» i els QR, a la web del Hub amb un avís «[PENDENT]».

Si un programa encara no té dates, posa `"coming_soon": true` al `dosier.json` i deixa `calendar.groups` buit. La targeta del catàleg mostra «Pròximament» amb punts suspensius animats en comptes de les dates. La secció de calendari mostra una nota (`calendar.intro`) i la taula de sessions sense data, a partir de `calendar.sessions` (`[modalitat, descripció]` per sessió). A la portada surt una etiqueta i, a la fitxa, el kick-off surt com «Pròximament». Amb el bloc opcional `pilot` (`question`, `link_text`, `url`), la targeta i la nota del calendari mostren un enllaç discret per sumar-se com a entitat pilot (al PDF, amb un QR petit).
