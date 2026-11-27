"""TACTS top-view graphic for the BRL Phase 2 avoidance shots, driven by the logged run.

Log: WORK/brl/k5/avoi1.npy (+ .hdr, one column name per line) = 05.연구/00.Multi DoF joint/02.Data/23.240216_팔 통합/
20240216_6DOF/8_avoi1.xlsx, sheet lvtemporary_523399, 100 Hz. TACTS_angle is the contact angle reported by the balloon
skin sensor (160 = no contact). Zones and colours follow the BRL 5th-year kick-off deck, slide 17 ("Top view"):
1 = 0-90°, 2 = 90-180°, 3 = 180-270°, 4 = 270-360° (the arm-link side), angles clockwise from the upper-left diagonal.
Slide text: zones 1, 3 -> shoulder horizontal ab/adduction, zones 2, 4 -> shoulder ab/adduction. The log agrees:
zone 4 -> SP1 0->30 (abduction), zone 2 -> SP1 30->0, zone 3 -> SP3 +20, zone 1 -> SP3 -20; a touch on a side the arm
has already moved away from changes nothing.
Video sync: Avoidance_ToJH/00.Avoidandcewitharm.mp4 is three 1x cuts of 240216_팔 통합 q123/08.avoidance.MOV
(iPhone, 2024-02-16 22:54:15). t_log = t_raw + 100.16 (arm-region motion energy vs logged joint speed, r = 0.85;
100.13-100.18 within each cut), so t_log = t_edit + 120.53 (edit 0-16.77 s), + 129.33 (16.80-24.03 s),
+ 154.11 (24.07 s-).
"""
import numpy as np
from PIL import Image, ImageDraw
from paths import WORK
from fonts import font as fnt

IDLE = 160.0
CUTS = [(0.0, 16.785, 120.53), (16.785, 24.05, 129.33), (24.05, 99.0, 154.11)]
PALE = {1: (180, 199, 231), 2: (253, 233, 175), 3: (181, 215, 159), 4: (205, 205, 205)}    # deck fills next to the ring
VIVID = {1: (68, 114, 196), 2: (255, 192, 0), 3: (112, 173, 71), 4: (118, 118, 118)}
RED, INK, GREY = (220, 38, 38), (25, 25, 25), (105, 105, 105)
Q1_COL, Q3_COL = (25, 25, 25), (124, 58, 237)
REACTION = {'abd': 'Shoulder abduction', 'add': 'Shoulder adduction', 'hor': 'Shoulder horizontal ab/adduction'}


def log_time(t_edit):
    for a, b, off in CUTS:
        if a <= t_edit < b:
            return t_edit + off
    raise ValueError(t_edit)


