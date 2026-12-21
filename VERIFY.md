# Run
    python3 build.py && node test.js && python3 -m http.server 8000

# Before launch
- [ ] Replace each state's paraphrased body text with official statutory text; attorney review; then remove the "DRAFT WORDING" line in assets/app.js.
- [ ] Verify every notary, witness, deadline and citation claim against current code.
- [ ] Set SITE_URL (build.py), CHECKOUT_URL and UNLOCK_SALT (app.js + keygen.py); rebuild.
- [ ] Browser check: type and draw signature, save/clear profile, unlock code, print to Letter (watermark on/off), mobile width.
- [ ] Validate JSON-LD and submit sitemap.xml.

Note: the unlock check is client-side and can be bypassed.
