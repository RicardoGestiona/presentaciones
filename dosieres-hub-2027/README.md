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

Cada `dosier.json` indica `pictogram` (nom d'un SVG de `_plantilla/img/pictogrames/`) i `products` (`gestiona`, `ava`, `drag`: logotips oficials de `_plantilla/img/productes/`, convertits a sRGB i retallats dels JPG CMYK de marca). El gràfic del semestre es genera sol a partir de les dates (dd/mm/aaaa) de les files del calendari.

## Filtres del catàleg

La pàgina principal es pot filtrar per perfil i per producte (`_plantilla/cataleg.js`). Cada `dosier.json` indica `profiles` (`administratiu`, `tecnic`, `politic`, `policia`) i `products`. Els filtres es poden enllaçar: `index.html?perfil=policia&producte=drag`.
