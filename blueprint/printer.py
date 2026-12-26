"""What we know about the printer, and the picture of the part."""
import asyncio, io, math, os, sys, tempfile, threading, time
from PIL import Image, ImageOps
from . import dwin as d
from .net import Closed, Refused, quote

WATCH = {'webhooks': None, 'print_stats': None, 'virtual_sdcard': None, 'pause_resume': None, 'idle_timeout': None, 'fan': ['speed'],
         'extruder': ['temperature', 'target', 'pressure_advance', 'can_extrude'], 'heater_bed': ['temperature', 'target'],
         'gcode_move': ['speed_factor', 'extrude_factor', 'homing_origin', 'gcode_position'], 'motion_report': ['live_position'],
         'toolhead': ['homed_axes', 'position', 'axis_minimum', 'axis_maximum', 'max_velocity', 'max_accel'],
         'bed_mesh': ['profile_name', 'probed_matrix', 'mesh_matrix', 'mesh_min', 'mesh_max', 'profiles'], 'screws_tilt_adjust': None, 'manual_probe': None, 'firmware_retraction': None}


class Pic:
    """A picture cut in small tiles, so a change only sends the tiles it touched."""
    STEP, WIDE = 16, 48

    def __init__(self, w, h): self.w, self.h = w, h; self.rowsdata = {}; self.raw = {}

    @property
    def tiles(self): return [(x, y, w, h, j) for (y, x), (w, h, j) in sorted(self.rowsdata.items())]

    def put(self, r0, img):
        """img covers whole rows of tiles starting at r0"""
        for y in range(0, img.height, self.STEP):
            for x in range(0, img.width, self.WIDE):
                c = img.crop((x, y, min(img.width, x + self.WIDE), min(img.height, y + self.STEP))); raw = c.tobytes(); k = (r0 + y, x)
                if self.raw.get(k) != raw: self.raw[k] = raw; self.rowsdata[k] = (c.width, c.height, d.jpeg_bytes(c))


def paper(w, h, gx, gy):
    im = Image.new('RGB', (w, h), '#0B2C63'); px = im.load()
    for y in range(h):
        for x in range(w):
            if (x + gx - 16) % 24 == 0 or (y + gy) % 24 == 0: px[x, y] = (0x1A, 0x42, 0x7F)
    return im


def blueprint_photo(png, w, h, gx, gy):
    """Recolour a slicer preview so it belongs on the blueprint."""
    im = Image.open(io.BytesIO(png)).convert('RGBA'); bb = im.getchannel('A').getbbox() or (0, 0) + im.size; im = im.crop(bb)
    k = min(w / im.width, h / im.height); im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    a = im.getchannel('A'); g = ImageOps.autocontrast(im.convert('L'), cutoff=1, mask=a.point(lambda v: 255 if v > 128 else 0) if a.getbbox() else None)
    col = ImageOps.colorize(g, '#0F3A80', '#CFE3FF', '#2A62BC'); ox, oy = (w - im.width) // 2, (h - im.height) // 2
    out = paper(w, h, gx, gy); out.paste(col, (ox, oy), a); p = Pic(w, h); p.put(0, out); return p


