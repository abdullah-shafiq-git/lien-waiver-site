import pathlib, re

base = "/lien-waiver-site"
pattern = re.compile(r'(href|src)="/(?!lien-waiver-site/|/)')
updated = 0

for p in pathlib.Path(".").rglob("*.html"):
    text = p.read_text(encoding="utf-8")
    new_text, count = pattern.subn(rf'\1="{base}/', text)
    if count:
        p.write_text(new_text, encoding="utf-8")
        updated += 1

print(f"Done fixing HTML paths! Updated {updated} files.")
