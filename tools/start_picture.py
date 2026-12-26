#!/usr/bin/env python3
"""Draws the start picture: a letter B being printed on a drawing sheet.

    python3 tools/start_picture.py IBMPlexMono-Bold.ttf IBMPlexMono-Regular.ttf
"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, ROOT)
from blueprint import dwin as d

BOLD, REG = sys.argv[1:3]
K = 4; W, H = 272, 480
NAVY, SUB, GRID, LINE, WHITE, YELLOW = '#0B2C63', '#113570', '#1A427F', '#9CC2F7', '#EAF3FF', '#FFD84D'
FRONT, SIDE, TOP, EDGE = '#1F56B4', '#123F86', '#5E93E6', '#3E78D2'
im = Image.new('RGB', (W * K, H * K), NAVY); D = ImageDraw.Draw(im)
S = lambda *p: [(x * K, y * K) for x, y in p]
F = lambda f, n: ImageFont.truetype(f, int(n * K))


def line(*p, c=LINE, w=1.): D.line(S(*p), fill=c, width=max(1, round(w * K)), joint='curve')
def rect(x0, y0, x1, y1, c=LINE, w=1., fill=None): fill and D.rectangle(S((x0, y0), (x1, y1)), fill=fill); line((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), c=c, w=w)
def dash(a, b, c=LINE, w=1., on=4, off=3.5):
    L = math.dist(a, b) or 1; k = 0
    while k < L: e = min(L, k + on); line(*((a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L) for t in (k, e)), c=c, w=w); k += on + off
def text(x, y, s, f=REG, n=11, c=WHITE, anchor='ls', gap=0):
    ft = F(f, n)
    if not gap: D.text((x * K, y * K), s, font=ft, fill=c, anchor=anchor); return
    w = sum(ft.getlength(ch) for ch in s) + gap * K * (len(s) - 1); x = x * K - (w / 2 if anchor[0] == 'm' else 0)
    for ch in s: D.text((x, y * K), ch, font=ft, fill=c, anchor='ls'); x += ft.getlength(ch) + gap * K


# the sheet
for i in range(4, W, 12): line((i, 0), (i, H), c=GRID if (i - 4) % 24 == 12 else SUB, w=.5)
for i in range(0, H, 12): line((0, i), (W, i), c=GRID if i % 24 == 0 else SUB, w=.5)
rect(6, 6, W - 7, H - 7, w=1.2); rect(14, 14, W - 15, H - 15, c='#5F86BF', w=.6)
for i in range(1, 4): x = 6 + (W - 13) * i / 4; line((x, 6), (x, 14), w=.6)
for i in range(1, 6): y = 6 + (H - 13) * i / 6; line((6, y), (14, y), w=.6); line((W - 15, y), (W - 7, y), w=.6)

# the letter, printed up to 58 %: stacked layers, exactly like the real part view
N = 620; g = Image.new('L', (N, N)); gd = ImageDraw.Draw(g); gd.text((N / 2, N * .86), 'B', font=ImageFont.truetype(BOLD, 700), fill=255, anchor='ms'); bb = g.getbbox(); g = g.crop(bb).point(lambda v: 255 * (v > 127)); gw, gh = g.size; px = g.load()
HT = 162.; LW = HT * gw / gh * 1.06; DEP = 44.; ox, oy = 70., 226.; C, SN = math.cos(math.radians(30)), math.sin(math.radians(30))
P = lambda x, y, z: (ox + (x + y) * C, oy + (x - y) * SN - z)
def runs(z):
    r = min(gh - 1, max(0, int((1 - z / HT) * gh))); out = []; a = None
    for i in range(gw + 1):
        on = i < gw and px[i, r]
        if on and a is None: a = i
        if not on and a is not None: out.append((a / gw * LW, i / gw * LW)); a = None
    return out
now, step = HT * .74, 2.0; edges = []
# what is still to come
for y, c in ((DEP, '#5C8BD0'), (0, '#BFD8FF')):
    prev = None; z = now
    pts = {}
    while z < HT: pts[z] = runs(z); z += 1.
    zs = sorted(pts)
    for a, b in zip(zs, zs[1:]):
        if len(pts[a]) == len(pts[b]) and int((a - now)) % 6 < 4:
            for (p0, p1), (q0, q1) in zip(pts[a], pts[b]): line(P(p0, y, a), P(q0, y, b), c=c, w=.9); line(P(p1, y, a), P(q1, y, b), c=c, w=.9)
        elif len(pts[a]) != len(pts[b]):
            for r in pts[b] if len(pts[b]) < len(pts[a]) else pts[a]: dash(P(r[0] + 14, y, b), P(r[1] - 10, y, b), c=c, w=.9)
    r = pts[zs[-1]][0]; dash(P(r[0], y, HT), P(r[1], y, HT), c=c, w=.9)
r = runs(HT - 1)[0]; [dash(P(x, 0, HT), P(x, DEP, HT), c='#BFD8FF', w=.9) for x in r]
# the shadow on the bed
D.polygon(S(P(-16, -14, 0), P(LW + 18, -14, 0), P(LW + 18, DEP + 16, 0), P(-16, DEP + 16, 0)), fill='#0E3473'); line(P(-16, -14, 0), P(LW + 18, -14, 0), P(LW + 18, DEP + 16, 0), P(-16, DEP + 16, 0), P(-16, -14, 0), c=LINE, w=1)
line(P(-16, -14, 0), P(-16, -14, -5), P(LW + 18, -14, -5), P(LW + 18, DEP + 16, -5), P(LW + 18, DEP + 16, 0), c=LINE, w=1); line(P(LW + 18, -14, 0), P(LW + 18, -14, -5), c=LINE, w=1)
z = 0.
while z < now:
    last = z + step >= now
    for x0, x1 in runs(z + step / 2):
        D.polygon(S(P(x0, 0, z), P(x1, 0, z), P(x1, 0, z + step), P(x0, 0, z + step)), fill=FRONT); D.polygon(S(P(x1, 0, z), P(x1, DEP, z), P(x1, DEP, z + step), P(x1, 0, z + step)), fill=SIDE)
        D.polygon(S(P(x0, 0, z + step), P(x1, 0, z + step), P(x1, DEP, z + step), P(x0, DEP, z + step)), fill=YELLOW if last else TOP)
        line(P(x0, 0, z), P(x1, 0, z), c=EDGE, w=.45); line(P(x1, 0, z), P(x1, DEP, z), c='#2358AE', w=.45)
        if z == 0: line(P(x0, 0, 0), P(x1, 0, 0), P(x1, DEP, 0), c=WHITE, w=1.1)
        if last: line(P(x0, 0, z + step), P(x1, 0, z + step), P(x1, DEP, z + step), P(x0, DEP, z + step), P(x0, 0, z + step), c='#FFF0B8', w=1.1)
    z += step
top = z
# crisp outline: the whole front face, and the far edge where it can be seen
peak = max((max(r[1] for r in runs(q / 2)), q / 2) for q in range(2, int(HT * .52))); q = .4
while q < top - step - .4:
    a, b = runs(q), runs(q + .5)
    if len(a) == len(b):
        for (a0, a1), (b0, b1) in zip(a, b): line(P(a0, 0, q), P(b0, 0, q + .5), c=WHITE, w=1.2); line(P(a1, 0, q), P(b1, 0, q + .5), c=WHITE, w=1.2)
        if q > peak[1] * .55 and a[-1][1] - b[-1][1] < 2 and not (HT * .46 < q < HT * .56 and a[-1][1] < peak[0] * .93): line(P(a[-1][1], DEP, q), P(b[-1][1], DEP, q + .5), c=WHITE, w=1.2)
    else:
        m, n = (a, b) if len(a) > len(b) else (b, a)
        for (u0, u1), (v0, v1) in zip(m, m[1:]): line(P(u1, 0, q + .25), P(v0, 0, q + .25), c=WHITE, w=1.2)
    q += .5

# the nozzle on the current layer
rr = runs(top - 1); nx, ny = P(rr[-1][0] + (rr[-1][1] - rr[-1][0]) * .5, DEP * .5, top)
D.polygon(S((nx - 3, ny - 1), (nx + 3, ny - 1), (nx + 12, ny - 14), (nx - 12, ny - 14)), fill=NAVY); line((nx - 3, ny - 1), (nx + 3, ny - 1), (nx + 12, ny - 14), (nx - 12, ny - 14), (nx - 3, ny - 1), c=WHITE, w=1.4)
rect(nx - 19, ny - 50, nx + 19, ny - 14, c=WHITE, w=1.4, fill=NAVY)
for i in range(4): line((nx - 13, ny - 43 + i * 7), (nx + 13, ny - 43 + i * 7), c=LINE, w=1)
line(*((nx + 46 * (t / 20) ** 2.4, ny - 50 - (ny - 50 - 14) * t / 20) for t in range(21)), c=YELLOW, w=2.2)

# dimensions
dx = 40; y0, y1, yn = P(0, 0, 0)[1], P(0, 0, HT)[1], P(0, 0, top)[1]
for y in (y0, y1): line((dx - 6, y), (P(0, 0, 0)[0] - 5, y), c='#5F86BF', w=.7)
def arrow(x, a, b, c):
    line((x, a), (x, b), c=c, w=1.1)
    for q, s in ((a, -1), (b, 1)): D.polygon(S((x, q), (x - 2.6, q - 7 * s), (x + 2.6, q - 7 * s)), fill=c)
arrow(dx - 8, y0, y1, '#7FA8E4'); line((dx - 2, yn), (P(0, 0, 0)[0] - 5, yn), c=YELLOW, w=.9); arrow(dx + 4, y0, yn, YELLOW)

# the name and the title block
text(W / 2, 352, 'BLUEPRINT', BOLD, 34, WHITE, 'ms', gap=4.4); line((24, 362), (W - 25, 362), c=YELLOW, w=2)
text(W / 2, 379, 'for Klipper', REG, 12.5, LINE, 'ms', gap=1.2)
rect(14, 392, W - 15, H - 15, w=1.2, fill=NAVY); line((14, 428), (W - 15, 428), w=1); line((166, 428), (166, H - 15), w=1)
text(22, 439, 'Developed by', REG, 8.5, LINE); text(22, 457, 'iQ860', BOLD, 14); text(174, 439, 'Scale', REG, 8.5, LINE); text(174, 457, '1 : 1', BOLD, 14)
text(22, 416, 'Waiting for the Pi', REG, 15, YELLOW)
im = im.resize((W, H), Image.LANCZOS)
im.save(os.path.join(ROOT, 'assets', 'start.png')); j = d.jpeg_bytes(im.rotate(90, expand=True), 90); assert len(j) <= 32000
open(os.path.join(ROOT, 'screen-pack', 'DWIN_SET', '0_start.jpg'), 'wb').write(j); print('start picture', len(j), 'bytes')
