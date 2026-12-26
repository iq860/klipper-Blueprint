"""Printers that are not the author's: no probe, no height map, no screws, no macros. Random knob use must never break a page,
and the program must never offer or send something this printer doesn't have."""
import asyncio, logging, os, random, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path[:0] = [R, os.path.join(R, 'tests')]
import fake
from blueprint.app import App, settings
from blueprint.panel import Panel
from blueprint import screens as S
errs = []


class H(logging.Handler):
    def emit(self, r):
        if r.exc_info: errs.append(repr(r.exc_info[1]) + ' in ' + r.getMessage())


KINDS = {'bare': ('bltouch', 'bed_mesh', 'screws_tilt_adjust', 'firmware_retraction', 'macros'), 'probe only': ('screws_tilt_adjust', 'firmware_retraction', 'macros', 'bltouch>probe'), 'no probe, with macros': ('bltouch', 'bed_mesh', 'screws_tilt_adjust')}


async def one(kind, drop, port):
    f = fake.Fake('/tmp/bare%d.sock' % port, port); os.path.exists(f.sock) and os.remove(f.sock)
    if 'bltouch>probe' in drop: f.cfg['probe'] = f.cfg.pop('bltouch')
    for d in drop:
        if d == 'macros': f.cfg = {k: v for k, v in f.cfg.items() if not k.startswith('gcode_macro')}
        else: f.cfg.pop(d, None); f.st.pop(d, None)
    if 'bltouch' in drop: f.st.pop('manual_probe', None)
    await f.up(); c = settings(None); c.update(klipper=f.sock, moonraker='http://127.0.0.1:%d' % port, sleep_idle=0, sleep_print=0, sleep_dry=0); p = Panel(); a = App(c, None, False, p); t = asyncio.ensure_future(a.main())
    while a.P.link != 'ready': await asyncio.sleep(.05)
    seen = set(); random.seed(port); await asyncio.sleep(.5)
    for i in range(1500):
        if i % 400 == 200: f.begin('Sensor_snug_rings.gcode', 3000, .5)
        if i % 400 == 390: f.put(print_stats={'state': 'standby'})
        r = random.random(); a.knob(random.choice((-3, -1, 1, 1, 2)), 0, False) if r < .55 else a.knob(0, 1, False) if r < .93 else a.hold(); await asyncio.sleep(.008); seen.add(a.top.name())
    sent = {x.split()[0].upper() for x in f.log if x.split()}; bad = set()
    if 'bltouch' in drop: bad |= sent & {'PROBE_ACCURACY', 'PROBE_CALIBRATE', 'BED_MESH_CALIBRATE', 'SCREWS_TILT_CALCULATE', 'Z_OFFSET_APPLY_PROBE'}
    if 'macros' in drop: bad |= sent & {'DRY_FILAMENT', 'STOP_DRYING', 'PURGE_LINE', 'UNLOAD_FILAMENT', 'SCREW_TILT'}
    if 'firmware_retraction' in drop: bad |= sent & {'SET_RETRACTION'}
    print('%-24s %d pages, not possible here but sent: %s, panel errors: %s' % (kind, len(seen), sorted(bad) or 'none', p.errors[:2] or 'none')); t.cancel(); return bool(bad or p.errors)


async def main():
    logging.basicConfig(level=logging.CRITICAL); logging.getLogger('blueprint').addHandler(H()); logging.getLogger('blueprint').setLevel(logging.INFO); logging.getLogger('blueprint').propagate = False
    n = 0
    for i, (k, d) in enumerate(KINDS.items()): n += await one(k, d, 8101 + i)
    for e in sorted(set(errs)): print('EXCEPTION', e)
    print('OK' if not n and not errs else 'FAILED'); os._exit(bool(n or errs))
asyncio.run(main())
