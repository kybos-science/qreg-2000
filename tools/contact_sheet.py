#!/usr/bin/env python3
"""Lay rendered frames side by side as ONE decision sheet.

The point of this tool is narrow and worth stating: a choice between three
0.10 mm differences is not a choice anybody can make from three separate
files opened one after another. Side by side, at the same scale, under one
caption, it takes two seconds.

Brand ground is Space Navy #0B1526 with a single Quantum Cyan accent, and
the labels are monospace microcaps with wide tracking -- brand/README.md.

    uv run --with pillow python3 tools/contact_sheet.py \
        --out sheet.png --title "THE CYAN HAIRLINE" \
        --note "one line, three heights" \
        "0.70 MM::a.png" "0.80 MM::b.png"
"""
import argparse, os, sys

from PIL import Image, ImageDraw, ImageFont

NAVY = (0x0B, 0x15, 0x26)
CYAN = (0x4F, 0xC3, 0xE0)
WHITE = (0xF2, 0xF5, 0xF3)
DIM = (0x8F, 0xA1, 0xB3)

HERE = os.path.dirname(os.path.abspath(__file__))
MONO = os.path.join(HERE, "..", "brand", "fonts", "ibm-plex-mono.ttf")


def font(px):
    try:
        return ImageFont.truetype(MONO, px)
    except OSError:
        return ImageFont.load_default()


def tracked(d, xy, text, f, fill, track):
    """Draw with letter spacing. Pillow has no tracking, so step per glyph."""
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + track
    return x - xy[0] - track


def tracked_w(d, text, f, track):
    return sum(d.textlength(c, font=f) for c in text) + track * (len(text) - 1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("panes", nargs="+", help='"LABEL::path.png", in order')
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--note", default="", help="one line under the title")
    ap.add_argument("--caption", action="append", default=[],
                    help="one per pane, in the same order; may repeat")
    ap.add_argument("--cols", type=int, default=0, help="0 = one row")
    ap.add_argument("--pane-width", type=int, default=1100)
    a = ap.parse_args(argv)

    items = []
    for p in a.panes:
        if "::" not in p:
            sys.exit(f"pane {p!r} is not LABEL::path")
        label, path = p.split("::", 1)
        if not os.path.exists(path):
            sys.exit(f"missing frame: {path}")
        items.append((label.upper(), path))

    cols = a.cols or len(items)
    rows = (len(items) + cols - 1) // cols

    pw = a.pane_width
    src = [Image.open(p).convert("RGB") for _, p in items]
    ph = round(pw * src[0].height / src[0].width)

    f_title, f_label, f_cap = font(40), font(27), font(23)
    pad, gap = 54, 30
    # 172, not 132: at 132 the note line ran into the cyan rule under the
    # title. A decision sheet whose own caption is unreadable is not one.
    head = 172 if a.title else pad
    lab_h = 46
    cap_h = 40 if a.caption else 0

    W = pad * 2 + cols * pw + (cols - 1) * gap
    H = head + rows * (lab_h + ph + cap_h + gap) - gap + pad

    sheet = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(sheet)

    if a.title:
        tracked(d, (pad, pad - 8), a.title, f_title, WHITE, 5)
        if a.note:
            d.text((pad, pad + 54), a.note, font=f_cap, fill=DIM)
        # the one accent: the brand's horizon, as a rule under the title
        d.rectangle([pad, head - 30, W - pad, head - 28], fill=CYAN)

    for i, (label, _) in enumerate(items):
        r, c = divmod(i, cols)
        x = pad + c * (pw + gap)
        y = head + r * (lab_h + ph + cap_h + gap)
        tracked(d, (x, y), label, f_label, CYAN, 4)
        im = src[i].resize((pw, ph), Image.LANCZOS)
        sheet.paste(im, (x, y + lab_h))
        if i < len(a.caption):
            d.text((x, y + lab_h + ph + 10), a.caption[i], font=f_cap, fill=DIM)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    sheet.save(a.out)
    print(f"  {a.out}  {W} x {H}  ({len(items)} panes)")


if __name__ == "__main__":
    main()
