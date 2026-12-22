#!/usr/bin/env python3
"""
Static site builder for the US Statutory Construction Lien Waiver Generator.

    python3 build.py

Reads config/states.json and writes 65 static pages, sitemap.xml, robots.txt and
assets/states-data.js?v=5 next to this file. No dependencies beyond the Python 3.8+ stdlib.
"""
import re
import datetime
import html
import itertools
import json
import shutil
import sys
from pathlib import Path

# ----------------------------------------------------------------------------
# CONFIG  (the only place the production domain is set)
# ----------------------------------------------------------------------------
SITE_URL = "https://abdullah-shafiq-git.github.io/lien-waiver-site"      # no trailing slash; replace before deploying
SITE_NAME = "US Statutory Lien Waiver Generator"
REVIEWED = "December 2026"                  # shown as "statutory data last reviewed"
# ----------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent
TODAY = datetime.date.today().isoformat()
esc = html.escape

CFG = json.loads((ROOT / "config" / "states.json").read_text(encoding="utf-8"))
FORMS = CFG["order"]
FORM_DEFS = CFG["forms"]
STATES = CFG["states"]
STATE_ORDER = sorted(STATES.keys())

PAGES = []  # (path, url) for sitemap


# ----------------------------------------------------------------------------
# small utilities
# ----------------------------------------------------------------------------
def url_for(path):
    return SITE_URL + path


def pick(cands, lo, hi, what):
    for c in cands:
        if lo <= len(c) <= hi:
            return c
    raise SystemExit("%s: nothing fits %d-%d chars:\n  %s" % (what, lo, hi, "\n  ".join("%d: %s" % (len(c), c) for c in cands[:6])))


def compose(heads, tails, lo, hi, what):
    """Pick a head + subset of tails whose total length falls in [lo, hi]."""
    cands = []
    for h in heads:
        for n in range(0, len(tails) + 1):
            for combo in itertools.combinations(tails, n):
                cands.append(" ".join([h] + list(combo)))
    cands.sort(key=lambda c: (c.count(" "), len(c)))
    return pick([c for c in cands if lo <= len(c) <= hi] or cands, lo, hi, what)


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def write(path, content):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def form_page_path(state, form):
    return "/%s-%s/" % (state, form)


def state_page_path(state):
    return "/states/%s/" % state


def words(text_html):
    import re
    t = re.sub(r"<[^>]+>", " ", text_html)
    t = html.unescape(t)
    return len(re.findall(r"[A-Za-z0-9Â§$][A-Za-z0-9'â€™\-.,%/()Â§$]*", t))


# ----------------------------------------------------------------------------
# layout
# ----------------------------------------------------------------------------
def head(title, desc, path, schemas, noindex=False):
    canon = url_for(path)
    s = []
    s.append('<meta charset="utf-8">')
    s.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    s.append("<title>%s</title>" % esc(title))
    s.append('<meta name="description" content="%s">' % esc(desc, quote=True))
    s.append('<link rel="canonical" href="%s">' % esc(canon))
    s.append('<meta name="robots" content="%s">' % ("noindex,follow" if noindex else "index,follow,max-image-preview:large"))
    s.append('<meta name="theme-color" content="#0D0D0F">')
    s.append('<meta property="og:type" content="website">')
    s.append('<meta property="og:site_name" content="%s">' % esc(SITE_NAME))
    s.append('<meta property="og:title" content="%s">' % esc(title, quote=True))
    s.append('<meta property="og:description" content="%s">' % esc(desc, quote=True))
    s.append('<meta property="og:url" content="%s">' % esc(canon))
    s.append('<meta property="og:locale" content="en_US">')
    s.append('<meta name="twitter:card" content="summary">')
    s.append('<meta name="twitter:title" content="%s">' % esc(title, quote=True))
    s.append('<meta name="twitter:description" content="%s">' % esc(desc, quote=True))
    s.append('<link rel="icon" href="data:image/svg+xml,%s">' % esc("%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='5' fill='%23C8102E'/%3E%3Cpath d='M9 8h9v3h-6v5h5v3h-5v5H9z' fill='%23fff'/%3E%3C/svg%3E"))
    s.append('<link rel="stylesheet" href="/lien-waiver-site/assets/styles.css?v=5">')
    for sc in schemas:
        s.append('<script type="application/ld+json">%s</script>' % jsonld(sc))
    return "\n".join(s)


def header_html():
    return ('<a class="skip" href="#main">Skip to content</a>'
            '<header class="site-header no-print"><div class="wrap">'
            '<a class="brand" href="/lien-waiver-site/"><b>LW27</b> Lien Waiver Generator</a>'
            '<nav class="nav" aria-label="Main"><a href="/lien-waiver-site/">Generator</a><a href="/lien-waiver-site/lien-waivers/">All waivers</a>'
            '<a href="/lien-waiver-site/about/">About</a><a href="/lien-waiver-site/disclaimer/">Disclaimer</a></nav></div></header>')


