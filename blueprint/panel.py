"""A virtual screen: reads the exact bytes sent to the real one and draws them."""
import io, os, struct
from PIL import Image, ImageDraw
from . import dwin as d

PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'screen-pack', 'DWIN_SET')


class Panel:
    def __init__(self, pack=PACK):
        self.img = Image.new('RGB', (d.W, d.H)); self.draw = ImageDraw.Draw(self.img)
        self.shown = self.img.copy(); self.buf = b''; self.sram = bytearray(32768); self.light = 255
        self.bytes = 0; self.commands = 0; self.errors = []; self.hello = 0
        f = os.path.join(pack, '0T5UIC1.HZK'); self.font = open(f, 'rb').read() if os.path.exists(f) else None
        f = os.path.join(pack, '3.ICO'); self.ico = open(f, 'rb').read() if os.path.exists(f) else None
        self.cache = {}; f = os.path.join(pack, '0_start.jpg'); self.pics = {0: open(f, 'rb').read()} if os.path.exists(f) else {}

    def feed(self, data):
        self.bytes += len(data); self.buf += data
        while True:
            i = self.buf.find(b'\xaa')
            if i < 0:
                self.buf = b''; return
            j = self.buf.find(d.TAIL, i + 1)
            if j < 0:
                self.buf = self.buf[i:]; return
            if i:
                junk = self.buf[:i]
                if junk != d.TAIL: self.errors.append('stray bytes %r' % junk[:12])
            f = self.buf[i + 1:j]; self.buf = self.buf[j + 4:]
            try:
                self.run(f)
            except Exception as e:
                self.errors.append('%s in %r' % (e, f[:24]))
            self.commands += 1

    def glyph(self, font, ch, fg, bg):
        k = (font, ch, fg, bg)
        if k in self.cache: return self.cache[k]
        w, h = d.FONTS[font]; st = (w + 7) // 8
        off = sum(((a + 7) // 8) * b * 128 for f, (a, b) in d.FONTS.items() if f < font) + ch * st * h
        m = Image.frombytes('1', (st * 8, h), self.font[off:off + st * h]).crop((0, 0, w, h)) if self.font else Image.new('1', (w, h))
        self.cache[k] = m; return m

    def run(self, f):
        c, p = f[0], f[1:]; D = self.draw; col = lambda v: d.unrgb(v)
        if len(f) > 260: raise ValueError('command of %d bytes' % len(f))
        if c == 0x00: self.hello += 1
        elif c == 0x01: D.rectangle((0, 0, d.W, d.H), fill=col(struct.unpack('>H', p)[0]))
        elif c == 0x03:
            v = struct.unpack('>%dH' % (len(p) // 2), p); pts = list(zip(v[1::2], v[2::2]))
            if any(x >= d.W or y >= d.H for x, y in pts): raise ValueError('point off screen')
            D.line(pts, fill=col(v[0])); D.point(pts, fill=col(v[0]))
        elif c == 0x05:
            m, k, a, b, x, y = struct.unpack('>BHHHHH', p)
            if x < a or y < b: raise ValueError('rectangle inside out')
            D.rectangle((a, b, x, y), fill=col(k) if m else None, outline=col(k))
        elif c == 0x11:
            m, fg, bg, x, y = struct.unpack('>BHHHH', p[:9]); x += 1; n = m & 15; w, h = d.FONTS[n]; s = p[9:]
            if x + w * len(s) > d.W or y + h > d.H: raise ValueError('text off screen')
            for ch in s:
                if m & 0x40: D.rectangle((x, y, x + w - 1, y + h - 1), fill=col(bg))
                self.img.paste(col(fg), (x, y, x + w, y + h), self.glyph(n, ch & 127, fg, bg)); x += w
        elif c == 0x22:
            if p[0] or p[1] not in self.pics: raise ValueError('no such picture')
            self.img.paste(Image.open(io.BytesIO(self.pics[p[1]])).convert('RGB').rotate(-90, expand=True), (0, 0))
        elif c == 0x33:
            if p[:2] != b'\x5a\xa5': raise ValueError('bad picture command')
            self.pics[p[2]] = bytes(self.sram)
        elif c == 0x23:
            x, y, m, n = struct.unpack('>HHBB', p[:6])
            if not self.ico: raise ValueError('no icon pack')
            w, h, off, ln = struct.unpack('>HHI', self.ico[n * 16:n * 16 + 8])[0:3] + (int.from_bytes(self.ico[n * 16 + 8:n * 16 + 11], 'big'),)
            self.img.paste(Image.open(io.BytesIO(self.ico[off:off + ln])).convert('RGB'), (x, y))
        elif c == 0x24:
            x, y, m, a = struct.unpack('>HHBH', p); im = Image.open(io.BytesIO(bytes(self.sram[a:]))).convert('RGB')
            if x + im.width > d.W or y + im.height > d.H: raise ValueError('picture off screen')
            self.img.paste(im, (x, y))
        elif c == 0x30: self.light = p[0]
        elif c == 0x31:
            m, a = struct.unpack('>BH', p[:3]); self.sram[a:a + len(p) - 3] = p[3:]
        elif c == 0x34: pass
        elif c == 0x3D: self.shown = self.img.copy()
        else: raise ValueError('unknown command %02x' % c)

    def view(self):
        """What the eye sees, backlight included."""
        if self.light >= 200: return self.shown
        k = .12 + .88 * self.light / 200 if self.light else 0
        return self.shown.point(lambda v: int(v * k))
