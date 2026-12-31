#!/usr/bin/env python3
"""Build onepager.html from onepager-src.html.

Replaces every %%TOKEN%% placeholder with a base64 data URI of the
matching PNG in this directory. Token -> filename rule:
    A1_HERO -> a1-hero.png ; R3_DIE_FLUSH -> r3-die-flush.png
i.e. lowercase, underscores become dashes, '.png' appended.
"""
import base64, html, pathlib, re, sys

here = pathlib.Path(__file__).resolve().parent
fonts = here.parents[3] / "brand" / "fonts"
src = (here / "onepager-src.html").read_text()

def sub(m):
    tok = m.group(1)
    if tok.startswith("FONT_"):
        f = fonts / (tok[5:].lower().replace("_", "-") + ".ttf")
        if not f.exists():
            sys.exit(f"missing font for token {tok}: {f.name}")
        return "data:font/ttf;base64," + base64.b64encode(f.read_bytes()).decode()
    f = here / (tok.lower().replace("_", "-") + ".png")
    if not f.exists():
        sys.exit(f"missing image for token {tok}: {f.name}")
    return "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode()

out = re.sub(r"%%([A-Z0-9_]+)%%", sub, src)
# Include attribution with the self-contained page.
licenses = sorted((fonts / "licenses").glob("*-OFL.txt"))
if not licenses:
    sys.exit("missing font licenses")
credits = "<details><summary>Font licenses</summary><pre>" + html.escape(
    "\n".join(p.read_text() for p in licenses)
) + "</pre></details>"
out += credits
(here / "onepager.html").write_text(out)
print(f"onepager.html built: {len(out)/1e6:.1f} MB")