def footer_html():
    states = "".join('<li><a href="%s">%s</a></li>' % (state_page_path(s), esc(STATES[s]["name"])) for s in STATE_ORDER)
    half = len(STATE_ORDER) // 2
    st1 = "".join('<li><a href="%s">%s</a></li>' % (state_page_path(s), esc(STATES[s]["name"])) for s in STATE_ORDER[:half])
    st2 = "".join('<li><a href="%s">%s</a></li>' % (state_page_path(s), esc(STATES[s]["name"])) for s in STATE_ORDER[half:])
    return ('<footer class="site-footer no-print"><div class="wrap"><div class="cols">'
            '<div><h3>Lien waiver states</h3><ul>%s</ul></div><div><h3>&nbsp;</h3><ul>%s</ul></div>'
            '<div><h3>Waiver types</h3><ul>'
            '<li><a href="/lien-waiver-site/lien-waivers/#progress">Progress payment waivers</a></li>'
            '<li><a href="/lien-waiver-site/lien-waivers/#final">Final payment waivers</a></li>'
            '<li><a href="/lien-waiver-site/lien-waivers/#compare">Conditional vs unconditional</a></li>'
            '<li><a href="/lien-waiver-site/lien-waivers/">All 48 forms</a></li></ul></div>'
            '<div><h3>Trust</h3><ul><li><a href="/lien-waiver-site/about/">About</a></li><li><a href="/lien-waiver-site/disclaimer/">Disclaimer</a></li>'
            '<li><a href="/lien-waiver-site/privacy/">Privacy</a></li></ul></div></div>'
            '<p class="footer-copy">&copy; <span data-current-year></span> US Statutory Lien Waiver Generator</p>'
            '<p class="fine">%s is a document-formatting tool. It is not a law firm and does not provide legal advice. '
            'Always verify statutory text against the current state code before signing. Statutory data last reviewed %s. '
            'Your entries are processed only in your browser.</p></div></footer>') % (st1, st2, esc(SITE_NAME), REVIEWED)


YEAR_BADGE = '<span class="year-badge">Updated for <span data-current-year></span> Statutory Forms</span>'


def doc(title, desc, path, schemas, main_html, body_attrs="", scripts=True, noindex=False):
    main_html = main_html.replace("<h1>", YEAR_BADGE + "<h1>", 1)
    tail = '<script src="/lien-waiver-site/assets/app.js?v=5"></script>'
    if scripts:
        tail = '<script src="/lien-waiver-site/assets/states-data.js?v=5"></script><script src="/lien-waiver-site/assets/app.js?v=5"></script>'
    return ("<!doctype html>\n<html lang=\"en\">\n<head>\n%s\n</head>\n<body%s>\n%s\n<main id=\"main\">\n%s\n</main>\n%s\n%s\n</body>\n</html>\n" %
            (head(title, desc, path, schemas, noindex), (" " + body_attrs) if body_attrs else "", header_html(), main_html, footer_html(), tail))


