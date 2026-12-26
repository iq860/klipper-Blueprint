#!/usr/bin/env python3
"""Build the one-time screen pack (font and large digits).

    python3 tools/build_pack.py IBMPlexMono-Medium.ttf IBMPlexMono-SemiBold.ttf

Writes screen-pack/DWIN_SET. The font and icon file layout was learned from
klipper-dwin-ui (MIT). IBM Plex Mono is under the SIL Open Font License.
"""
import os, struct, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from blueprint import dwin as d

OUT = os.path.join(ROOT, 'screen-pack', 'DWIN_SET'); os.makedirs(OUT, exist_ok=True)
MED, SEMI = sys.argv[1:3]
SLOT = {v: k for k, v in d.GLYPHS.items()}


def symbol(ch, w, h):
    """Symbols IBM Plex Mono lacks, drawn to match."""
    im = Image.new('1', (w, h)); D = ImageDraw.Draw(im); cx, cy, r = w / 2 - .5, h * .52, w * .36; t = max(1, round(w / 9))
    tri = {'▲': [(cx, cy - r), (cx + r, cy + r), (cx - r, cy + r)], '▼': [(cx, cy + r), (cx + r, cy - r), (cx - r, cy - r)],
           '►': [(cx + r, cy), (cx - r, cy - r), (cx - r, cy + r)], '◄': [(cx - r, cy), (cx + r, cy - r), (cx + r, cy + r)]}
    if ch in tri: D.polygon(tri[ch], fill=1)
    elif ch == '✓': D.line([(cx - r, cy), (cx - r * .3, cy + r * .8), (cx + r, cy - r * .9)], fill=1, width=t + 1)
    return im


hzk = b''
for n, (w, h) in d.FONTS.items():
    f = ImageFont.truetype(SEMI if w >= 10 else MED, max(1, int(w / .6 + (.4 if w < 12 else 0))))
    asc, desc = f.getmetrics(); st = (w + 7) // 8; capt = f.getbbox('H', anchor='ls'); base = round((h - capt[1] * -1) / 2 + -capt[1]) + (1 if h > 24 else 0)
    for code in range(128):
        ch = SLOT.get(code) or (chr(code) if 32 <= code < 127 else None); im = Image.new('1', (w, h))
        if ch in ('▲', '▼', '►', '◄', '✓'): im = symbol(ch, w, h)
        elif ch: D = ImageDraw.Draw(im); D.fontmode = '1'; D.text((round((w - f.getlength(ch)) / 2), base), ch, font=f, fill=1, anchor='ls')
        full = Image.new('1', (st * 8, h)); full.paste(im, (0, 0)); hzk += full.tobytes()
assert len(hzk) == 125440, len(hzk)
open(os.path.join(OUT, '0T5UIC1.HZK'), 'wb').write(hzk)

# Large digits as icons: the built-in fonts stop at 32 x 64
from blueprint.big import SETS
entries = []
for name, (w, h, px, fg, bg, chars) in SETS.items():
    f = ImageFont.truetype(SEMI, px)
    for ch in chars:
        im = Image.new('RGB', (w * 4, h * 4), bg); f4 = ImageFont.truetype(SEMI, px * 4); cap = -f4.getbbox('0', anchor='ls')[1]
        ImageDraw.Draw(im).text((w * 2, (h * 4 + cap) / 2), ch, font=f4, fill=fg, anchor='ms'); im = im.resize((w, h), Image.LANCZOS); entries.append((w, h, im))
blob, directory = b'', b''
for w, h, im in entries:
    j = d.jpeg_bytes(im, 92); off = 4096 + len(blob)
    if off // 32768 != (off + len(j)) // 32768:   # keep every icon inside one 32 KB block
        pad = 32768 - off % 32768; blob += b'\xff' * pad; off += pad
    directory += struct.pack('>HHI', w, h, off) + len(j).to_bytes(3, 'big') + b'\0' * 5; blob += j
ico = directory.ljust(4096, b'\0') + blob
assert len(ico) < 6 * 32768, len(ico)     # blocks 3 to 8 are free on the stock screen
open(os.path.join(OUT, '3.ICO'), 'wb').write(ico); print(len(entries), 'icons', len(ico), 'bytes')
print('The start picture has its own tool: tools/start_picture.py')
