"""Large digits kept on the screen as icons: name -> width, height, font px, colour, background, characters."""
LIB = 3
SETS = {
    'day': (52, 72, 88, '#FFD84D', '#0B2C63', '0123456789.-+%°'),
    'night': (52, 72, 88, '#5F86BF', '#050F24', '0123456789:%h'),
}


def index(name, ch):
    n = 0
    for k, s in SETS.items():
        if k == name:
            return n + s[5].index(ch) if ch in s[5] else None
        n += len(s[5])
