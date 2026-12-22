# US Statutory Lien Waiver Generator (static site)

    python3 build.py                 # regenerates all 65 pages, sitemap.xml, robots.txt, assets/states-data.js
    python3 -m http.server 8000      # preview at http://localhost:8000 (root-absolute links need a server)

Before deploying: set SITE_URL in build.py, CHECKOUT_URL (and UNLOCK_SALT) in assets/app.js, then rebuild.
Issue receipt codes with `python3 keygen.py 25` (keep prefix/salt in sync with app.js).
Edit statutory data in config/states.json, then rebuild. Deploy the folder root as-is.