def breadcrumb_schema(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": url_for(p)} for i, (n, p) in enumerate(items)]}


def crumbs_html(items):
    parts = []
    for i, (n, p) in enumerate(items):
        if i == len(items) - 1:
            parts.append("<span aria-current=\"page\">%s</span>" % esc(n))
        else:
            parts.append('<a href="%s">%s</a>' % (p, esc(n)))
    return '<nav class="crumbs no-print" aria-label="Breadcrumb">%s</nav>' % " &rsaquo; ".join(parts)


def faq_schema(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


def faq_html(faqs):
    return '<div class="faq">%s</div>' % "".join("<details><summary>%s</summary><p>%s</p></details>" % (esc(q), esc(a)) for q, a in faqs)


def webapp_schema(name, path, desc):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": name, "url": url_for(path),
            "description": desc, "applicationCategory": "BusinessApplication", "operatingSystem": "Any (modern web browser)",
            "browserRequirements": "Requires JavaScript",
            "featureList": ["Live printable waiver preview", "Type or draw signature", "Saved company profile stored only in your browser",
                            "State compliance alerts for 12 statutory lien waiver states", "Print or save as PDF"],
            "offers": [{"@type": "Offer", "name": "Watermarked draft preview and PDF", "price": "0", "priceCurrency": "USD"},
                       {"@type": "Offer", "name": "Single clean PDF unlock", "price": "9.00", "priceCurrency": "USD"}]}


# ----------------------------------------------------------------------------
# the tool (generator UI)
# ----------------------------------------------------------------------------
def tool_html(state, form):
    opts = "".join('<option value="%s"%s>%s (%s)</option>' % (s, " selected" if s == state else "", esc(STATES[s]["name"]), STATES[s]["abbr"]) for s in STATE_ORDER)
    tabs = "".join('<button type="button" class="tab" role="tab" data-form="%s" aria-selected="%s">%s</button>' %
                   (f, "true" if f == form else "false", esc(FORM_DEFS[f]["short"])) for f in FORMS)

    def field(fid, label, kind="text", ph="", cls="", extra=""):
        if kind == "textarea":
            return '<div class="f"><label for="%s">%s</label><textarea id="%s" placeholder="%s" autocomplete="off" %s></textarea></div>' % (fid, label, fid, esc(ph), extra)
        return '<div class="f"><label for="%s">%s</label><input id="%s" type="%s" class="%s" placeholder="%s" autocomplete="off" %s></div>' % (fid, label, fid, kind, cls, esc(ph), extra)

    return f'''<section class="tool" id="tool" aria-label="Lien waiver generator"><div class="wrap"><div class="tool-grid">
<div class="form-col no-print">
  <div class="f"><label for="sel-state">State</label><select id="sel-state">{opts}</select></div>
  <div class="tabs" role="tablist" aria-label="Waiver type">{tabs}</div>
  <div id="alerts"></div>
  <noscript><div class="alert warn"><strong>JavaScript required</strong>The generator runs entirely in your browser and needs JavaScript enabled.</div></noscript>
  <fieldset><legend>1 &middot; Claimant / subcontractor</legend>
    {field("claimant_name", "Company name", ph="Acme Mechanical, LLC")}
    {field("claimant_address", "Address", "textarea", "123 Main St, Suite 4, City, ST 00000")}
    <div class="row c2">{field("claimant_phone", "Phone", "tel", "(555) 555-0100", "mono-in")}{field("claimant_license", "License #", "text", "CSLB 000000", "mono-in")}</div>
  </fieldset>
  <fieldset><legend>2 &middot; Parties</legend>
    {field("customer_name", "Customer / hiring party (GC or owner)", ph="Summit Builders, Inc.")}
    {field("owner_name", "Property owner (if different)", ph="Leave blank if same as customer")}
  </fieldset>
  <fieldset><legend>3 &middot; Job</legend>
    {field("project_name", "Job / project name", ph="Riverside Medical Office")}
    {field("project_address", "Project street address", ph="500 River Rd, City, ST 00000")}
    {field("county_apn", "County / APN (optional)", ph="Travis County / APN 00-0000-000")}
  </fieldset>
  <fieldset><legend>4 &middot; Payment</legend>
    <div data-when="progress">{field("through_date", "Through date", "date", "", "mono-in")}</div>
    <div class="row c2">{field("amount", "Payment amount ($)", "text", "12,500.00", "num", 'inputmode="decimal"')}{field("check_ref", "Check / invoice #", "text", "INV-1042", "mono-in")}</div>
    <div data-when="conditional">{field("check_maker", "Check maker (who issues the payment)", ph="Summit Builders, Inc.")}</div>
  </fieldset>
  <fieldset><legend>5 &middot; Exceptions</legend>
    {field("retention_amount", "Unpaid retention ($)", "text", "0.00", "num", 'inputmode="decimal"')}
    {field("exceptions_desc", "Disputed claims / exceptions", "textarea", "e.g. Change order #4 ($3,200) pending approval")}
  </fieldset>
  <fieldset><legend>6 &middot; Signer</legend>
    <div class="row c2">{field("signer_name", "Signer name", ph="Jordan Lee")}{field("signer_title", "Signer title", ph="Owner / Project Manager")}</div>
    {field("sign_date", "Signature date", "date", "", "mono-in")}
    <label>Signature</label>
    <div class="sigmodes" role="tablist"><button type="button" class="tab" id="sig-mode-type" role="tab" aria-selected="true">Type to sign</button><button type="button" class="tab" id="sig-mode-draw" role="tab" aria-selected="false">Draw to sign</button></div>
    <div id="sig-type-wrap"><input id="sig_text" type="text" class="sigtype" placeholder="Defaults to signer name" autocomplete="off" aria-label="Typed signature"></div>
    <div id="sig-draw-wrap" hidden><canvas id="sigpad" class="sigcanvas" tabindex="0" aria-label="Draw your signature here"></canvas><div style="margin-top:6px"><button type="button" class="btn sm ghost" id="sig-clear">Clear signature</button></div></div>
    <div class="f" data-when="texas" style="margin-top:10px"><label class="check"><input type="checkbox" id="tx-pre2022"> Original contract was signed before January 1, 2022 (add a notary block)</label></div>
  </fieldset>
  <div class="row c2"><button type="button" class="btn" id="btn-save">Save My Company Info</button><button type="button" class="btn ghost" id="btn-clear">Clear Saved Data</button></div>
  <p style="font-size:.78rem;color:var(--muted);margin:8px 0 0">Saved only in this browser (localStorage). Nothing is uploaded.</p>
</div>
<div class="preview-col">
  <div class="preview-bar no-print"><span class="status" id="lw-status">FREE PREVIEW &bull; WATERMARKED</span><a id="open-page" class="btn sm ghost" href="/lien-waiver-site/{state}-{form}/">Open dedicated page &rarr;</a></div>
  <article class="sheet" id="sheet" aria-label="Live waiver preview"></article>
  <div class="actions no-print">
    <button type="button" class="btn" id="btn-print">Print / Save Watermarked PDF (free)</button>
    <a class="btn red" id="btn-buy" href="https://chabdullah1.gumroad.com/l/lien-waiver-unlock?wanted=true" target="_blank" rel="noopener noreferrer">Unlock Clean PDF &mdash; $9</a>
    <button type="button" class="btn ghost" id="btn-have-key">I have a receipt code</button>
    <p style="font-size:.78rem;color:var(--muted);margin:0">In the print dialog choose &ldquo;Save as PDF&rdquo;, paper size Letter, margins Default, and turn off headers and footers.</p>
  </div>
</div>
</div></div>
<div class="modal-bg no-print" id="unlock-modal" hidden role="dialog" aria-modal="true" aria-labelledby="um-t"><div class="modal">
  <h2 id="um-t" style="font-size:1.15rem">Enter your receipt code</h2>
  <p style="color:var(--muted);font-size:.9rem">Paste the code from your purchase email (format <span class="mono">XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX</span>). It removes the watermark on this device.</p>
  <label for="unlock-input">Receipt code</label><input id="unlock-input" type="text" class="mono-in" autocomplete="off" spellcheck="false" placeholder="XXXXXXXX-XXXXXXXX-XXXXXXXX-XXXXXXXX">
  <div class="err" id="unlock-err" role="alert"></div>
  <div class="row c2"><button type="button" class="btn red" id="unlock-apply">Unlock</button><button type="button" class="btn ghost" id="unlock-cancel">Cancel</button></div>
</div></div></section>'''


# ----------------------------------------------------------------------------
# reusable content pieces
# ----------------------------------------------------------------------------
WHEN = {
    "conditional-progress": "Use the {t} when you are submitting a pay application for work through a stated date and the check has not cleared yet. It releases your rights only once the named payment is paid by the bank, so your {S} lien and bond rights stay alive until then. Move to the unconditional progress waiver after the funds land, and use a final waiver only when the last invoice and retention are included. {m}",
    "unconditional-progress": "Use the {t} after a progress payment has cleared and the owner, lender or general contractor wants proof that you will not lien for that period. It takes effect the moment you sign, which is why it should follow the money rather than precede it. If the check is still pending, send the conditional progress version; if this is your last payment on the job, use a final waiver. {m}",
    "conditional-final": "Use the {t} when you are sending your final invoice and want the closeout paperwork to travel with it. It releases your {S} rights for the whole job only when the stated final check is paid, so retention and last-minute change orders can still be settled before funds clear. After payment clears you may be asked for the unconditional final version; before final billing, use a progress waiver. {m}",
    "unconditional-final": "Use the {t} only after final payment, including retention, has cleared. It ends your {S} lien and bond rights for the entire job the moment you sign, so it is normally the very last document you deliver. If any money is still outstanding, send the conditional final waiver instead, and for interim billings use one of the two progress waivers. {m}",
}


HOWTO = {
    "conditional-progress": "Enter the through date from your pay application, the exact payment amount and the name of the party issuing the check, because a {S} conditional release is triggered by that specific payment. Add the invoice or check number so the payer can match the waiver to the draw. Put unpaid retention and pending change orders in the Exceptions box with dollar amounts, then sign and date it. Keep the deposit record with your file as evidence of payment.",
    "unconditional-progress": "Confirm the payment has cleared before you start. Enter the through date and the exact amount received, with the check or invoice number, and list any retention still held or change orders still pending in the Exceptions box. Because the release is effective on signing, read the {S} notice at the top once more before you sign and date it, and keep the cleared-deposit record with the signed copy.",
    "conditional-final": "Enter the final invoice total in the payment amount field and name the party writing the final check. List every disputed change order, backcharge or extra in the Exceptions box with a dollar figure so it is clearly carved out of the {S} release. Add the invoice number, sign, and send the form with your final billing. Keep proof that the check cleared before you provide any unconditional final version.",
    "unconditional-final": "Verify that final payment, including all retention, is in your account before you open this form. Enter the exact amount received and the check number, list only the disputed claims you truly intend to keep alive in the Exceptions box, and confirm the property address and owner name are correct for the {S} job. Sign and date it last, after every subcontractor and supplier you owe has been paid.",
}


def form_faqs(state, form):
    st = STATES[state]
    idx = FORMS.index(form)
    pool = st["faq_pool"]
    chosen = [pool[idx % 4], pool[(idx + 1) % 4]]
    generic = [(q.format(s=st["name"], c=st["citation"]), a.format(s=st["name"], c=st["citation"])) for q, a in CFG["form_faq"][form]]
    return generic + [tuple(x) for x in chosen]


def form_reference(state, form):
    st = STATES[state]
    fd = st["forms"][form]
    idx = FORMS.index(form)
    S = st["name"]
    t = fd["title"]
    when = WHEN[form].format(t=t, S=S, m=st["mapping_note"])
    rule = ("%s regulates lien waivers under <span class=\"mono\">%s</span>, and this form relies on <span class=\"mono\">%s</span>. %s %s %s" %
            (S, esc(st["citation"]), esc(fd["statute_ref"]), esc(st["statutory_forms"]), esc(st["notary_rule"]), esc(st["witness_rule"])))
    mist = CFG["form_mistakes"][form] + [st["mistakes"][idx % 3], st["mistakes"][(idx + 1) % 3]]
    faqs = form_faqs(state, form)
    h = []
    h.append('<section class="ref"><h2>When to use this waiver instead of the other three</h2><p>%s</p>' % esc(when))
    h.append("<h2>How to complete the %s waiver</h2><p>%s</p>" % (esc(FORM_DEFS[form]["short"]), esc(HOWTO[form].format(S=S))))
    h.append("<h2>%s statute, notarization and witness rule</h2><p>%s</p>" % (esc(S), rule))
    h.append("<h2>Common mistakes that delay payment or waive retention</h2><ul>%s</ul>" % "".join("<li>%s</li>" % esc(m) for m in mist))
    h.append("<h2>%s %s waiver FAQs</h2>%s</section>" % (esc(S), esc(FORM_DEFS[form]["short"]), faq_html(faqs)))
    return "".join(h), faqs


def cross_links(state, form=None):
    st = STATES[state]
    li = []
    for f in FORMS:
        if f == form:
            continue
        li.append('<li><a href="%s">%s %s</a></li>' % (form_page_path(state, f), esc(st["name"]), esc(FORM_DEFS[f]["name"])))
    li.append('<li><a href="%s"><b>%s lien waiver overview</b></a></li>' % (state_page_path(state), esc(st["name"])))
    li.append('<li><a href="/lien-waiver-site/lien-waivers/"><b>All lien waiver forms (hub)</b></a></li>')
    return '<nav class="xlinks no-print" aria-label="Related waivers"><div class="wrap"><h2>More %s lien waiver pages</h2><ul class="pill-links">%s</ul></div></nav>' % (esc(st["name"]), "".join(li))


# ----------------------------------------------------------------------------
# page builders
# ----------------------------------------------------------------------------
def form_title(S, short, stat):
    base = "%s %s Lien Waiver (%s)" % (S, short, stat)
    gen = "%s %s Lien Waiver Generator" % (S, short)
    return pick([base, base + " Form", gen, gen + " | Free", gen + " | Free PDF", gen + " and PDF Maker",
                 "%s %s Lien Waiver Form Generator" % (S, short), "%s %s Lien Waiver Form" % (S, short),
                 base + " PDF"], 55, 62, "form title %s %s" % (S, short))


def fit_desc(head, what):
    tails = ["Instant browser preview, local save, and clean print-ready PDF export.",
             "Instant preview, local save, and clean print-ready PDF export.",
             "Instant browser preview, local save, and print-ready PDF export.",
             "Instant preview, local save, and print-ready PDF export.",
             "Live preview, local save, and print-ready PDF export.",
             "Live preview, local save, and PDF export.",
             "Instant preview and PDF export.", "Preview and PDF export.",
             "Instant in-browser preview, local profile save, and clean print-ready PDF export."]
    return pick([head + " " + t for t in tails], 140, 155, what)


def build_form_page(state, form):
    st = STATES[state]
    fd = st["forms"][form]
    S = st["name"]
    short = FORM_DEFS[form]["short"]
    path = form_page_path(state, form)

    stat = fd["statute_ref"].split(";")[0]
    stat = re.sub(r"(\d)\(\d+\)$", r"\1", stat)
    title = form_title(S, short, stat)
    desc = fit_desc("Create a statutory %s %s lien waiver (%s)." % (S, short, stat), "meta " + path)

    ref_html, faqs = form_reference(state, form)
    items = [("Home", "/"), ("Lien waivers", "/lien-waivers/"), (S, state_page_path(state)), (short, path)]
    schemas = [webapp_schema("%s %s Lien Waiver Generator" % (S, FORM_DEFS[form]["name"]), path, desc), breadcrumb_schema(items), faq_schema(faqs)]

    notice = ""
    if st["alert"]["level"] == "warn":
        notice = '<span class="badge">%s alert</span> ' % esc(S)
    hero = ('<section class="hero no-print"><div class="wrap">%s<span class="badge">%s &middot; %s</span>'
            '<h1>%s %s Lien Waiver</h1><p class="lead">%s Fill in the guided fields, watch the printable %s waiver update live, then print or save it as a PDF. Nothing leaves your browser.</p></div></section>' %
            (crumbs_html(items), esc(st["abbr"]), esc(st["citation"]), esc(S), esc(short), esc(fd["title"]) + ".", esc(S)))
    main = hero + tool_html(state, form) + '<section class="block no-print"><div class="wrap">%s</div></section>' % ref_html + cross_links(state, form)
    write(path.strip("/") + "/index.html", doc(title, desc, path, schemas, main, 'data-state="%s" data-form="%s"' % (state, form)))
    PAGES.append(path)
    return title, desc


def build_state_page(state):
    st = STATES[state]
    S = st["name"]
    path = state_page_path(state)
    cit = st["citation"]
    base = "%s Statutory Lien Waiver Forms (%s)" % (S, cit)
    title = pick([base, base + " | Free", "%s Statutory Lien Waiver Forms | All 4 Types" % S,
                  "%s Statutory Lien Waiver Forms | Free Generator" % S,
                  "%s Statutory Lien Waiver Forms and Free PDF Generator" % S], 55, 62, "title " + path)
    d = "Generate all 4 statutory %s lien waivers (%s)" % (S, cit)
    desc = pick([d + t for t in (
        ": conditional and unconditional progress and final forms in your browser.",
        ": conditional and unconditional, progress and final, in your browser.",
        ": conditional, unconditional, progress and final forms in your browser.",
        ": conditional, unconditional, progress and final, in your browser.",
        " with live preview and PDF export in your browser.",
        ": conditional and unconditional progress and final forms in your web browser.",
        ": conditional and unconditional progress and final payment forms in your web browser.")], 140, 155, "meta " + path)

    items = [("Home", "/"), ("Lien waivers", "/lien-waivers/"), (S, path)]
    faqs = [tuple(x) for x in st["faq_pool"]]
    schemas = [webapp_schema("%s Lien Waiver Generator" % S, path, desc), breadcrumb_schema(items), faq_schema(faqs)]

    cards = "".join('<a class="state-card" href="%s"><strong>%s</strong><span>%s</span></a>' % (form_page_path(state, f), esc(FORM_DEFS[f]["name"]), esc(st["forms"][f]["statute_ref"])) for f in FORMS)
    rules = ('<div class="tablewrap"><table class="cmp"><tbody>'
             '<tr><th scope="row">Statute</th><td><span class="mono">%s</span></td></tr>'
             '<tr><th scope="row">Statutory forms</th><td>%s</td></tr>'
             '<tr><th scope="row">Notary</th><td>%s</td></tr>'
             '<tr><th scope="row">Witness / seal</th><td>%s</td></tr>'
             '<tr><th scope="row">How the four types map</th><td>%s</td></tr></tbody></table></div>') % (
        esc(st["citation"]), esc(st["statutory_forms"]), esc(st["notary_rule"]), esc(st["witness_rule"]), esc(st["mapping_note"]))
    hero = ('<section class="hero no-print"><div class="wrap">%s<span class="badge">%s &middot; %s</span><h1>%s Lien Waiver Forms</h1>'
            '<p class="lead">%s</p></div></section>' % (crumbs_html(items), esc(st["abbr"]), esc(st["citation"]), esc(S), esc(st["overview"])))
    body = ('<section class="block no-print"><div class="wrap"><div class="ref"><h2>The four %s waivers</h2></div><div class="grid two">%s</div>'
            '<div class="ref"><h2>%s rules at a glance</h2></div>%s'
            '<div class="ref"><h2>Common %s lien waiver mistakes</h2><ul>%s</ul><h2>%s lien waiver FAQs</h2></div>%s</div></section>') % (
        esc(S), cards, esc(S), rules, esc(S), "".join("<li>%s</li>" % esc(m) for m in st["mistakes"]), esc(S), faq_html(faqs))
    main = hero + tool_html(state, "conditional-progress") + body + cross_links(state)
    write(path.strip("/") + "/index.html", doc(title, desc, path, schemas, main, 'data-state="%s" data-form="conditional-progress"' % state))
    PAGES.append(path)
    return title, desc


HOME_FAQS = [
    ("Which states does the generator cover?", "It covers the 12 states that publish statutory lien waiver forms or tightly regulate them: Arizona, California, Florida, Georgia, Massachusetts, Michigan, Mississippi, Missouri, Nevada, Texas, Utah and Wyoming. Each has its own page for all four waiver types."),
    ("Is my project information uploaded anywhere?", "No. The page is static and everything you type is processed in your browser. Optional company info is saved only in your browser's localStorage, and you can clear it with one click."),
    ("What does the $9 unlock do?", "The free version produces a live preview and a print-ready PDF with a diagonal draft watermark. A $9 receipt code removes the watermark on your device so you can print a clean, execution-ready PDF with no interface around it."),
    ("Do I need a notary?", "Only in some cases. The Mississippi and Wyoming forms include a notary block, Georgia uses a witness and seal format, and Texas contracts signed before January 1, 2022 can still require notarization. Most other states do not."),
    ("What is the difference between conditional and unconditional waivers?", "A conditional waiver takes effect only when the stated payment clears. An unconditional waiver takes effect when you sign, even if the check later fails. Sign unconditional waivers only after funds are in your account."),
    ("Is this legal advice?", "No. This is a document-formatting tool, not a law firm. Always verify the form against the current state statute and ask a construction attorney about high-value or disputed jobs."),
]


def build_home():
    path = "/"
    title = pick(["US Statutory Lien Waiver Generator for 12 States | Free PDF"], 55, 62, "home title")
    desc = compose(["Free statutory lien waiver generator for AZ, CA, FL, GA, MA, MI, MS, MO, NV, TX, UT and WY. Pick a state, fill the form, preview live and print to PDF."],
                   ["No signup.", "Runs in your browser.", "Your data stays private.", "Clean PDF just $9.", "Built for contractors."], 140, 155, "home meta")
    items = [("Home", "/")]
    schemas = [webapp_schema("US Statutory Construction Lien Waiver Generator", path, desc), breadcrumb_schema(items), faq_schema(HOME_FAQS)]
    cards = "".join('<a class="state-card" href="%s"><strong>%s</strong><span>%s</span></a>' % (state_page_path(s), esc(STATES[s]["name"]), esc(STATES[s]["citation"])) for s in STATE_ORDER)
    hero = ('<section class="hero no-print"><div class="wrap"><span class="badge">12 statutory states &middot; 48 forms</span>'
            '<h1>Construction Lien Waiver Generator</h1>'
            '<p class="lead">Pick your state and waiver type, fill in the guided fields and get a print-ready lien waiver with the right statutory citation, notary and witness formatting. No account, no uploads.</p></div></section>')
    price = ('<div class="ref"><h2>Pricing: free preview or $9 clean PDF</h2></div><div class="price">'
             '<div class="card"><h3>Free preview</h3><div class="amt">$0</div><ul><li>Live printable preview</li><li>Print or save PDF with diagonal draft watermark</li><li>Save company info in your browser</li><li>All 12 states and 48 forms</li></ul></div>'
             '<div class="card hot"><h3>Single clean PDF</h3><div class="amt">$9</div><ul><li>Everything in the free preview</li><li>Watermark removed on your device</li><li>Letter-size print layout with crisp margins and no interface chrome</li><li>Receipt code unlock, no account</li></ul>'
             '<p style="margin-top:14px"><button type="button" class="btn red" data-open-unlock>I already have a receipt code</button></p></div></div>')
    body = ('<section class="block no-print"><div class="wrap"><div class="ref"><h2>Lien waiver generator by state</h2></div><div class="grid states">%s</div>'
            '<p style="margin-top:14px"><a href="/lien-waiver-site/lien-waivers/">See the full hub of all 48 state and form pages &rarr;</a></p></div></section>'
            '<section class="block no-print"><div class="wrap">%s</div></section>'
            '<section class="block no-print"><div class="wrap"><div class="ref"><h2>Frequently asked questions</h2></div>%s</div></section>') % (cards, price, faq_html(HOME_FAQS))
    main = hero + tool_html("california", "conditional-progress") + body
    write("index.html", doc(title, desc, path, schemas, main, 'data-state="california" data-form="conditional-progress"'))
    PAGES.append(path)
    return title, desc


def build_hub():
    path = "/lien-waivers/"
    title = pick(["Lien Waiver Forms by State: 12 States, 48 Forms | Free PDF"], 55, 62, "hub title")
    desc = compose(["Browse every statutory lien waiver form: 12 states, conditional and unconditional, progress and final, with a plain-English comparison of each type."],
                   ["Free to preview.", "Runs in your browser.", "No signup.", "Clean PDF just $9."], 140, 155, "hub meta")
    items = [("Home", "/"), ("Lien waivers", path)]
    schemas = [breadcrumb_schema(items), {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Lien waiver forms by state", "url": url_for(path), "description": desc}]
    head_cells = "".join("<th scope=\"col\">%s</th>" % esc(FORM_DEFS[f]["short"]) for f in FORMS)
    rows = []
    for s in STATE_ORDER:
        st = STATES[s]
        links = "".join('<td><a href="%s">%s %s</a></td>' % (form_page_path(s, f), esc(st["abbr"]), esc(FORM_DEFS[f]["short"])) for f in FORMS)
        rows.append('<tr><th scope="row"><a href="%s">%s</a><br><span class="mono" style="font-weight:400;font-size:.78rem;color:var(--muted)">%s</span></th>%s</tr>' % (state_page_path(s), esc(st["name"]), esc(st["citation"]), links))
    matrix = '<div class="tablewrap"><table class="cmp"><thead><tr><th scope="col">State</th>%s</tr></thead><tbody>%s</tbody></table></div>' % (head_cells, "".join(rows))
    compare = ('<div class="ref"><h2 id="compare">Conditional vs unconditional waivers</h2></div><div class="tablewrap"><table class="cmp"><thead><tr><th></th><th>Conditional</th><th>Unconditional</th></tr></thead><tbody>'
               '<tr><th scope="row">When it takes effect</th><td>When the stated payment is received and cleared.</td><td>When you sign, regardless of payment.</td></tr>'
               '<tr><th scope="row">Best used</th><td>While a check is pending or being issued.</td><td>After funds are in your account.</td></tr>'
               '<tr><th scope="row">Main risk</th><td>Slower for the payer to rely on.</td><td>Binding even if the check bounces.</td></tr>'
               '<tr><th scope="row">Usually requested by</th><td>You, to send with an invoice.</td><td>Owners, lenders and GCs at draw or closeout.</td></tr></tbody></table></div>'
               '<div class="ref"><h2 id="progress">Progress vs final waivers</h2></div><div class="tablewrap"><table class="cmp"><thead><tr><th></th><th>Progress payment</th><th>Final payment</th></tr></thead><tbody>'
               '<tr><th scope="row">Covers</th><td>Work through a stated through date only.</td><td>All work on the job.</td></tr>'
               '<tr><th scope="row" id="final">Retention</th><td>Excluded unless stated otherwise; list it in Exceptions.</td><td>Included once final payment, with retention, is received.</td></tr>'
               '<tr><th scope="row">Exceptions</th><td>Retention, pending change orders and disputed items.</td><td>Only disputed claims you list.</td></tr>'
               '<tr><th scope="row">Typical timing</th><td>Every pay application.</td><td>Once at closeout.</td></tr></tbody></table></div>')
    main = ('<section class="hero no-print"><div class="wrap">%s<span class="badge">48 forms &middot; 12 states</span><h1>Lien Waiver Forms by State</h1>'
            '<p class="lead">Every statutory lien waiver the generator supports, organized by state and waiver type. Choose a state for rules and notary requirements, or jump straight to the exact form.</p>'
            '<p><a class="btn red" href="/lien-waiver-site/">Open the generator</a></p></div></section><section class="block"><div class="wrap">%s%s</div></section>') % (crumbs_html(items), matrix, compare)
    write("lien-waivers/index.html", doc(title, desc, path, schemas, main, scripts=False))
    PAGES.append(path)
    return title, desc


def trust(path, title_c, h1, desc_h, tails, body_html, schema_type):
    title = pick(title_c, 55, 62, "title " + path)
    desc = compose([desc_h], tails, 140, 155, "meta " + path)
    items = [("Home", "/"), (h1, path)]
    schemas = [breadcrumb_schema(items), {"@context": "https://schema.org", "@type": schema_type, "name": h1, "url": url_for(path), "description": desc}]
    main = ('<section class="hero"><div class="wrap">%s<h1>%s</h1></div></section><section class="block"><div class="wrap"><div class="ref">%s</div></div></section>') % (crumbs_html(items), esc(h1), body_html)
    write(path.strip("/") + "/index.html", doc(title, desc, path, schemas, main, scripts=False))
    PAGES.append(path)
    return title, desc


def build_trust():
    out = []
    out.append(trust("/about/",
        ["About the Lien Waiver Generator | Who It Helps and Why", "About the Statutory Lien Waiver Generator for Contractors", "About Lien Waiver Generator | Free Browser-Only Tool"],
        "About the Lien Waiver Generator",
        "The Lien Waiver Generator helps contractors, subcontractors and bookkeepers format statutory lien waivers for 12 states without accounts or uploads.",
        ["Browser-only.", "Free preview.", "Clean PDF just $9.", "Built for contractors.", "No signup."],
        "<h2>What this tool is</h2><p>The Lien Waiver Generator is a free, browser-only formatting tool for the twelve U.S. states that publish statutory lien waiver forms or regulate them closely: Arizona, California, Florida, Georgia, Massachusetts, Michigan, Mississippi, Missouri, Nevada, Texas, Utah and Wyoming. It was built for subcontractors, suppliers and construction bookkeepers who send a waiver with every pay application and are tired of rebuilding the same document.</p>"
        "<h2>What it does</h2><p>You choose a state and one of four waiver types, enter the job and payment details, and the tool lays out a printable waiver with the right statutory citation, notice language, notary or witness block and an exceptions section for retention and disputed claims. Your company details can be saved in your own browser so the next waiver takes seconds.</p>"
        "<h2>What it does not do</h2><p>It is not a law firm, it does not provide legal advice, and it cannot certify that a particular waiver satisfies a particular statute for your situation. Statutes change, and courts read &ldquo;substantial compliance&rdquo; differently. Read the <a href=\"/lien-waiver-site/disclaimer/\">disclaimer</a>, compare the output with the current state code before signing, and ask a construction attorney about large or disputed jobs.</p>"
        "<h2>How the pricing works</h2><p>The preview and a watermarked draft PDF are free. A $9 receipt code removes the watermark on your device so you can print a clean copy. There are no accounts and no subscriptions. See the <a href=\"/lien-waiver-site/privacy/\">privacy page</a> for how your data is handled.</p>"
        "<h2>Data currency</h2><p>Statutory references were last reviewed in %s. If you spot a change in your state's law, please let us know so the data can be corrected.</p>" % REVIEWED,
        "AboutPage"))
    out.append(trust("/disclaimer/",
        ["Lien Waiver Disclaimer: Formatting Tool, Not Legal Advice", "Disclaimer: Our Lien Waiver Generator Is Not Legal Advice", "Disclaimer: Lien Waiver Generator Is Not a Law Firm"],
        "Disclaimer",
        "Lien Waiver Generator is a document-formatting tool, not a law firm. It gives no legal advice; verify every statutory form before signing.",
        ["Read before use.", "Consult an attorney.", "No attorney-client relationship."],
        "<h2>Formatting tool only</h2><p>Lien Waiver Generator is a document-formatting tool. It is not a law firm, it is not a substitute for a lawyer, and nothing on this website or in any generated document is legal advice. Using the tool does not create an attorney-client relationship.</p>"
        "<h2>Verify the statutory text</h2><p>Every generated waiver carries a notice reminding you to verify the exact statutory text against the current state code before execution. Statutes are amended, forms are revised, and courts decide what counts as &ldquo;substantially&rdquo; compliant. The wording produced here follows the structure of the relevant statutory form but may differ from the official text, so compare it word for word where your state requires strict conformity.</p>"
        "<h2>No guarantee of enforceability</h2><p>We make no promise that any waiver will be enforceable, accepted by an owner, lender, surety or title company, or sufficient to protect or release any lien, stop payment notice or bond right. Signing an unconditional waiver can give up your rights even if you have not been paid. Make that decision with care.</p>"
        "<h2>Your responsibility</h2><p>You are responsible for the accuracy of what you enter, for choosing the correct waiver type, for any required notarization, witnessing or sealing, and for meeting every deadline, including notices, lien filings and any affidavit of nonpayment. For high-value, disputed or complex projects, consult a licensed construction attorney in the state where the job is located.</p>"
        "<h2>Limitation of liability</h2><p>The tool and its content are provided as is. To the fullest extent permitted by law, the operators are not liable for losses arising from use of the tool, including unpaid amounts, lost lien rights or rejected documents.</p>",
        "WebPage"))
    out.append(trust("/privacy/",
        ["Privacy Policy | 100% Browser-Side Lien Waiver Generator", "Privacy: Lien Waiver Generator Runs 100% In Your Browser", "Privacy Policy | Lien Waiver Generator Browser-Only Tool"],
        "Privacy Policy",
        "Lien Waiver Generator runs in your browser. Form entries are never uploaded to a server, and saved company info stays in local storage.",
        ["No accounts.", "No uploads.", "Clear saved data anytime."],
        "<h2>Everything stays in your browser</h2><p>This site is a set of static pages. The generator is JavaScript that runs on your device. The company names, addresses, payment amounts, signatures and every other value you type are used to draw the waiver on your screen and are <strong>never uploaded to any server</strong> operated by this site.</p>"
        "<h2>What is stored on your device</h2><p>If you click &ldquo;Save My Company Info&rdquo;, your claimant name, address, phone, license number and signer details are saved in your browser's localStorage so they can pre-fill future waivers. Click &ldquo;Clear Saved Data&rdquo; to remove them at any time, or clear your browser's site data. If you unlock a clean PDF, the receipt code and a timestamp are also stored locally so the watermark stays off for a limited time on that device. Drawn signatures are held in memory only and are not saved.</p>"
        "<h2>Payments</h2><p>The $9 clean PDF unlock is sold through a third-party checkout provider. That provider collects your payment details and email under its own privacy policy. We do not receive the contents of any waiver you create.</p>"
        "<h2>Cookies and analytics</h2><p>This site does not set tracking cookies and does not include analytics scripts by default. If the operator adds privacy-respecting analytics later, it will not receive form contents. Your hosting provider may keep standard server logs such as IP address and requested page.</p>"
        "<h2>Questions</h2><p>Because no form data reaches us, there is nothing to export or delete on our side. To remove everything stored on your device, use the clear button in the generator or your browser's site-data settings.</p>",
        "WebPage"))
    return out


# ----------------------------------------------------------------------------
# data bundle, sitemap, robots
# ----------------------------------------------------------------------------
def write_data_js():
    keep = ["name", "abbr", "citation", "family", "release_scope", "statutory_forms", "warning", "alert", "notary_block", "witness_block",
            "seal_block", "double_notary_final", "notice_large", "forms"]
    data = {"forms": FORM_DEFS, "families": CFG["families"], "states": {}}
    for s, st in STATES.items():
        data["states"][s] = {k: st[k] for k in keep if k in st}
    write("assets/states-data.js", "/* generated by build.py from config/states.json */\nwindow.LW_DATA=%s;\n" % json.dumps(data, ensure_ascii=False, separators=(",", ":")))


def write_sitemap_robots():
    urls = "".join("  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>%s</priority></url>\n" %
                   (esc(url_for(p)), TODAY, "1.0" if p == "/" else ("0.8" if p.count("/") <= 2 and p != "/about/" else "0.7")) for p in PAGES)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)
    write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % SITE_URL)


def clean_generated():
    for s in STATE_ORDER:
        for f in FORMS:
            shutil.rmtree(ROOT / ("%s-%s" % (s, f)), ignore_errors=True)
    for d in ("states", "lien-waivers", "about", "disclaimer", "privacy"):
        shutil.rmtree(ROOT / d, ignore_errors=True)


def main():
    clean_generated()
    seen_titles, seen_desc = {}, {}

    def track(path, td):
        t, d = td
        assert t not in seen_titles, "duplicate title: %s (%s, %s)" % (t, path, seen_titles.get(t))
        assert d not in seen_desc, "duplicate description on %s" % path
        seen_titles[t] = path
        seen_desc[d] = path

    track("/", build_home())
    track("/lien-waivers/", build_hub())
    for s in STATE_ORDER:
        track(state_page_path(s), build_state_page(s))
    for s in STATE_ORDER:
        for f in FORMS:
            track(form_page_path(s, f), build_form_page(s, f))
    for i, td in enumerate(build_trust()):
        track("trust%d" % i, td)
    write_data_js()
    write_sitemap_robots()
    assert len(PAGES) == 65, "expected 65 pages, built %d" % len(PAGES)
    print("Built %d pages + sitemap.xml + robots.txt + assets/states-data.js?v=5 (SITE_URL=%s)" % (len(PAGES), SITE_URL))


if __name__ == "__main__":
    sys.exit(main())

