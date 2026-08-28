# Rejected studies

Not candidates. Kept because each one is the evidence behind a decision,
and re-deriving a picture is more expensive than keeping it.

## `east-print-texture.png`

`tools/render.py --print-texture` — layer lines and micro-roughness on the
printed parts, same camera, same rig, same samples as
`../east.png`. Built as an argument that the smooth marketing set was
flattering the object: on the vertical walls, which is most of what
`east.png` and `seam.png` are, a real print does show a ridge every layer.

**Ruled against by the owner, 2026-08-28:**

> *"i dont want it to look printed, that was never a goal"*
> *"lets make it smooth yet fdm"*

So the marketing set stays smooth, `--print-texture` stays off in
`just marketing`, and the honesty this study was built to supply is
supplied in words instead — `docs/print-profile.md` §0 states the ceiling
plainly: **only bed-contact surfaces are truly smooth, vertical walls always
carry texture, and sanding the sides is not available because the cyan seam
band is 0.20 mm of coloured plastic on a 45° facet.**

The rendered texture also no longer matches the process: it was a **0.15 mm
PLA** model, and the product is **0.10 mm PETG**. The flag's defaults have
been updated; this image has not been re-rendered and will not be.
