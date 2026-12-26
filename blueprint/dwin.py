"""Commands for the DWIN T5UIC1 screen (272 x 480, Ender 3 V2).

Every command is AA, a code, data, then CC 33 C3 3C. Numbers are big-endian
and colours are RGB565. The command set was checked against Marlin's
dwin_api.cpp, and against klipper-dwin-ui and Petrel, which run on real screens.
"""
import struct

W, H = 272, 480
TAIL = b'\xcc\x33\xc3\x3c'
# Built-in font number -> cell size
FONTS = {0: (6, 12), 1: (8, 16), 2: (10, 20), 3: (12, 24), 4: (14, 28), 5: (16, 32), 6: (20, 40), 7: (24, 48), 8: (28, 56), 9: (32, 64)}
# Symbols the custom font keeps in unused slots (same places as klipper-dwin-ui)
GLYPHS = {'°': 1, '←': 2, '→': 3, '↑': 4, '↓': 5, '…': 6, '•': 7, '±': 0x0e, '×': 0x0f, '▲': 0x10, '▼': 0x11, '►': 0x12, '◄': 0x13, '✓': 0x14, 'µ': 0x15}
PLAIN = {'°': ' ', '←': '<', '→': '>', '↑': '^', '↓': 'v', '…': '.', '•': '*', '±': '~', '×': 'x', '▲': '^', '▼': 'v', '►': '>', '◄': '<', '✓': '*', 'µ': 'u', '’': "'", '–': '-'}
custom_font = True


def rgb(h):
    """'#0B2C63' -> RGB565"""
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return (r & 0xF8) << 8 | (g & 0xFC) << 3 | b >> 3


def unrgb(c):
    r, g, b = c >> 11, c >> 5 & 63, c & 31
    return r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2


def frame(code, data=b''): return b'\xaa' + bytes((code,)) + data + TAIL


def _x(v): return max(0, min(W - 1, int(round(v))))
def _y(v): return max(0, min(H - 1, int(round(v))))


HELLO = frame(0x00)
UPDATE = frame(0x3D)
def upright(): return frame(0x34, b'\x5a\xa5\x01')
def backlight(level): return frame(0x30, bytes((max(0, min(255, int(level))),)))
def clear(c): return frame(0x01, struct.pack('>H', c))
def saved_picture(n=0): return frame(0x22, bytes((0, n)))            # show a full picture from permanent memory
def keep_picture(n=0): return frame(0x33, bytes((0x5A, 0xA5, n)))     # memory -> permanent, takes up to 2 s, 100,000 times at most
def rect(c, x0, y0, x1, y1, mode=1): return frame(0x05, struct.pack('>BHHHHH', mode, c, _x(x0), _y(y0), _x(x1), _y(y1)))
def icon(lib, n, x, y): return frame(0x23, struct.pack('>HHBB', _x(x), _y(y), 0x80 | lib, n))


POLY = 40   # points per command, well inside the screen's buffer


def poly(c, pts):
    """One line through all the points."""
    q = [(_x(x), _y(y)) for x, y in pts]
    p = [q[0]] + [b for a, b in zip(q, q[1:]) if a != b]
    if len(p) == 1:
        p *= 2
    out = b''
    for i in range(0, len(p) - 1, POLY - 1):
        out += frame(0x03, struct.pack('>H', c) + b''.join(struct.pack('>HH', *v) for v in p[i:i + POLY]))
    return out


def encode(s):
    out = bytearray()
    for ch in s:
        if custom_font and ch in GLYPHS:
            out.append(GLYPHS[ch])
        else:
            ch = PLAIN.get(ch, ch)
            out.append(ord(ch) if 32 <= ord(ch) < 127 else 63)
    return bytes(out)


def text(x, y, s, font, fg, bg=None):
    """bg=None leaves the background; otherwise every cell is painted.
    The real screen draws all text one pixel further right than asked, hence x - 1."""
    room = max(0, (W - int(x)) // FONTS[font][0])
    return frame(0x11, struct.pack('>BHHHH', (0x40 if bg is not None else 0) | font, fg, bg or 0, _x(x - 1), _y(y)) + encode(s)[:room])


def picture(x, y, jpeg, addr=0):
    """Store a small JPEG in the screen's memory and show it."""
    if len(jpeg) > 32768 - addr:
        raise ValueError('picture too large')
    if TAIL in jpeg:
        raise ValueError('picture contains the end marker')
    out = b''.join(frame(0x31, struct.pack('>BH', 0x5A, addr + i) + jpeg[i:i + 128]) for i in range(0, len(jpeg), 128))
    return out + frame(0x24, struct.pack('>HHBH', _x(x), _y(y), 0x80, addr))


def split_jpeg(j):
    """(header, place of the size in it, the rest). Pictures made alike share their header."""
    i, at = 2, None
    while j[i] == 0xFF:
        m = j[i + 1]; n = j[i + 2] << 8 | j[i + 3]
        if m == 0xC0: at = i + 5
        i += 2 + n
        if m == 0xDA: return j[:i], at, j[i:]
    raise ValueError('not a baseline JPEG')


def store(addr, data): return b''.join(frame(0x31, struct.pack('>BH', 0x5A, addr + i) + data[i:i + 128]) for i in range(0, len(data), 128))


def picture_again(x, y, jpeg, have):
    """Like picture(), when the screen's memory still holds the header 'have'. Returns (bytes, header now there)."""
    h, at, rest = split_jpeg(jpeg)
    if have is None or len(have) != len(h) or have[:at] != h[:at] or have[at + 4:] != h[at + 4:]: out = store(0, h)
    else: out = store(at, h[at:at + 4]) if have != h else b''
    return out + store(len(h), rest) + frame(0x24, struct.pack('>HHBH', _x(x), _y(y), 0x80, 0)), h


def jpeg_bytes(img, quality=88):
    """Baseline 4:2:0, the kind the screen decodes, without the end marker inside."""
    import io
    for q in range(quality, 40, -7):
        b = io.BytesIO(); img.save(b, 'JPEG', quality=q, subsampling=2, optimize=False)
        if TAIL not in b.getvalue() and len(b.getvalue()) < 32000:
            return b.getvalue()
    raise ValueError('cannot encode picture')