class PartWorker:
    """Draws the printed part in its own low-priority thread."""
    def __init__(self, wake): self.wake = wake; self.lock = threading.Lock(); self.clear()

    def clear(self): self.path = None; self.part = None; self.pic = None; self.state = 'none'; self.layer = 0; self.layers = 0; self.z = 0; self.height = 0; self.shape = None; self.head = None; self.frac = 0; self.last = -1

    def start(self, path):
        self.clear(); self.path = path; self.state = 'drawing'; threading.Thread(target=self._load, args=(path,), daemon=True).start()

    def _nice(self):
        if not sys.platform.startswith("linux"): return
        try: os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 15)
        except (AttributeError, OSError): pass

    def _load(self, path):
        from .part import Part
        try:
            self._nice(); p = Part(path)
            with self.lock:
                if self.path != path: return
                self.shape = p.shape; self.layers, self.height = p.layers, p.height; self.wake()
                if self.shape == 'flat': self.box = (14, 44, 244, 213)
                else:
                    self.box = (12, 20, 148, 300) if self.shape == 'tall' else (14, 26, 226, 222); p.best_view(self.box[2], self.box[3]); self._marks(p)
                self.part = p; self.state = 'ready'
        except Exception as e:
            self.state = 'failed'; self.error = str(e)
        self.wake()

    def _marks(self, p):
        """Where the height line goes. Tall: from the highest corner to the bed below it, to scale.
        Wide: beside the whole drawing, because there most of its height is depth."""
        self.x = self.box[0] + (self.box[2] - p.w) // 2 if self.shape == 'wide' else self.box[0]
        self.y = self.box[1] + (self.box[3] - p.h) // 2 if self.shape == 'wide' else self.box[1] + self.box[3] - p.h
        top, foot = (int(p.tip + .5), min(p.h - 1, int(p.foot + .5))) if self.shape == 'tall' else (1, p.h - 2); p.marks(top, foot)
        self.tip, self.base, self.right = self.y + top, self.y + foot, self.x + p.w; self.up = (foot - top) / max(p.height, .01)

    def advance(self, pos, final=False):
        """Bring the picture up to this place in the file. Call off the main thread."""
        with self.lock:
            p = self.part
            if not p: return False
            self._nice(); seg = p.segments if final else p.seg_at(pos); layer = p.layer_of(max(1, seg)); whole = p.layer_end(layer - 1) if layer > 1 else 0
            self.frac = (seg - whole) / max(1, p.layer_end(layer) - whole); self.layer, self.z = layer, p.layer_z(layer)
            if self.shape == 'flat':
                if seg == self.last: return False
                x, y, w, h = self.box; raw, self.head = p.flat(layer, seg, w, h, x, y); pic = Pic(w, h); pic.put(0, Image.frombytes('RGB', (w, h), raw)); self.pic = pic; self.last = seg; self.x, self.y = x, y; return True
            # Whole layers only: half a layer is less than one pixel high
            show = seg if final or self.frac > .98 else whole or seg
            if show == self.last and self.pic: return False
            p.paint(show); rng = p.dirty()
            if not rng and self.pic: self.last = show; return False
            fresh = self.pic is None; pic = Pic(p.w, p.h); S = Pic.STEP
            if not fresh: pic.rowsdata = dict(self.pic.rowsdata); pic.raw = dict(self.pic.raw)
            r0, r1 = (0, p.h - 1) if fresh or final else (rng[0] // S * S, min(p.h - 1, rng[1] // S * S + S - 1))
            pic.put(r0, Image.frombytes('RGB', (p.w, r1 - r0 + 1), p.rows(r0, r1, not final, self.x, self.y))); self.pic = pic; self.last = show; return True


def hm(s):
    s = max(0, int(s)); h, m = s // 3600, s % 3600 // 60
    return '%dh %02dm' % (h, m) if h else '%dm %02ds' % (m, s % 60) if m < 10 else '%dm' % m


def smooth(m, k=3):
    """Fill in k steps between the points of a saved height map, for drawing."""
    def row(v):
        o = []
        for i in range(len(v) - 1):
            a, b, c, e = v[max(0, i - 1)], v[i], v[i + 1], v[min(len(v) - 1, i + 2)]
            for t in (n / k for n in range(k)): o.append(b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - e + t * (3 * (b - c) + e - a))))
        return o + [v[-1]]
    r = [row(x) for x in m]; return [list(x) for x in zip(*(row(list(c)) for c in zip(*r)))]


def clock(t=None): return time.strftime('%H:%M', time.localtime(t))


def pretty(fn):
    import re
    n = os.path.basename(fn).rsplit('.', 1)[0]; n = re.split(r'_0\.\d+mm|_\d+h\d+m|_PLA|_PETG', n)[0]; n = re.sub(r'[_]+', ' ', n).strip(); return n[:1].upper() + n[1:]


