#!/usr/bin/env python3
"""Makes the picture sheets for the README from the screenshots tests/tour.py leaves behind.

    python3 tests/tour.py; python3 tools/gallery.py /tmp/shots IBMPlexMono-Bold.ttf IBMPlexMono-Regular.ttf
"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont
SHOTS, BOLD, REG = sys.argv[1:4]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'images'); K = 1.25
SHEETS = {
    'print': ('While it prints', [('Heating', 'Warming up'), ('Printing', 'A tall part'), ('Wide', 'A wide part'), ('Flat', 'A flat part'), ('Paused', 'Paused'), ('Finished', 'Finished')]),
    'control': ('Tune it, feed it, move it', [('Edit', 'Live tuning'), ('Nudge', 'Nozzle height, live'), ('Load', 'Loading filament'), ('Drying', 'Drying filament'), ('Move', 'Moving'), ('Preheat', 'Preheat')]),
    'level': ('A level bed', [('Level', 'Bed plan'), ('Screw', 'Which way, how far'), ('Mapping', 'Probing'), ('Map_saved', 'Height map'), ('ZOffset', 'Paper test'), ('Probe', 'Probe test')]),
    'system': ('Everything else', [('Files_top', 'Files'), ('SleepPrint', 'Asleep, printing'), ('SleepDry', 'Asleep, drying'), ('Health', 'Pi health'), ('Error', 'Plain words when it fails'), ('About', 'About and updates')])}
for name, (title, shots) in SHEETS.items():
    w, h = round(272 * K), round(480 * K); g, top, cap = 28, 92, 46; im = Image.new('RGB', (g + (w + g) * len(shots), top + h + cap + 10), '#071B3F'); D = ImageDraw.Draw(im); D.text((g, 54), title, font=ImageFont.truetype(BOLD, 34), fill='#FFD84D', anchor='ls')
    for i, (f, c) in enumerate(shots):
        s = Image.open(glob.glob(os.path.join(SHOTS, '[0-9]*_%s.png' % f))[0]).convert('RGB').resize((w, h), Image.LANCZOS); x = g + i * (w + g); im.paste(s, (x, top)); D.rectangle((x - 1, top - 1, x + w, top + h), outline='#9CC2F7'); D.text((x, top + h + 32), c, font=ImageFont.truetype(REG, 20), fill='#CFE3FF', anchor='ls')
    im.save(os.path.join(OUT, name + '.png')); print(name, im.size)
