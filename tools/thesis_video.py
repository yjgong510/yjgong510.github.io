"""Ph.D. dissertation explainer (960x720): arm-level torque realization on the 4-DOF soft pneumatic arm.

Facts come from the final dissertation (ThesisMain_260624_final.pdf): Fig. 4.2, Sec. 5.7, Table 7.1.
The CTC-SMC footage (260518_CTC_4DOF/CTC-SMC-noload-4x.mp4) is trial 1 of the logged CTC-SMC runs
(00.260514_CTC_experiment/data/CTC_SMC_trial_01.xlsx): the waypoint intervals match (22.1/28.4/22.1 s vs
22.6/28.7/22.2 s) and a linear joint-angle model of the tracked end-effector ball gives R^2 = 0.995 at
    t_data = 1.0075 * (4 * t_video) + 6.90 .
The CTC-C-EC footage is shown as the same waypoint task; its valve raster is logged C-EC trial 3 data,
not time-synchronized with that clip.
Usage: python3 thesis_video.py OUT.mp4
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import *

OUT = sys.argv[1]
MOV = PHD + '/05.연구/00.Multi DoF joint/01.Movie/260518_CTC_4DOF/'
FIG42 = WORK + '/th/f42-000.png'
D = WORK + '/ctc/'
RED, BLU, ORG = (220, 38, 38), (37, 99, 235), (234, 88, 12)
F_S = fnt('Regular', 15)
F_SUB = fnt('Regular', 12)
F_SUBB = fnt('Bold', 12)
F_M = fnt('Regular', 17)
F_MB = fnt('Bold', 17)
F_H = fnt('Bold', 22)
F_BIG = fnt('Bold', 26)
PW = 450                                   # video panel width; right panel starts here
CROP = (930, 1488, 150, 210)               # w, h, x, y in the 1080x1920 footage (0.625 = 450/720)
KS = PW / CROP[0]


def rich(g, xy, parts, font, sub, fill):
    x, y = xy
    for txt, is_sub in parts:
        f = sub if is_sub else font
        g.text((x, y + (font.size * 0.42 if is_sub else 0)), txt, font=f, fill=fill)
        x += g.textlength(txt, font=f)
    return x


def polyline(g, pts, col, w, dash=False):
    pts = [(a, b) for a, b in pts if np.isfinite(a) and np.isfinite(b)]
    if len(pts) < 2:
        return
    if not dash:
        g.line(pts, fill=col, width=w, joint='curve'); return
    for k in range(0, len(pts) - 1, 6):
        g.line(pts[k:k + 4], fill=col, width=w)


def load(name):
    z = np.load(D + f'd/{name}.npz'); a = z['data']; c = [str(s) for s in z['cols']]
    col = lambda k: a[:, c.index(k)]
    V = np.stack([col(f'v{j}_{k} (ms)') for j in range(1, 5) for k in range(1, 5)], 1)
    return dict(t=col('Time'), q=np.stack([col(f'q{j}') for j in range(1, 5)], 1),
                qd=np.stack([col(f'qd{j}') for j in range(1, 5)], 1), V=V)


def track(name, sp):
    a = np.load(D + name + '.npy')
    ok = ~np.isnan(a[:, 1])
    x = np.interp(np.arange(len(a)), np.nonzero(ok)[0], a[ok, 1]) * 4
    y = np.interp(np.arange(len(a)), np.nonzero(ok)[0], a[ok, 2]) * 4
    return (x - CROP[2]) * KS, (y - CROP[3]) * KS


def raster(V, t, t0, t1, w, h, col=(30, 64, 175)):
    """Valve high-time per 10 ms loop (rows = 16 valves, 4 per joint) as an image."""
    m = (t >= t0) & (t < t1)
    A = np.clip(V[m] / 10.0, 0, 1).T                       # 16 x N
    n = A.shape[1]
    gap = 4
    rh = (h - 3 * gap) / 16
    img = Image.new('RGB', (w, h), 'white')
    arr = np.asarray(img).copy()
    for r in range(16):
        y0 = int(round(r * rh + (r // 4) * gap)); y1 = int(round((r + 1) * rh + (r // 4) * gap)) - 1
        xs = (np.arange(w) * n / w).astype(int)
        v = A[r, xs][None, :, None]
        arr[y0:y1, :, :] = (255 - v * (255 - np.array(col))).astype(np.uint8)
    return Image.fromarray(arr)


def raster_pwm(V, t, t0, t1, w, h, col):
    """PWM view: every 10 ms loop is a cell, the dark bar is the valve's high time inside that loop."""
    m = (t >= t0) & (t < t1)
    A = np.clip(V[m] / 10.0, 0, 1).T
    n = A.shape[1]
    gap = 4
    rh = (h - 3 * gap) / 16
    img = Image.new('RGB', (w, h), 'white')
    g = ImageDraw.Draw(img)
    cw = w / n
    for r in range(16):
        y0 = r * rh + (r // 4) * gap; y1 = y0 + rh - 1.5
        g.rectangle((0, y0, w, y1), fill=(244, 244, 244))
        for k in range(n):
            if A[r, k] > 0.005:
                g.rectangle((k * cw, y0, k * cw + max(1.0, A[r, k] * cw) - 0.6, y1), fill=col)
    return img


WP = {0: (0, 0, 0, 0), 1: (20, -10, 10, 30), 2: (45, 10, -10, 60), 3: (0, 30, 30, 45)}


def waypoint_of(qd):
    for k, v in WP.items():
        if np.max(np.abs(np.array(v) - qd)) < 0.3:
            return k
    return None


# ================= S1: the platform and the torque-realization chain (Fig. 4.2) =================
def scene_platform(dur=6.5):
    fig = Image.open(FIG42).convert('RGB')                  # 1092 x 824
    f = fit(fig, W - 60, H - 150)
    s = f.width / fig.width
    ox, oy = (W - f.width) // 2, 66
    boxes = [(594, 12, 1088, 134), (594, 196, 1088, 320), (594, 380, 1088, 503), (594, 564, 1088, 688)]
    n = int(dur * FPS)
    for i in range(n):
        t = i / FPS
        im = Image.new('RGB', (W, H), 'white'); im.paste(f, (ox, oy))
        g = ImageDraw.Draw(im)
        k = int((t - 1.2) / 1.1)
        if 0 <= k < 4:
            x0, y0, x1, y1 = boxes[k]
            g.rounded_rectangle((ox + x0 * s - 5, oy + y0 * s - 5, ox + x1 * s + 5, oy + y1 * s + 5), radius=10, outline=ORG, width=5)
        pill(im, 'Ph.D. dissertation: 4-DOF soft pneumatic arm')
        im = caption_band(im, 'Each joint torque is realized through paired chamber pressures')
        yield im


# ================= S2: CTC-SMC run with logged joint angles and valve commands =================
def scene_smc():
    d = load('CTC_SMC_trial_01')
    t, q, qd, V = d['t'], d['q'], d['qd'], d['V']
    bx, by = track('smc4x', 4)
    T0, T1 = 6.90, 6.90 + 1.0075 * 4 * 21.27
    # thesis edge count: two edges for every loop in which a valve is partly open (266,890 for this trial)
    EDGES = 2 * np.cumsum(((V > 0.05) & (V < 9.95)).sum(axis=1))
    ranges = [(-5, 50, (0, 45)), (-15, 35, (-10, 30)), (-15, 35, (-10, 30)), (-5, 65, (0, 60))]
    X0, X1 = PW + 64, W - 22
    tops = [128, 208, 288, 368]
    PH = 58
    step = 4
    frames_ = frames(MOV + 'CTC-SMC-noload-4x.mp4', 0, 21.27, 'crop={}:{}:{}:{}'.format(*CROP), (PW, H))
    for i, fr in enumerate(frames_):
        td = 1.0075 * 4 * (i / FPS) + 6.90
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0))
        g = ImageDraw.Draw(im)
        # end-effector trail (tracked ball), last 10 s of the run
        j0 = max(0, i - 75)
        pts = list(zip(bx[j0:i + 1], by[j0:i + 1]))
        for k in range(1, len(pts)):
            a = k / len(pts)
            g.line((pts[k - 1], pts[k]), fill=(int(255 - a * (255 - 234)), int(255 - a * (255 - 88)), int(255 - a * (255 - 12))), width=4)
        # right panel
        g.text((PW + 22, 22), 'CTC-SMC on the 4-DOF arm', font=F_H, fill=INK)
        k = np.searchsorted(t, td)
        k = min(k, len(t) - 1)
        wp = waypoint_of(qd[k])
        if wp == 0:
            msg = 'Holding the home pose: 0, 0, 0, 0\u00b0'
        elif wp is not None:
            msg = f'Holding waypoint {wp}: ' + ', '.join(f'{v:g}'.replace('-', '\u2212') for v in WP[wp]) + '°'
        else:
            msg = 'Moving to the next waypoint (3 s)'
        g.text((PW + 22, 56), msg, font=F_M, fill=GREY)
        g.text((PW + 22, 84), 'joint angle: measured', font=F_S, fill=BLU)
        g.text((PW + 22 + g.textlength('joint angle: measured', font=F_S) + 14, 84), '- - reference', font=F_S, fill=(60, 60, 60))
        m = (t >= T0) & (t <= td)
        mr = (t >= T0) & (t <= T1)
        xs = lambda tt: X0 + (X1 - X0) * (tt - T0) / (T1 - T0)
        for j in range(4):
            lo, hi, ticks = ranges[j]
            Y0, Y1 = tops[j], tops[j] + PH
            ys = lambda v: Y1 - (Y1 - Y0) * (v - lo) / (hi - lo)
            g.line((X0, Y1, X1, Y1), fill=(200, 200, 200)); g.line((X0, Y0, X0, Y1), fill=(200, 200, 200))
            for v in ticks:
                g.text((X0 - 6, ys(v)), f'{v:g}°'.replace('-', '\u2212'), font=F_SUB, fill=(120, 120, 120), anchor='rm')
            rich(g, (PW + 14, Y0 + PH / 2 - 10), [('q', False), (str(j + 1), True)], F_MB, F_SUBB, INK)
            polyline(g, list(zip(xs(t[mr][::step]), ys(qd[mr, j][::step]))), (60, 60, 60), 1, dash=True)
            polyline(g, list(zip(xs(t[m][::step]), ys(q[m, j][::step]))), BLU, 3)
        g.line((xs(td), tops[0] - 4, xs(td), tops[3] + PH + 4), fill=(210, 210, 210))
        # valve raster: last 2 s
        RY = 470
        g.text((PW + 22, RY - 27), '16 on/off valves, last 2 s', font=F_S, fill=GREY)
        g.text((X1, RY - 28), f'switching edges so far {int(EDGES[k]):,}', font=F_MB, fill=BLU, anchor='ra')
        g.text((X0, RY + 114), 'shade = valve on-time in each 10 ms control loop', font=F_SUB, fill=GREY)
        r = raster(V, t, td - 2.0, td, X1 - X0, 108)
        im.paste(r, (X0, RY))
        for jj in range(4):
            g.text((X0 - 6, RY + 13 + jj * 28), f'J{jj + 1}', font=F_SUB, fill=(120, 120, 120), anchor='rm')
        g.text((W - 12, H - 70), 'Angles and valve commands logged in this run', font=F_SUB, fill=(150, 150, 150), anchor='rb')
        pill(im, 'CTC-SMC · 4×')
        sec = i / FPS
        cap = ('Computed torque → paired pressures → sliding-mode valve control' if sec < 15.5
               else 'Mean RMSE 2.64 ± 0.21°, hold band 0.38° (three trials)')
        yield caption_band(im, cap)


