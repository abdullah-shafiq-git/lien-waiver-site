# US Statutory Lien Waiver Generator (static site)

    python3 build.py                 # regenerates all 65 pages, sitemap.xml, robots.txt, assets/states-data.js
    python3 -m http.server 8000      # preview at http://localhost:8000 (root-absolute links need a server)

Before deploying: set GUMROAD_PRODUCT_ID in assets/app.js.
Buyers unlock with their Gumroad license key.
Edit statutory data in config/states.json, then rebuild. Deploy the folder root as-is.
