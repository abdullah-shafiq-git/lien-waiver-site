# Lien Waiver Generator (12 States)

A static multi-page web application for generating draft lien waiver previews across **12 US states** (48 statutory form combinations and 65 generated pages), deployed on GitHub Pages.

- **Live Demo:** https://abdullah-shafiq-git.github.io/lien-waiver-site/
- **Sitemap:** https://abdullah-shafiq-git.github.io/lien-waiver-site/sitemap.xml
- **Robots:** https://abdullah-shafiq-git.github.io/lien-waiver-site/robots.txt

## Features

- **12-State Coverage:** Arizona, California, Florida, Georgia, Massachusetts, Michigan, Mississippi, Missouri, Nevada, Texas, Utah, and Wyoming.
- **4 Waiver Types per State:** Conditional Progress, Unconditional Progress, Conditional Final, and Unconditional Final.
- **Live Preview & Export:** Real-time form updates, typed or drawn signature support, local browser profile saving/clearing, and print/Save-as-PDF layout.
- **SEO & Structured Data:** Per-page `WebApplication` JSON-LD schema, `sitemap.xml`, and `robots.txt` generated from `build.py`.

## Project Structure

- `build.py` — Builds static HTML pages, `assets/states-data.js`, `sitemap.xml`, and `robots.txt` using `SITE_URL`.
- `config/states.json` — State metadata, statutory references, and waiver configurations.
- `assets/` — Stylesheets (`styles.css`), client logic (`app.js`), and generated state data (`states-data.js`).
- `keygen.py` — License/unlock key helper script.
- `test.js` — Automated verification script for forms, keys, and URLs.
- `VERIFY.md` — Pre-launch checklist and verification notes.

## Local Build & Verification

```bash
python build.py
node test.js
python -m http.server 8000