class Printer:
    def __init__(self, conf): self.conf = conf; self.s = {}; self.link = 'offline'; self.cfg = {}; self.files = None; self.meta = {}; self.pi = {}; self.totals = {}; self.lines = []; self.version = 0; self.dry = None

    def merge(self, st):
        for k, v in st.items(): self.s.setdefault(k, {}).update(v)
        self.version += 1

    def g(self, obj, key, default=0):
        v = self.s.get(obj, {}).get(key); return default if v is None else v

    @property
    def job(self): return self.g('print_stats', 'state', 'standby') if self.link == 'ready' else 'standby'
    @property
    def active(self): return self.job in ('printing', 'paused')
    @property
    def nozzle(self): return self.g('extruder', 'temperature'), self.g('extruder', 'target')
    @property
    def bed(self): return self.g('heater_bed', 'temperature'), self.g('heater_bed', 'target')
    @property
    def file(self): return self.g('print_stats', 'filename', '')

    @property
    def progress(self):
        m = self.meta.get(self.file) or {}; pos, size = self.g('virtual_sdcard', 'file_position'), self.g('virtual_sdcard', 'file_size') or 1; a, b = m.get('gcode_start_byte') or 0, m.get('gcode_end_byte') or size
        return max(0., min(1., (pos - a) / max(1, b - a)))

    @property
    def left(self):
        """Trust the slicer at first, then the pace of this print."""
        dur = self.g('print_stats', 'print_duration'); p = self.progress; est = (self.meta.get(self.file) or {}).get('estimated_time')
        pace = dur / p if p > .002 else None
        if est and pace: k = min(1, p / .2); tot = (1 - k) * max(est * 1.08, dur + 60) + k * pace
        else: tot = est or pace
        return None if tot is None else max(0, tot - dur)

    @property
    def heating(self):
        return self.job == 'printing' and self.g('print_stats', 'print_duration') < 1 and self.g('print_stats', 'filament_used') < 1

    def mesh(self):
        """The height map: (surface, tapped points, loaded). Klipper unloads it at every restart,
        and the start code loads it again for a print, so fall back to the saved one."""
        q = self.g('bed_mesh', 'probed_matrix', []); m = self.g('bed_mesh', 'mesh_matrix', [])
        if q and q[0]: return m if m and m[0] else q, q, True
        pr = self.g('bed_mesh', 'profiles', {}) or {}; q = (pr.get('default') or {}).get('points') or []
        if not q or len(q) < 2 or len(q[0]) < 2: return [], [], False
        if getattr(self, '_saved', (None,))[0] != q: self._saved = (q, smooth(q))
        return self._saved[1], q, False

    def homed(self): return all(c in self.g('toolhead', 'homed_axes', '') for c in 'xyz')
    PROBES = ('bltouch', 'probe', 'smart_effector', 'load_cell_probe')
    def probe(self, key, default=None):
        """A setting of whichever probe this printer has."""
        s = next((self.cfg[k] for k in self.PROBES if k in self.cfg), None) or next((v for k, v in self.cfg.items() if k.startswith('probe_eddy_current ')), {}); return s.get(key, default)
    @property
    def has_probe(self): return any(k in self.cfg for k in self.PROBES) or any(k.startswith('probe_eddy_current ') for k in self.cfg)
    @property
    def middle(self):
        hi, lo = self.g('toolhead', 'axis_maximum', [235, 235]), self.g('toolhead', 'axis_minimum', [0, 0]); return (max(0, lo[0]) + hi[0]) / 2, (max(0, lo[1]) + hi[1]) / 2

    def setting(self, sec, key, default=None): return self.cfg.get(sec, {}).get(key, default)
    def macros(self):
        hide = set(self.conf['macros_hide'].split()); return [k.split(' ', 1)[1] for k in self.cfg if k.startswith('gcode_macro ') and not k.split(' ', 1)[1].startswith('_') and k.split(' ', 1)[1].lower() not in hide]
    def has_macro(self, n): return ('gcode_macro ' + n).lower() in {k.lower() for k in self.cfg}

    def drying(self):
        """DRY_FILAMENT stretches the idle timeout to its own length; that is how we see it from anywhere."""
        base = self.setting('idle_timeout', 'timeout', 600); now = self.g('idle_timeout', 'idle_timeout', base); t = self.bed[1]
        if self.link != 'ready' or self.active or now <= base + 60 or not 30 <= t <= 80: self.dry = None; return None
        total = now - 600
        if not self.dry or self.dry['total'] != total: self.dry = {'total': total, 'start': time.time(), 'temp': t}
        self.dry['temp'] = t; return self.dry
