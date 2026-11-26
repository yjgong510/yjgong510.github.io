"""Thumbnail (640x480) for the MeSMA paper (Actuators 2026, 15, 469), from the published Figs. 1 and 8:
the planar SMA mesh stretched (martensite) and contracted after heating, both at the figure's common scale and
top-aligned so the contraction reads directly, plus the compression sleeve on the forearm before/after (Fig. 8c).
Proportional scaling and cropping only.  Usage: python3 mesh_thumb.py FIGDIR OUT.jpg
"""
import sys
from PIL import Image
D, OUT = sys.argv[1:3]
f1 = Image.open(D + '/fig-000.png').convert('RGB')     # Fig. 1
f8 = Image.open(D + '/fig-014.png').convert('RGB')     # Fig. 8
H = 480
stretched = f1.crop((64, 36, 458, 883))                # same pixel scale in the figure (clamp widths match)
contracted = f1.crop((1355, 36, 1749, 533))
s = H / stretched.height
sz = lambda im: (round(im.width * s), round(im.height * s))
stretched, contracted = stretched.resize(sz(stretched), Image.LANCZOS), contracted.resize(sz(contracted), Image.LANCZOS)
arrows = f1.crop((835, 262, 975, 462))                 # "Heat / Stretch" arrows of Fig. 1
canvas = Image.new('RGB', (640, H), 'white')
canvas.paste(stretched, (0, 0))
x2 = stretched.width + 6
canvas.paste(contracted, (x2, 0))
free = H - contracted.height
a = arrows.resize((round(arrows.width * 0.85), round(arrows.height * 0.85)), Image.LANCZOS)
canvas.paste(a, (x2 + (contracted.width - a.width) // 2, contracted.height + (free - a.height) // 2))
x3 = x2 + contracted.width + 6
w3 = 640 - x3
h3 = (H - 6) // 2
for k, box in enumerate(((998, 542, 1309, 894), (1413, 542, 1724, 894))):   # Fig. 8c before / after
    ph = f8.crop(box)
    cw = round(ph.height * w3 / h3)                    # crop width for the slot's aspect, centred
    ph = ph.crop(((ph.width - cw) // 2, 0, (ph.width - cw) // 2 + cw, ph.height)).resize((w3, h3), Image.LANCZOS)
    canvas.paste(ph, (x3, k * (h3 + 6)))
canvas.save(OUT, quality=90)
print(stretched.size, contracted.size, (w3, h3))