# ================= S3: CTC-C-EC, valve effort vs tracking trade-off =================
def scene_cec():
    smc = load('CTC_SMC_trial_01'); cec = load('CTC_CEC_trial_03')
    rs = raster_pwm(smc['V'], smc['t'], 60.9, 61.5, 420, 84, BLU)
    rc = raster_pwm(cec['V'], cec['t'], 48.4, 49.0, 420, 84, RED)
    bx, by = track('cec4x', 4)
    rows = [('Valve switching edges', 232770, 61732, '{:,.0f}', True),
            ('Total valve on-time (s)', 661.3, 197.6, '{:.0f}', True),
            ('Mean joint RMSE (°)', 2.64, 2.74, '{:.2f}', False),
            ('Hold-window band (°)', 0.38, 0.55, '{:.2f}', False),
            ('Pressure ripple (kPa)', 1.32, 2.31, '{:.2f}', False)]
    X0 = PW + 22
    frames_ = frames(MOV + 'CTC-C-Ec-noload-4x.mp4', 0, 14.2, 'crop={}:{}:{}:{}'.format(*CROP), (PW, H))
    for i, fr in enumerate(frames_):
        sec = i / FPS
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0))
        g = ImageDraw.Draw(im)
        j0 = max(0, i - 75)
        pts = list(zip(bx[j0:i + 1], by[j0:i + 1]))
        for k in range(1, len(pts)):
            a = k / len(pts)
            g.line((pts[k - 1], pts[k]), fill=(int(255 - a * (255 - 234)), int(255 - a * (255 - 88)), int(255 - a * (255 - 12))), width=4)
        g.text((X0, 22), 'Hybrid C-EC: fewer valve actions', font=F_H, fill=INK)
        g.text((X0, 54), 'Same waypoint task; active/hold valve modes, 2 ms minimum pulse', font=F_S, fill=GREY)
        # rasters (2 s of a waypoint-2 hold, logged)
        y = 92
        for lab, img, c in (('CTC-SMC', rs, BLU), ('CTC-C-EC', rc, RED)):
            g.text((X0, y), lab, font=F_MB, fill=c)
            g.text((X0 + 420, y + 2), '0.6 s of a hold \u00b7 16 valves \u00b7 bar = on-time per 10 ms', font=F_SUB, fill=(140, 140, 140), anchor='ra')
            im.paste(img, (X0, y + 24))
            y += 24 + 84 + 16
        # metric bars
        grow = min(1.0, max(0.0, (sec - 0.8) / 1.4))
        y += 6
        g.rectangle((X0 + 200, y - 6, X0 + 212, y + 4), fill=BLU); g.text((X0 + 218, y - 1), 'CTC-SMC', font=F_SUB, fill=BLU, anchor='lm')
        g.rectangle((X0 + 300, y - 6, X0 + 312, y + 4), fill=RED); g.text((X0 + 318, y - 1), 'CTC-C-EC', font=F_SUB, fill=RED, anchor='lm')
        y += 14
        BX0, BX1 = X0 + 200, X0 + 420
        for name, a_, b_, fmt, good_low in rows:
            g.text((X0, y + 10), name, font=F_S, fill=INK, anchor='lm')
            mx = max(a_, b_)
            for kk, (v, c) in enumerate(((a_, BLU), (b_, RED))):
                yy = y + kk * 15
                L = (BX1 - BX0 - 70) * v / mx * grow
                g.rectangle((BX0, yy + 2, BX0 + L, yy + 12), fill=c)
                g.text((BX0 + L + 6, yy + 7), fmt.format(v), font=F_SUB, fill=c, anchor='lm')
            y += 40
        g.text((W - 12, H - 70), 'Numbers: mean of three trials (Table 7.1)', font=F_SUB, fill=(150, 150, 150), anchor='rb')
        pill(im, 'CTC-C-EC · 4×')
        cap = ('C-EC cuts valve edges to 26.5% and on-time to 29.9% of CTC-SMC' if sec < 8.0
               else 'Trade-off: SMC holds steadier, C-EC spends far less valve effort')
        yield caption_band(im, cap)


if __name__ == '__main__':
    w = Writer(OUT, xf=0.4, crf=22)
    w.scene(scene_platform())
    w.scene(scene_smc())
    w.scene(scene_cec())
    print('seconds', w.close())