def zone_of(angle):
    return 1 + int((angle % 360) // 90)


def unit(angle):
    """Screen direction (x right, y down) of a TACTS angle: zone 1 up, 2 right, 3 down, 4 left."""
    p = np.radians(angle - 45.0)
    return np.sin(p), -np.cos(p)


class Run:
    """The logged run: touches, setpoint changes and shoulder angles."""
    def __init__(self):
        d = WORK + '/brl/k5/'
        A = np.load(d + 'avoi1.npy')
        c = {n: i for i, n in enumerate(open(d + 'avoi1.hdr', encoding='utf-8').read().split('\n'))}
        self.t = np.arange(len(A)) * 0.01
        self.ang = A[:, c['TACTS_angle']]
        self.q1, self.q3 = A[:, c['q1']], A[:, c['q3']]
        act = np.abs(self.ang - IDLE) > 0.5
        self.touches, s0 = [], None                 # (t_start, t_end, last angle)
        for k in range(len(act)):
            if act[k] and s0 is None:
                s0 = k
            if s0 is not None and (not act[k] or k == len(act) - 1):
                self.touches.append((self.t[s0], self.t[k - 1] + 0.01, self.ang[k - 1])); s0 = None
        self.changes = []                           # (t, zone, kind)
        for col, kinds in (('SP1', None), ('SP3', 'hor')):
            x = A[:, c[col]]
            for k in np.flatnonzero(np.abs(np.diff(x)) > 1e-6) + 1:
                j = k
                while j > 0 and not act[j]:
                    j -= 1
                z = zone_of(self.ang[j])
                kind = kinds or ('abd' if x[k] > x[k - 1] else 'add')
                want = {'abd': 4, 'add': 2}.get(kind) or (3 if x[k] > x[k - 1] else 1)
                assert z == want, (self.t[k], col, z, want)
                self.changes.append((self.t[k], z, kind))
        self.changes.sort()

    def state(self, t):
        """Display state at log time t: contact angle and its fade, pulse age, latest reaction and its fade."""
        st = {'angle': None, 'alpha': 0.0, 'pulse': None, 'zone': None, 'react': None, 'react_alpha': 0.0, 'react_zone': None}
        last = [x for x in self.touches if x[0] <= t]
        if last:
            t0, t1, a_end = last[-1]
            if t < t1:
                k = min(len(self.t) - 1, int(round(t / 0.01)))
                a = self.ang[k] if abs(self.ang[k] - IDLE) > 0.5 else a_end
                st['angle'], st['alpha'] = a, 1.0
            elif t < t1 + 0.6:
                st['angle'], st['alpha'] = a_end, 1.0 - (t - t1) / 0.6
            if st['angle'] is not None:
                st['zone'] = zone_of(st['angle'])
                st['pulse'] = t - t0 if t - t0 < 0.7 else None
                st['touch_start'] = t0
        ch = [x for x in self.changes if x[0] <= t]
        if ch:
            tc, z, kind = ch[-1]
            age = t - tc
            if age < 2.4:
                st['react'], st['react_zone'] = kind, z
                st['react_alpha'] = min(1.0, age / 0.15) if age < 1.9 else max(0.0, 1 - (age - 1.9) / 0.5)
                st['react_start'] = tc
        return st


class Ring:
    """Top view of the balloon skin sensor (deck slide 17 style). render(state) -> RGB image of size (w, h)."""
    def __init__(self, w, h, cx, cy, R, labels=True, numbers=True, body=True, bar_len=2.5, title=None, bold=1.0, S=3):
        """bold scales the strokes, the contact dot and the arrow (the hover inset is shown at 0.375x on the page)."""
        self.w, self.h, self.S, self.R, self.bold = w, h, S, R, bold
        W, H, X, Y, r = w * S, h * S, cx * S, cy * S, R * S
        self.X, self.Y, self.r = X, Y, r
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx - X, yy - Y
        phi = np.degrees(np.arctan2(dx, -dy)) % 360
        zone = 1 + ((phi + 45) % 360 // 90).astype(int)
        proj = np.select([zone == 1, zone == 2, zone == 3], [-dy, dx, dy], -dx)
        B = 1.75 * r
        inside = (np.abs(dx) <= B) & (np.abs(dy) <= B) & (np.hypot(dx, dy) > r)
        g = np.clip(1 - (proj - 0.92 * r) / (B - 0.92 * r), 0, 1)
        bar = (dx >= -bar_len * r) & (dx <= 0) & (np.abs(dy) <= 0.31 * r)
        body_m = (dx >= -(bar_len + 0.45) * r) & (dx < -bar_len * r) & (np.abs(dy) <= 1.45 * r)
        body_m &= body
        base = np.full((H, W, 3), 255.0, np.float32)
        self.vivid = {}
        for z in (1, 2, 3, 4):
            m = (inside & (zone == z) & ~bar & ~body_m) * g
            base += m[..., None] * (np.array(PALE[z], np.float32) - 255.0)
            al = np.clip(m * 1.15, 0, 1)
            ov = np.zeros((H, W, 4), np.uint8)
            ov[..., :3] = VIVID[z]
            ov[..., 3] = (al * 255).astype(np.uint8)
            self.vivid[z] = ov
        self.base = base.astype(np.uint8)
        top = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        g2 = ImageDraw.Draw(top)
        g2.ellipse((X - r, Y - r, X + r, Y + r), fill=(242, 242, 242, 255), outline=(128, 128, 128, 255), width=max(1, int(0.1 * bold * r)))
        for a in (0, 90, 180, 270):
            ux, uy = unit(a)
            g2.line((X + ux * 1.03 * r, Y + uy * 1.03 * r, X + ux * 1.95 * r, Y + uy * 1.95 * r), fill=(0, 0, 0, 255), width=max(1, int(0.055 * bold * r)))
        if body:
            g2.rectangle((X - (bar_len + 0.45) * r, Y - 1.45 * r, X - bar_len * r, Y + 1.45 * r), fill=(222, 222, 222, 255))
        g2.rectangle((X - bar_len * r, Y - 0.31 * r, X, Y + 0.31 * r), fill=(172, 172, 172, 255))
        if labels:
            fd = fnt(True, int(0.36 * r))
            for a, txt in ((0, '0°'), (90, '90°'), (180, '180°'), (270, '270°')):
                ux, uy = unit(a)
                g2.text((X + ux * 2.2 * r, Y + uy * 2.2 * r), txt, font=fd, fill=(0, 0, 0, 255), anchor='mm')
        if numbers:
            fz = fnt(True, int(0.42 * r))
            for z, (px, py) in {1: (0, -1.95), 2: (1.95, 0), 3: (0, 1.95), 4: (-1.55, 0)}.items():
                g2.text((X + px * r, Y + py * r), str(z), font=fz, fill=(0, 0, 0, 255), anchor='mm')
        if title:
            g2.text((4 * S, 2 * S), title, font=fnt(True, 15 * S), fill=(0, 0, 0, 255), anchor='la')
        self.top = top

    def render(self, st):
        X, Y, r, bold = self.X, self.Y, self.r, self.bold
        im = Image.fromarray(self.base).convert('RGBA')
        if st['zone'] is not None and st['alpha'] > 0:
            ov = self.vivid[st['zone']].copy()
            ov[..., 3] = (ov[..., 3] * st['alpha']).astype(np.uint8)
            im.alpha_composite(Image.fromarray(ov))
        im.alpha_composite(self.top)
        dyn = Image.new('RGBA', im.size, (0, 0, 0, 0))
        g = ImageDraw.Draw(dyn)
        if st['react'] is not None and st['react_alpha'] > 0:
            zx, zy = unit(45 + 90 * (st['react_zone'] - 1))
            ux, uy = -zx, -zy                                   # away from the pressed zone
            px, py = -uy, ux
            a = int(255 * st['react_alpha'])
            s0, s1, tip, hw, sw = -0.5 * r, 0.25 * r, 0.82 * r, 0.34 * bold * r, 0.12 * bold * r
            pts = [(X + ux * s0 + px * sw, Y + uy * s0 + py * sw), (X + ux * s1 + px * sw, Y + uy * s1 + py * sw),
                   (X + ux * s1 + px * hw, Y + uy * s1 + py * hw), (X + ux * tip, Y + uy * tip),
                   (X + ux * s1 - px * hw, Y + uy * s1 - py * hw), (X + ux * s1 - px * sw, Y + uy * s1 - py * sw),
                   (X + ux * s0 - px * sw, Y + uy * s0 - py * sw)]
            g.polygon(pts, fill=INK + (a,))
        if st['angle'] is not None and st['alpha'] > 0:
            ux, uy = unit(st['angle'])
            x, y = X + ux * r, Y + uy * r
            a = int(255 * st['alpha'])
            rd, ro = 0.17 * bold * r, 0.05 * bold * r
            if st['pulse'] is not None:
                f = st['pulse'] / 0.7
                rr = rd + (0.5 * f) * r
                g.ellipse((x - rr, y - rr, x + rr, y + rr), outline=RED + (int(220 * (1 - f) * st['alpha']),), width=max(1, int(0.07 * bold * r)))
            g.ellipse((x - rd - ro, y - rd - ro, x + rd + ro, y + rd + ro), fill=(255, 255, 255, a))
            g.ellipse((x - rd, y - rd, x + rd, y + rd), fill=RED + (a,))
        im.alpha_composite(dyn)
        return im.convert('RGB').resize((self.w, self.h), Image.LANCZOS)


class AnglePlot:
    """Measured shoulder angles over a log window, revealed up to the current time, with touch marks in zone colours."""
    def __init__(self, run, t0, t1, w, h, S=2):
        self.run, self.t0, self.t1, self.w, self.h, self.S = run, t0, t1, w, h, S
        W, H = w * S, h * S
        fl, fs = fnt(False, 13 * S), fnt(False, 14 * S)
        self.L, self.Rt, self.T, self.B = 46 * S, W - 8 * S, 42 * S, H - 40 * S
        self.ylo, self.yhi = -40, 40
        base = Image.new('RGB', (W, H), 'white')
        g = ImageDraw.Draw(base)
        L, Rt, T, B = self.L, self.Rt, self.T, self.B
        for v in range(self.ylo, self.yhi + 1, 20):
            y = self.ty(v)
            g.line((L, y, Rt, y), fill=(232, 232, 232) if v else (190, 190, 190), width=S)
            g.text((L - 6 * S, y), f'{v}', font=fl, fill=GREY, anchor='rm')
        dur = t1 - t0
        for s in range(0, int(dur) + 1, 2):
            x = self.tx(t0 + s)
            g.line((x, B, x, B + 4 * S), fill=GREY, width=S)
            g.text((x, B + 6 * S), str(s), font=fl, fill=GREY, anchor='mt')
        g.rectangle((L, T, Rt, B), outline=(150, 150, 150), width=S)
        g.text(((L + Rt) / 2, H - 2 * S), 'Time (s)', font=fl, fill=GREY, anchor='md')
        ylab = Image.new('RGBA', (int(g.textlength('Shoulder angle (°)', font=fl)) + 4, 18 * S), (0, 0, 0, 0))
        ImageDraw.Draw(ylab).text((2, 0), 'Shoulder angle (°)', font=fl, fill=GREY)
        ylab = ylab.rotate(90, expand=True)
        base.paste(ylab, (0, int((T + B) / 2 - ylab.height / 2)), ylab)
        for k, (col, txt) in enumerate(((Q1_COL, 'Ab/adduction (q1)'), (Q3_COL, 'Horizontal ab/adduction (q3)'))):
            y = (8 + 18 * k) * S
            g.line((L, y, L + 22 * S, y), fill=col, width=3 * S)
            g.text((L + 28 * S, y), txt, font=fs, fill=INK, anchor='lm')
        self.base = base
        cur = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(cur)
        m = (run.t >= t0) & (run.t <= t1)
        for arr, col in ((run.q1, Q1_COL), (run.q3, Q3_COL)):
            pts = [(self.tx(tt), self.ty(v)) for tt, v in zip(run.t[m], arr[m])]
            g.line(pts, fill=col + (255,), width=int(2.2 * S), joint='curve')
        for a, b, ang in run.touches:
            if b < t0 or a > t1:
                continue
            x0, x1 = self.tx(max(a, t0)), self.tx(min(b, t1))
            g.rectangle((x0, T + 3 * S, max(x1, x0 + 2 * S), T + 11 * S), fill=VIVID[zone_of(ang)] + (255,))
        ImageDraw.Draw(base).text((L + 4 * S, T + 7 * S), 'touch', font=fnt(False, 11 * S), fill=GREY, anchor='lm')
        self.cur = cur

    def tx(self, t):
        return self.L + (t - self.t0) / (self.t1 - self.t0) * (self.Rt - self.L)

    def ty(self, v):
        return self.B - (v - self.ylo) / (self.yhi - self.ylo) * (self.B - self.T)

    def render(self, t):
        S = self.S
        im = self.base.copy()
        x = int(round(self.tx(min(max(t, self.t0), self.t1))))
        if x > self.L:
            im.paste(self.cur.crop((0, 0, x, im.height)), (0, 0), self.cur.crop((0, 0, x, im.height)))
        g = ImageDraw.Draw(im)
        g.line((x, self.T, x, self.B), fill=(120, 120, 120), width=S)
        return im.resize((self.w, self.h), Image.LANCZOS)


def fade(col, k):
    """Colour col drawn at opacity k on white."""
    return tuple(int(255 - (255 - c) * k) for c in col)


def chip(g, x, y, z, f, k=1.0):
    """Zone number in a rounded square of the zone colour (opacity k on white); returns the right edge."""
    s = 24
    g.rounded_rectangle((x, y - s // 2, x + s, y + s // 2), radius=5, fill=fade(VIVID[z], k))
    g.text((x + s / 2, y), str(z), font=f, fill=fade((255, 255, 255) if z != 2 else INK, k), anchor='mm')
    return x + s


class AvoidPanel:
    """Right-hand panel of the highlight-reel avoidance scene (pw x ph): heading, live ring, status, angle plot."""
    def __init__(self, run, heading_panel, y0, t0, t1, pw=420):
        self.run, self.pw = run, pw
        self.base = heading_panel
        tw = pw - 48
        R = 50
        self.ring = Ring(tw, 236, (tw - 5.1 * R) / 2 + 2.95 * R, 124, R, title='Top view')
        self.y_ring = y0 - 6
        self.y_leg = self.y_ring + 236 + 12
        self.y_stat = self.y_leg + 34
        self.plot = AnglePlot(run, t0, t1, tw, 210)
        self.y_plot = self.y_stat + 58
        self.f_leg, self.f_b, self.f_r, self.f_chip = fnt(False, 15), fnt(True, 18), fnt(False, 17), fnt(True, 16)
        g = ImageDraw.Draw(self.base)
        x, y = 24, self.y_leg
        g.ellipse((x + 2, y - 7, x + 16, y + 7), fill=RED, outline='white')
        x += 22
        g.text((x, y), 'touch (logged angle)', font=self.f_leg, fill=GREY, anchor='lm')
        x += g.textlength('touch (logged angle)', font=self.f_leg) + 22
        g.polygon([(x, y - 3), (x + 12, y - 3), (x + 12, y - 8), (x + 22, y), (x + 12, y + 8), (x + 12, y + 3), (x, y + 3)], fill=INK)
        g.text((x + 28, y), 'arm moves', font=self.f_leg, fill=GREY, anchor='lm')

    def render(self, t):
        st = self.run.state(t)
        im = self.base.copy()
        im.paste(self.ring.render(st), (24, self.y_ring))
        g = ImageDraw.Draw(im)
        y = self.y_stat
        react_now = st['react'] is not None and st['react_alpha'] > 0 and (
            st['zone'] is None or st['react_zone'] == st['zone'] or st['alpha'] == 0)
        z, k = None, 0.0
        if st['zone'] is not None and st['alpha'] > 0:
            z, k = st['zone'], st['alpha']
        if react_now and st['react_alpha'] > k:
            z, k = st['react_zone'], st['react_alpha']
        if z is not None:
            x = chip(g, 24, y, z, self.f_chip, k)
            g.text((x + 10, y), f'Zone {z} pressed', font=self.f_b, fill=fade(INK, k), anchor='lm')
        if react_now:
            g.text((24, y + 30), '→ ' + REACTION[st['react']].lower(), font=self.f_r, fill=fade(INK, st['react_alpha']), anchor='lm')
        elif st['zone'] is not None and st['alpha'] > 0:
            g.text((24, y + 30), 'Already moved away from this side', font=self.f_r, fill=fade(GREY, st['alpha']), anchor='lm')
        im.paste(self.plot.render(t), (24, self.y_plot))
        return im


class Inset:
    """Ring for the hover loop (no text: the page shows the hover at 240 px wide): white card, live dot, lit zone, arrow."""
    def __init__(self, run, w=232, h=208):
        self.run, self.w, self.h = run, w, h
        R = 52
        self.ring = Ring(w - 8, h - 8, (w - 8) / 2 + 0.15 * R, (h - 8) / 2, R, labels=False, numbers=False, body=False,
                         bar_len=2.05, bold=1.6)
        self.card = Image.new('RGB', (w, h), 'white')

    def paste(self, im, t, xy):
        c = self.card.copy()
        c.paste(self.ring.render(self.run.state(t)), (4, 4))
        mask = Image.new('L', (self.w, self.h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, self.w - 1, self.h - 1), radius=10, fill=255)
        im.paste(c, xy, mask)
        ImageDraw.Draw(im).rounded_rectangle((xy[0], xy[1], xy[0] + self.w - 1, xy[1] + self.h - 1), radius=10, outline=(200, 200, 200), width=1)
        return im
