# Vendored typefaces

All faces are licensed under the **SIL Open Font License 1.1** — free for
commercial use, embedding and redistribution (license texts in
`licenses/`, one per family, fetched with the fonts from
google/fonts). Sources: github.com/google/fonts, `ofl/` tree.

## The locked trio (round 6 — the shipping faces)

| File | Family | Role |
|---|---|---|
| `audiowide.ttf` | Audiowide | **KYBOS + QREG-2000** — the display voice (Handel Gothic lineage), locked round 6 |
| `michroma.ttf` | Michroma | **Descriptor line** — Eurostile Extended lineage (brand canon), justified to the face grid |
| `jura.ttf` | Jura (variable) | **Greek tagline** (only candidate with Greek); brand-listed alternate |

## Round-5 exploration faces (kept as historical reference)

| File | Family | Was |
|---|---|---|
| `share-tech-mono.ttf` | Share Tech Mono | round-5 `pair` data line (not shipped) |
| `orbitron.ttf` | Orbitron (variable) | lockup variant `stack` |
| `zen-dots.ttf` | Zen Dots | lockup variant `wide` |
| `chakra-petch.ttf` / `-semibold.ttf` | Chakra Petch | lockup variant `chakra` |
| `ibm-plex-mono.ttf` | IBM Plex Mono | lockup variant `tech` data line |
| `b612-mono.ttf` | B612 Mono | reference specimen (Airbus cockpit face) |

`web/` holds Latin(+Greek for Jura) subsets (`fontTools.subset`) used as
base64 data-URIs in the concept one-pager. Regenerate with:

    .venv/bin/python -m fontTools.subset brand/fonts/<f>.ttf \
        --unicodes="U+0020-007E" --output-file=brand/fonts/web/<f>-sub.ttf

(add `,U+0386-03CE` for Jura). For OpenSCAD renders set
`OPENSCAD_FONT_PATH=/path/to/kybos/brand/fonts`.
