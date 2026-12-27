#!/usr/bin/env python3
"""Draws the project's cover and icon in the style of the start picture.

    python3 tools/brand.py IBMPlexMono-Bold.ttf IBMPlexMono-Regular.ttf
"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = os.path.join(ROOT, 'docs', 'images'); BOLD, REG = sys.argv[1:3]
NAVY, SUB, GRID, LINE, SOFT, WHITE, YELLOW = '#0B2C63', '#113570', '#1A427F', '#9CC2F7', '#5F86BF', '#EAF3FF', '#FFD84D'
FRONT, SIDE, TOP, EDGE = '#1F56B4', '#123F86', '#5E93E6', '#3E78D2'
HT, DEP = 162., 44.; C30, S30 = math.cos(math.radians(30)), .5


class Sheet:
    """Coordinates are in final pixels. Drawn three times as large, then scaled down."""
    def __init__(self, w, h, ss=3): self.w, self.h, self.k = w, h, ss; self.im = Image.new('RGB', (w * ss, h * ss), NAVY); self.d = ImageDraw.Draw(self.im)
    def s(self, p): return [(x * self.k, y * self.k) for x, y in p]
    def line(self, *p, c=LINE, w=1.):
        n = max(1, round(w * self.k)); q = self.s(p); self.d.line(q, fill=c, width=n, joint='curve')
        if n > 4:
            for x, y in (q[0], q[-1]): self.d.ellipse((x - n / 2 + .5, y - n / 2 + .5, x + n / 2 - .5, y + n / 2 - .5), fill=c)
    def poly(self, *p, fill): self.d.polygon(self.s(p), fill=fill)
    def rect(self, x0, y0, x1, y1, c=LINE, w=1., fill=None):
        if fill: self.poly((x0, y0), (x1, y0), (x1, y1), (x0, y1), fill=fill)
        self.line((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), c=c, w=w)
    def dash(self, a, b, c=LINE, w=1., on=8., off=7.):
        L = math.dist(a, b) or 1; t = 0.
        while t < L: e = min(L, t + on); self.line(*((a[0] + (b[0] - a[0]) * q / L, a[1] + (b[1] - a[1]) * q / L) for q in (t, e)), c=c, w=w); t += on + off
    def text(self, x, y, s, f=REG, n=20, c=WHITE, gap=0.):
        ft = ImageFont.truetype(f, int(n * self.k)); x *= self.k
        for ch in s: self.d.text((x, y * self.k), ch, font=ft, fill=c, anchor='ls'); x += ft.getlength(ch) + gap * self.k
        return x / self.k - gap
    def grid(self, step, w=1.):
        for i in range(self.w // step + 2): self.line((i * step, 0), (i * step, self.h), c=SUB if i % 2 else GRID, w=w)
        for i in range(self.h // step + 2): self.line((0, i * step), (self.w, i * step), c=SUB if i % 2 else GRID, w=w)
    def done(self): return self.im.resize((self.w, self.h), Image.LANCZOS)


def letter():
    N = 620; g = Image.new('L', (N, N)); ImageDraw.Draw(g).text((N / 2, N * .86), 'B', font=ImageFont.truetype(BOLD, 700), fill=255, anchor='ms'); g = g.crop(g.getbbox()).point(lambda v: 255 * (v > 127)); return g


G = letter(); GW, GH = G.size; PX = G.load(); LW = HT * GW / GH * 1.06


def runs(z):
    r = min(GH - 1, max(0, int((1 - z / HT) * GH))); out = []; a = None
    for i in range(GW + 1):
        on = i < GW and PX[i, r]
        if on and a is None: a = i
        if not on and a is not None: out.append((a / GW * LW, i / GW * LW)); a = None
    return out


def part(sh, ox, oy, u, step=2., printed=.74, w=1.2, nozzle=1., ghost=True, bed=True, lay=.45, wire=None):
    """The B on its bed. (ox, oy) is the bottom front left corner, u the size of one unit in pixels."""
    P = lambda x, y, z: (ox + ((x + y) * C30) * u, oy + ((x - y) * S30 - z) * u); W = w * u; line = sh.line; now = HT * printed
    if bed:
        b = [(-16, -14), (LW + 18, -14), (LW + 18, DEP + 16), (-16, DEP + 16)]; sh.poly(*(P(x, y, 0) for x, y in b), fill='#0E3473'); line(*(P(x, y, 0) for x, y in b + b[:1]), c=LINE, w=W * .85)
        line(P(-16, -14, 0), P(-16, -14, -5), P(LW + 18, -14, -5), P(LW + 18, DEP + 16, -5), P(LW + 18, DEP + 16, 0), c=LINE, w=W * .85); line(P(LW + 18, -14, 0), P(LW + 18, -14, -5), c=LINE, w=W * .85)
    if ghost:
        for y, c in ((DEP, '#5C8BD0'), (0, '#BFD8FF')):
            zs = [now + i * .5 for i in range(int((HT - now) * 2))]
            for i, (a, b) in enumerate(zip(zs, zs[1:])):
                A, B = runs(a), runs(b)
                if len(A) == len(B) and i % 12 < 7:
                    for (p0, p1), (q0, q1) in zip(A, B): line(P(p0, y, a), P(q0, y, b), c=c, w=W * .7); line(P(p1, y, a), P(q1, y, b), c=c, w=W * .7)
            r = runs(HT - 1)[0]; sh.dash(P(r[0], y, HT), P(r[1], y, HT), c=c, w=W * .7, on=4 * u, off=3 * u)
        for x in runs(HT - 1)[0]: sh.dash(P(x, 0, HT), P(x, DEP, HT), c='#BFD8FF', w=W * .7, on=4 * u, off=3 * u)
    # every point of the outline, printed from the bottom up
    fine = min(step, .5); z = 0.
    while z < now:
        last = z + fine >= now; at = int(z / step) * step; new = z - at < fine
        for x0, x1 in runs(z + fine / 2):
            sh.poly(P(x0, 0, z), P(x1, 0, z), P(x1, 0, z + fine), P(x0, 0, z + fine), fill=FRONT); sh.poly(P(x1, 0, z), P(x1, DEP, z), P(x1, DEP, z + fine), P(x1, 0, z + fine), fill=SIDE)
            sh.poly(P(x0, 0, z + fine), P(x1, 0, z + fine), P(x1, DEP, z + fine), P(x0, DEP, z + fine), fill=YELLOW if last else TOP)
            if lay and new and z: line(P(x0, 0, z), P(x1, 0, z), c=EDGE, w=lay * u); line(P(x1, 0, z), P(x1, DEP, z), c='#2358AE', w=lay * u)
            if not z: line(P(x0, 0, 0), P(x1, 0, 0), P(x1, DEP, 0), c=WHITE, w=W)
        z += fine
    top = z; peak = max((max(r[1] for r in runs(q / 2)), q / 2) for q in range(2, int(HT * .52))); q = 0.
    while q < top - .6:
        a, b = runs(q), runs(q + .5)
        if len(a) == len(b):
            for (a0, a1), (b0, b1) in zip(a, b): line(P(a0, 0, q), P(b0, 0, q + .5), c=WHITE, w=W); line(P(a1, 0, q), P(b1, 0, q + .5), c=WHITE, w=W)
            if q > peak[1] * .55 and a[-1][1] - b[-1][1] < 2 and not (HT * .46 < q < HT * .56 and a[-1][1] < peak[0] * .93): line(P(a[-1][1], DEP, q), P(b[-1][1], DEP, q + .5), c=WHITE, w=W)
        else:
            m = a if len(a) > len(b) else b
            for (u0, u1), (v0, v1) in zip(m, m[1:]): line(P(u1, 0, q + .25), P(v0, 0, q + .25), c=WHITE, w=W)
        q += .5
    for x0, x1 in runs(top - .25): t = [P(x0, 0, top), P(x1, 0, top), P(x1, DEP, top), P(x0, DEP, top)]; sh.poly(*t, fill=YELLOW); line(*t, t[0], c='#FFF0B8', w=W * .9)
    if nozzle:
        k = nozzle * u; r = runs(top - 1)[-1]; nx, ny = P((r[0] + r[1]) / 2, DEP * .5, top); tip = [(nx - 3 * k, ny - k), (nx + 3 * k, ny - k), (nx + 12 * k, ny - 14 * k), (nx - 12 * k, ny - 14 * k)]
        bx, by = wire or (nx + 46 * k, ny - 86 * k); y0 = ny - 50 * k; line(*((nx + (bx - nx) * (t / 60) ** 2.4, y0 + (by - y0) * t / 60) for t in range(61)), c=YELLOW, w=W * 1.8)
        sh.poly(*tip, fill=NAVY); line(*tip, tip[0], c=WHITE, w=W * 1.15); sh.rect(nx - 19 * k, y0, nx + 19 * k, ny - 14 * k, c=WHITE, w=W * 1.15, fill=NAVY)
        for i in range(4): line((nx - 13 * k, ny - (43 - i * 7) * k), (nx + 13 * k, ny - (43 - i * 7) * k), c=LINE, w=W * .85)
    return P, top


def cover():
    sh = Sheet(1280, 640); sh.grid(20, .9); X0, Y0, X1, Y1 = 24, 24, 1256, 616; sh.rect(X0, Y0, X1, Y1, w=2.4); sh.rect(X0 + 14, Y0 + 14, X1 - 14, Y1 - 14, c=SOFT, w=1.2)
    for i in range(1, 8): x = X0 + (X1 - X0) * i / 8; sh.line((x, Y0), (x, Y0 + 14), w=1.2); sh.line((x, Y1 - 14), (x, Y1), w=1.2)
    for i in range(1, 4): y = Y0 + (Y1 - Y0) * i / 4; sh.line((X0, y), (X0 + 14, y), w=1.2); sh.line((X1 - 14, y), (X1, y), w=1.2)
    ox, oy, u = 184, 426, 2.0; P, top = part(sh, ox, oy, u, w=1.0, wire=(560, 38)); y0, y1, yn = P(0, 0, 0)[1], P(0, 0, HT)[1], P(0, 0, top)[1]
    for y in (y0, y1): sh.line((90, y), (ox - 9, y), c=SOFT, w=1.4)
    def arrow(x, a, b, c):
        sh.line((x, a), (x, b), c=c, w=2.2)
        for q, s in ((a, -1), (b, 1)): sh.poly((x, q), (x - 5.5, q + 15 * s), (x + 5.5, q + 15 * s), fill=c)
    arrow(100, y0, y1, '#7FA8E4'); sh.line((112, yn), (ox - 9, yn), c=YELLOW, w=1.8); arrow(126, y0, yn, YELLOW)
    x = 604
    e = sh.text(x, 226, 'BLUEPRINT', BOLD, 98, WHITE, 8.6); sh.line((x + 2, 254), (e - 2, 254), c=YELLOW, w=5); sh.text(x + 2, 298, 'for Klipper', REG, 34, LINE, 3)
    sh.text(x + 2, 366, 'Your Ender 3 V2’s original screen,', REG, 25, WHITE); sh.text(x + 2, 400, 'back at work.', REG, 25, YELLOW)
    a, b, m = x + 2, e - 2, 446; w = b - a; sh.rect(a, m, b, 534, w=2.2, fill=NAVY); t = [a + w * i / 4 for i in range(4)]
    for q in t[1:]: sh.line((q, m), (q, 534), w=1.8)
    for q, (h, v) in zip(t, (('Developed by', 'iQ860'), ('New parts', 'None'), ('New cables', 'None'), ('Rewiring', 'None'))): sh.text(q + 14, m + 30, h, REG, 17, LINE); sh.text(q + 14, m + 66, v, BOLD, 28, YELLOW if v == 'None' else WHITE)
    return sh.done()


def icon(small=False):
    """1024 x 1024. The small one leaves out what would blur in a browser tab."""
    sh = Sheet(1024, 1024, 2)
    if small: part(sh, 187, 738, 4.6, step=40, w=3., nozzle=0, ghost=False, bed=False, lay=0, printed=.74); return sh.done()
    sh.grid(64, 2.4); part(sh, 264, 690, 3.4, step=5.5, w=1.9, nozzle=1.0, bed=True, lay=.6, wire=(850, -20)); return sh.done()


def flow():
    """The path from the screen to the program, for "How it works"."""
    sh = Sheet(1280, 500); sh.grid(20, .9); sh.rect(12, 12, 1267, 487, w=2)
    def mid(x, y, s, f=REG, n=20, c=WHITE): w = ImageFont.truetype(f, int(n * sh.k)).getlength(s) / sh.k; sh.text(x - w / 2, y, s, f, n, c)
    def arrow(x0, x1, y, c):
        q = 1 if x1 > x0 else -1; sh.line((x0, y), (x1 - 12 * q, y), c=c, w=3.4); sh.poly((x1, y), (x1 - 17 * q, y - 9), (x1 - 17 * q, y + 9), fill=c)
    def link(x0, x1, name, there, back):
        m = (x0 + x1) / 2; mid(m, 178, name[0], BOLD, 21); mid(m, 204, name[1], BOLD, 21); arrow(x1 - 8, x0 + 8, 240, YELLOW); mid(m, 268, there, REG, 18, YELLOW); arrow(x0 + 8, x1 - 8, 296, LINE); mid(m, 324, back, REG, 18, LINE)
    # the screen, with its knob
    x, y, w, h = 44, 92, 206, 318; sh.rect(x, y, x + w, y + h, c=WHITE, w=3, fill=NAVY); sh.rect(x + 28, y + 20, x + w - 28, y + 222, c=LINE, w=2, fill='#0E3473')
    part(sh, x + 70, y + 172, .6, step=4, w=2.2, nozzle=1., ghost=False, bed=True, lay=.6, wire=(x + 158, y + 22))
    for r, c, g in ((27, WHITE, NAVY), (16, LINE, NAVY)): k = sh.k; X, Y = (x + w / 2) * k, (y + 270) * k; sh.d.ellipse((X - r * k, Y - r * k, X + r * k, Y + r * k), fill=g, outline=c, width=round(2.4 * k))
    mid(x + w / 2, 62, 'Screen', BOLD, 28); mid(x + w / 2, 446, 'and its knob', REG, 20, LINE)
    link(250, 452, ('Original', 'cable'), 'drawings', 'knob')
    # the mainboard with the relay
    x, w = 452, 230; sh.rect(x, y, x + w, y + h, c=WHITE, w=3, fill='#0E3473'); mid(x + w / 2, 62, 'Mainboard', BOLD, 28)
    for q in ((x + 18, y + 18), (x + w - 18, y + 18), (x + 18, y + h - 18), (x + w - 18, y + h - 18)): sh.d.ellipse([v * sh.k for v in (q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7)], outline=LINE, width=6)
    X0, Y0, X1, Y1 = x + 42, y + 88, x + w - 42, y + 230
    for i in range(6):
        v = X0 + 16 + i * (X1 - X0 - 32) / 5; sh.line((v, Y0 - 15), (v, Y0), w=3); sh.line((v, Y1), (v, Y1 + 15), w=3)
    sh.rect(X0, Y0, X1, Y1, c=YELLOW, w=3, fill=NAVY); mid(x + w / 2, 244, 'Relay', BOLD, 27, YELLOW); mid(x + w / 2, 276, 'passes it on', REG, 17, LINE); mid(x + w / 2, 446, 'flashed once', REG, 20, LINE)
    link(682, 866, ('USB', 'cable'), 'drawings', 'knob')
    # the Pi, with both programs
    x, w = 866, 370; sh.rect(x, y, x + w, y + h, c=WHITE, w=3, fill='#0E3473'); mid(x + w / 2, 62, 'Raspberry Pi', BOLD, 28); a, b = x + 26, x + w - 26
    sh.rect(a, y + 24, b, y + 118, c=LINE, w=2.4, fill=NAVY); mid(x + w / 2, y + 66, 'Klipper', BOLD, 27); mid(x + w / 2, y + 98, 'with the add-on', REG, 19, LINE)
    sh.rect(a, y + 200, b, y + 294, c=YELLOW, w=3, fill=NAVY); mid(x + w / 2, y + 242, 'Blueprint', BOLD, 27, YELLOW); mid(x + w / 2, y + 274, 'draws every page', REG, 19, LINE)
    for X, q0, q1, c in ((x + w / 2 - 14, y + 194, y + 124, YELLOW), (x + w / 2 + 14, y + 124, y + 194, LINE)):
        s = 1 if q1 > q0 else -1; sh.line((X, q0), (X, q1 - 12 * s), c=c, w=3.4); sh.poly((X, q1), (X - 9, q1 - 17 * s), (X + 9, q1 - 17 * s), fill=c)
    mid(x + w / 2, 446, 'updates over the network', REG, 20, LINE)
    return sh.done()


def rounded(im, r=.21):
    n = im.size[0]; m = Image.new('L', (n * 2, n * 2)); ImageDraw.Draw(m).rounded_rectangle((0, 0, n * 2 - 1, n * 2 - 1), n * 2 * r, fill=255); im = im.convert('RGBA'); im.putalpha(m.resize((n, n), Image.LANCZOS)); return im


if __name__ == '__main__':
    flow().save(os.path.join(OUT, 'how-it-works.png'), optimize=True)
    cover().save(os.path.join(OUT, 'cover.png'), optimize=True); i = icon(); i.save(os.path.join(OUT, 'icon-square.png')); rounded(i).resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'icon.png')); rounded(icon(True)).resize((64, 64), Image.LANCZOS).save(os.path.join(ROOT, 'assets', 'favicon.png'))
