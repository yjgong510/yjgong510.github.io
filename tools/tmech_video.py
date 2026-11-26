"""T-MECH 2026 explainer (960x720): 2-DOF differential joint driven by two dual-chamber pneumatic actuators.

Facts come from the final T-MECH manuscript (Final_Gong_submission.tex / TMECH_2026_3727054 proof).
Every trace is logged data from the same run as the footage, time-aligned by matching motion
onsets (step tests) or the tracked end-effector ball (square trajectory):
  pitch steps   t_raw = t_data + 16.79  (04.qp_2_0_.MOV, 1x  <-> 04.qp_2_processed_o.xlsx)
  roll steps    t_raw = t_data - 6.37   (08.qr_o.MOV, 1x      <-> 08.qr_processed_o.xlsx)
  1 kg + g-comp t_data = 3.9951 t_video + 19.390  (00._x4_edited.mp4        <-> 00_processed.xlsx)
  square        t_data = 7.9970 t_clip + 9.130    (사각 궤적 작은거_8배, 10.16 cm square <-> 78.240813_사각실험/05.사각_6_텐던 조정.xlsx;
                tracked ball x, y regressed on the logged angles: R^2 0.9985, residual 2.9 / 1.3 px)
  coupled hold  t_raw = t_data + 5.77   (Movie/raw/04.IMG_3143.MOV, 1x <-> 79.240813_각각제어 영상 촬영/05.두번씩 통합.xlsx,
                motion energy vs logged joint speed, checked frame by frame on the pitch extrema up to 0.5 Hz)
The square scene also draws the ball's tracked centre on the footage as fading dots (work/tm2/d/sq_small_ball.npy,
made by work/analysis/tm2_track_ball.py with crop=800:930:0:150: orange-pixel centroid in each frame of the 8x clip).
Final-version demo (Fig. 12, supplementary video 2): the qualitative external-disturbance trials of the
pick-and-place cycle (260503_cycle/disturbance_X4.mp4).
Usage: python3 tmech_video.py OUT.mp4
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import *

OUT = sys.argv[1]
MOV = PHD + '/05.연구/00.Multi DoF joint/01.Movie/'
STEP = MOV + '260209_T-mech_3rd_step_noload_15s_vod_o_better/'
GRAV = MOV + '260203_T-mech_3rd_gravity_o/00._x4_edited.mp4'
CYCLE = MOV + '260503_cycle/cycle_X4.mp4'
DIST = MOV + '260503_cycle/disturbance_X4.mp4'
SQUARE = PHD + '/00.Paperwork/02.T-mech_MPC/Movie/사각 궤적 작은거_8배 - Clipchamp로 제작.mp4'
D = WORK + '/tm2/d/'
RED, BLU, GRN, ORG = (220, 38, 38), (37, 99, 235), (22, 163, 74), (234, 88, 12)
F_S = fnt('Regular', 15)
F_SUB = fnt('Regular', 12)
F_SUBB = fnt('Bold', 12)
F_M = fnt('Regular', 17)
F_MB = fnt('Bold', 17)
F_H = fnt('Bold', 22)
F_BIG = fnt('Bold', 26)
PW = 540
x0 = PW


def smooth_at(t, col, td, half=0.06):
    k0, k1 = np.searchsorted(t, td - half), np.searchsorted(t, td + half)
    return float(np.nanmean(col[k0:max(k1, k0 + 1)]))


def rich(g, xy, parts, font, sub, fill):
    """Draw text with simple subscripts: parts = [(text, is_sub), ...]."""
    x, y = xy
    for txt, is_sub in parts:
        f = sub if is_sub else font
        g.text((x, y + (font.size * 0.42 if is_sub else 0)), txt, font=f, fill=fill)
        x += g.textlength(txt, font=f)
    return x


def text_c(g, xy, s, font, fill, stroke=0):
    g.text(xy, s, font=font, fill=fill, anchor='mm', stroke_width=stroke, stroke_fill='white' if stroke else None)


def plot_axes(g, X0, X1, Y0, Y1, ylo, yhi, yticks, unit='°'):
    g.line((X0, Y1, X1, Y1), fill=(170, 170, 170), width=1)
    g.line((X0, Y0, X0, Y1), fill=(170, 170, 170), width=1)
    ys = lambda v: Y1 - (Y1 - Y0) * (v - ylo) / (yhi - ylo)
    for v in yticks:
        g.line((X0 - 4, ys(v), X0, ys(v)), fill=(170, 170, 170))
        g.text((X0 - 7, ys(v)), f'{v:g}{unit}', font=F_S, fill=(120, 120, 120), anchor='rm')
    return ys


def polyline(g, xs, ys, col, w, dash=False):
    pts = [(a, b) for a, b in zip(xs, ys) if np.isfinite(a) and np.isfinite(b)]
    if len(pts) < 2:
        return
    if not dash:
        g.line(pts, fill=col, width=w); return
    for k in range(0, len(pts) - 1, 6):
        g.line(pts[k:k + 4], fill=col, width=w)


# ============ S1: pitch and roll steps with logged chamber pressures ============
def dcpa_panel(g, P, u1, u2, axis):
    """Two DCPAs, each with an upper and lower chamber tinted by logged pressure (kPa)."""
    cols = [(x0 + 95, P[0], P[1], u1, 'DCPA 1'), (x0 + 255, P[2], P[3], u2, 'DCPA 2')]
    top, mid, bot, wd = 150, 255, 360, 88
    for k, (cx, pt, pb, u, lab) in enumerate(cols):
        for (y_a, y_b, p, name) in ((top, mid - 3, pt, f'P{2 * k + 1}'), (mid + 3, bot, pb, f'P{2 * k + 2}')):
            a = min(1.0, abs(p) / 8.0)
            base = RED if p > 0 else BLU
            fill = tuple(int(255 - (255 - c) * (0.12 + 0.88 * a)) for c in base)
            g.rounded_rectangle((cx - wd // 2, y_a, cx + wd // 2, y_b), radius=8, fill=fill, outline=(90, 90, 90), width=2)
            text_c(g, (cx, (y_a + y_b) // 2 - 11), name, F_MB, INK, stroke=2)
            text_c(g, (cx, (y_a + y_b) // 2 + 11), f'{p:+.1f} kPa', F_S, INK, stroke=2)
        # net actuator force: lower chamber pressurised -> mid plate pushed up
        if abs(u) > 0.6:
            d = -1 if u > 0 else 1
            ya, yb = (top - 12, top - 44) if d < 0 else (top - 44, top - 12)
            g.line((cx, ya, cx, yb), fill=INK, width=5)
            g.polygon([(cx, yb + d * 2), (cx - 9, yb - d * 12), (cx + 9, yb - d * 12)], fill=INK)
        else:
            text_c(g, (cx, top - 28), 'hold', F_S, (120, 120, 120))
        text_c(g, (cx, bot + 18), lab, F_M, (90, 90, 90))
    yq = bot + 50
    for j, (lab, sub, op, on) in enumerate((('pitch', 'p', '+', axis == 'p'), ('roll', 'r', '\u2212', axis == 'r'))):
        f, fs, col = (F_MB, F_SUBB, BLU) if on else (F_M, F_SUB, (120, 120, 120))
        g.text((x0 + 30, yq + 26 * j), lab, font=f, fill=col)
        rich(g, (x0 + 92, yq + 26 * j), [('q', False), (sub, True), (' = (\u03b8', False), ('1', True), (f' {op} \u03b8', False), ('2', True), (') / 2', False)], f, fs, col)


def remap_frames(vid, crop, size, raw_times):
    """Stream a 1x video once and return the frame nearest to each requested time (monotonic)."""
    t0, t1 = raw_times[0], raw_times[-1] + 0.1
    gen = frames(vid, t0, t1 - t0, crop, size)
    cur, idx = None, -1
    for tr in raw_times:
        want = int(round((tr - t0) * FPS))
        while idx < want:
            try:
                cur = next(gen); idx += 1
            except StopIteration:
                break
        yield cur


def schedule(segs):
    """segs: (data_t0, data_t1, speed). Returns data time and speed of each output frame."""
    out = []
    for d0, d1, sp in segs:
        n = int(round((d1 - d0) / sp * FPS))
        out += [(d0 + k * sp / FPS, sp) for k in range(n)]
    return out


def step_scene(vid, raw_off, segs, arr, axis, heading, what):
    t = arr[:, 0]
    P = [arr[:, c] for c in (4, 5, 6, 8)]
    u1, u2 = arr[:, 11], arr[:, 13]
    q, sp = (arr[:, 14], arr[:, 16]) if axis == 'p' else (arr[:, 15], arr[:, 17])
    ylo, yhi, ticks = (-10, 170, (0, 40, 80, 120, 160)) if axis == 'p' else (-100, 100, (-90, -30, 30, 90))
    sched = schedule(segs)
    vids = remap_frames(vid, 'crop=650:867:250:250', (PW, H), [d + raw_off for d, _ in sched])
    for (td, spd), fr in zip(sched, vids):
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0)); g = ImageDraw.Draw(im)
        for ln_i, ln in enumerate(wrap(g, heading, F_H, W - PW - 40)):
            g.text((x0 + 20, 26 + 28 * ln_i), ln, font=F_H, fill=INK)
        dcpa_panel(g, [smooth_at(t, p, td) for p in P], smooth_at(t, u1, td), smooth_at(t, u2, td), axis)
        X0, X1, Y0, Y1 = x0 + 62, W - 18, 500, 650
        ys = plot_axes(g, X0, X1, Y0, Y1, ylo, yhi, ticks)
        win = 24.0; m = (t >= td - win) & (t <= td)
        xs = lambda tt: X1 - (X1 - X0) * (td - tt) / win
        polyline(g, xs(t[m][::5]), ys(sp[m][::5]), (130, 130, 130), 2, dash=True)
        polyline(g, xs(t[m][::5]), ys(q[m][::5]), BLU, 3)
        rich(g, (X0 - 40, Y0 - 26), [('Pitch angle ' if axis == 'p' else 'Roll angle ', False), ('q', False), ('p' if axis == 'p' else 'r', True), (f'  {smooth_at(t, q, td, 0.02):.1f}\u00b0   target {smooth_at(t, sp, td, 0.0):.0f}\u00b0', False)], F_MB, F_SUBB, BLU)
        g.text((X1, Y1 + 8), 'time: last 24 s', font=F_S, fill=(130, 130, 130), anchor='ra')
        lx, ly = X0, Y1 + 17                                               # legend under the plot: measured / target
        g.line((lx, ly, lx + 22, ly), fill=BLU, width=3); g.text((lx + 28, ly), 'measured', font=F_S, fill=BLU, anchor='lm')
        for k in range(3): g.line((lx + 100 + 9 * k, ly, lx + 105 + 9 * k, ly), fill=(130, 130, 130), width=2)
        g.text((lx + 128, ly), 'target', font=F_S, fill=(110, 110, 110), anchor='lm')
        g.text((W - 12, H - 8), 'Pressures and angles logged in this run', font=F_S, fill=(140, 140, 140), anchor='rb')
        pill(im, f'{what} \u00b7 {"1" if spd <= 1 else f"{spd:g}"}\u00d7')
        yield im


qp = np.load(D + 'qp.npy'); qr = np.load(D + 'qr.npy')
STEP_SEGS = lambda s1, s2: [(s1 - 3.0, s1 - 0.3, 6), (s1 - 0.3, s1 + 1.6, 1), (s1 + 1.6, s2 - 0.3, 8), (s2 - 0.3, s2 + 1.6, 1), (s2 + 1.6, s2 + 3.4, 6)]
# raw 1x footage: pitch  t_raw = t_data + 16.79 ; roll  t_raw = t_data - 6.37 (motion onsets, 15 s step spacing)
S1a = step_scene(STEP + '04.qp_2_0_.MOV', 16.79, STEP_SEGS(15.0, 30.0), qp, 'p',
                 'Pitch: both actuators push the same way', 'Pitch steps')
S1b = step_scene(STEP + '08.qr_o.MOV', -6.37, STEP_SEGS(15.0, 30.0), qr, 'r',
                 'Roll: the two actuators push opposite ways', 'Roll steps')

# ============ S2a: coupled motion on the joint: roll is told to hold 90° while pitch sweeps 0.1-0.5 Hz ============
HOLD = PHD + '/00.Paperwork/02.T-mech_MPC/Movie/raw/04.IMG_3143.MOV'
HOLD_OFF = 5.77
# (data t0, t1, speed): two cycles at each frequency, slower playback as the frequency rises
HOLD_SEGS = [(16.0, 36.6, 10), (36.6, 48.5, 6), (48.5, 57.4, 4), (57.4, 63.8, 3), (63.8, 70.4, 2)]


def hold_scene():
    a = np.load(D + 'hold.npy')
    t, qp_, qr_, spp, spr = a[:, 0], a[:, 12], a[:, 13], a[:, 14], a[:, 15]
    sched = schedule(HOLD_SEGS)
    vids = remap_frames(HOLD, 'crop=900:1200:90:520', (PW, H), [d + HOLD_OFF for d, _ in sched])
    win = 15.0
    X0, X1 = x0 + 62, W - 18
    for (td, spd), fr in zip(sched, vids):
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0)); g = ImageDraw.Draw(im)
        for ln_i, ln in enumerate(wrap(g, 'Coupled motion: roll holds 90° while pitch moves', F_H, W - PW - 40)):
            g.text((x0 + 20, 26 + 28 * ln_i), ln, font=F_H, fill=INK)
        g.text((x0 + 20, 90), 'Pitch sine 0.1 → 0.5 Hz, two cycles each', font=F_M, fill=(90, 90, 90))
        m = (t >= td - win) & (t <= td)
        xs = lambda tt: X1 - (X1 - X0) * (td - tt) / win
        Y0, Y1 = 180, 330                                                  # pitch: the commanded motion
        ys = plot_axes(g, X0, X1, Y0, Y1, -5, 95, (0, 45, 90))
        polyline(g, xs(t[m][::5]), ys(spp[m][::5]), (130, 130, 130), 2, dash=True)
        polyline(g, xs(t[m][::5]), ys(qp_[m][::5]), BLU, 3)
        rich(g, (X0 - 40, Y0 - 30), [('Pitch ', False), ('q', False), ('p', True), (f'  {smooth_at(t, qp_, td, 0.02):.1f}°   target {smooth_at(t, spp, td, 0.0):.0f}°', False)], F_MB, F_SUBB, BLU)
        Y0, Y1 = 420, 570                                                  # roll: should stay at 90°, zoomed in
        ys = plot_axes(g, X0, X1, Y0, Y1, 75, 105, (80, 90, 100))
        polyline(g, xs(t[m][::5]), ys(spr[m][::5]), (130, 130, 130), 2, dash=True)
        polyline(g, xs(t[m][::5]), ys(np.clip(qr_[m][::5], 75, 105)), RED, 3)
        rich(g, (X0 - 40, Y0 - 30), [('Roll ', False), ('q', False), ('r', True), (f'  {smooth_at(t, qr_, td, 0.02):.1f}°   held at 90°', False)], F_MB, F_SUBB, RED)
        g.text((X1, Y1 + 8), 'time: last 15 s', font=F_S, fill=(130, 130, 130), anchor='ra')
        lx, ly = X0, Y1 + 17                                               # legend: measured / target
        g.line((lx, ly, lx + 22, ly), fill=INK, width=3); g.text((lx + 28, ly), 'measured', font=F_S, fill=INK, anchor='lm')
        for k in range(3): g.line((lx + 100 + 9 * k, ly, lx + 105 + 9 * k, ly), fill=(130, 130, 130), width=2)
        g.text((lx + 128, ly), 'target', font=F_S, fill=(110, 110, 110), anchor='lm')
        g.text((W - 12, H - 8), 'Angles logged in this run', font=F_S, fill=(140, 140, 140), anchor='rb')
        pill(im, f'Coupled motion · {spd:g}×')
        yield im


# ============ S2: coupling, PID vs MPC (logged roll error) ============
def coupling_scene(dur=6.0):
    mpc = np.load(D + 'cmp5.npy'); pid = np.load(D + 'cmp4.npy')
    t = np.arange(len(mpc)) * 0.01
    em, ep, spp = mpc[:, 13] - 90, pid[:, 11] - 90, mpc[:, 14]
    T = t[-1]
    for i in range(int(dur * FPS)):
        tc = T * (i + 1) / (dur * FPS)
        im = Image.new('RGB', (W, H), 'white'); g = ImageDraw.Draw(im)
        g.text((40, 70), 'Pitch tracks a sine (0.5 Hz, then 1 Hz) while roll is told to hold 90°.', font=F_M, fill=INK)
        g.text((40, 96), 'Any roll motion is coupling through the differential drive.', font=F_M, fill=INK)
        X0, X1 = 110, 920
        xs = lambda v: X0 + (X1 - X0) * v / T
        m = t <= tc
        # pitch reference strip
        Y0, Y1 = 140, 230
        ysp = plot_axes(g, X0, X1, Y0, Y1, 0, 90, (0, 90))
        g.text((X0, Y0 - 6), 'pitch setpoint', font=F_S, fill=(120, 120, 120), anchor='lb')
        polyline(g, xs(t[m][::3]), ysp(spp[m][::3]), (130, 130, 130), 2)
        # roll error
        Y0, Y1 = 280, 600
        ye = plot_axes(g, X0, X1, Y0, Y1, -26, 12, (-20, -10, 0, 10))
        g.text((X0, Y0 - 8), 'roll error (°)', font=F_S, fill=(120, 120, 120), anchor='lb')
        polyline(g, xs(t[m][::2]), ye(np.clip(ep[m][::2], -26, 12)), RED, 2)
        polyline(g, xs(t[m][::2]), ye(np.clip(em[m][::2], -26, 12)), BLU, 3)
        g.text((X1, Y0 - 8), 'PID', font=F_MB, fill=RED, anchor='rb')
        g.text((X1 - 60, Y0 - 8), 'MPC', font=F_MB, fill=BLU, anchor='rb')
        for s in range(0, int(T) + 1, 5):
            g.text((xs(s), Y1 + 6), f'{s} s', font=F_S, fill=(120, 120, 120), anchor='mt')
        g.text((W - 12, Y1 + 34), 'Logged roll error from the PID and MPC runs', font=F_S, fill=(140, 140, 140), anchor='rt')
        im = caption_band(im, 'MPC cut the coupling error by 72.5% (RMSE 7.74° → 2.13°)')
        pill(im, 'Coupled motion: why MPC')
        yield im

# ============ S3: square trajectory (no load, 10.16 cm sides), logged end-effector path + ball afterimage ============
def square_scene():
    a = np.load(D + 'sq_small.npy'); t = a[:, 0]; qpp, qrr = a[:, 12], a[:, 13]
    L = 300.0
    X, Y = L * np.sin(np.radians(qrr)), L * np.cos(np.radians(qpp))
    sx, sy = L * np.sin(np.radians(a[:, 15])), L * np.cos(np.radians(a[:, 14]))
    hm = L * np.sin(np.radians(9.74))           # commanded half side 50.75 mm (setpoints 90 +- 9.74 deg) -> 10.16 cm sides
    # gap between the measured point and the commanded square outline while the square was being traced (whole run)
    mv_i = np.flatnonzero(np.hypot(np.gradient(sx, t), np.gradient(sy, t)) > 0.5)
    mv = (t >= t[mv_i[0]]) & (t <= t[mv_i[-1]])
    ax_, ay_ = np.abs(X[mv]), np.abs(Y[mv])
    gap = np.where((ax_ <= hm) & (ay_ <= hm), np.minimum(hm - ax_, hm - ay_),
                   np.hypot(np.maximum(ax_ - hm, 0), np.maximum(ay_ - hm, 0)))
    g_rms, g_max, p_max = np.sqrt(np.mean(gap ** 2)), gap.max(), np.abs(a[mv][:, 8:12]).max()
    ball = np.load(D + 'sq_small_ball.npy')     # ball centre tracked in every frame of SQUARE (source px, 30 fps)
    CW, CH, CXo, CYo = 420, 560, 270, 350       # phone-video part of the composite clip (3:4), LabVIEW screen left out
    bs = PW / CW
    tv0, tv1 = 9.849, 21.35                     # one lap from the corner at data 87.9 s (clip 9.849-19.849 s), then the closed square
    k0, td0 = int(round(tv0 * FPS)), 7.9970 * tv0 + 9.130
    for i, fr in enumerate(frames(SQUARE, tv0, tv1 - tv0, f'crop={CW}:{CH}:{CXo}:{CYo}', (PW, H))):
        # afterimage of the ball: its tracked centre every 3 frames over one lap, older dots fainter;
        # the newest 0.23 s is left out so the dots never cover the ball itself.
        kn = k0 + i
        ov = Image.new('RGBA', (PW, H), (0, 0, 0, 0)); go = ImageDraw.Draw(ov)
        for kk in range(k0, min(kn - 7, k0 + 300) + 1, 3):
            bx, by = (ball[kk, 0] - CXo) * bs, (ball[kk, 1] - CYo) * bs
            al = int(255 * (0.35 + 0.65 * (kk - k0) / max(1, kn - k0)))
            go.ellipse((bx - 4, by - 4, bx + 4, by + 4), fill=ORG + (al,), outline=(255, 255, 255, al))
        fr = Image.alpha_composite(fr.convert('RGBA'), ov).convert('RGB')
        td = 7.9970 * (tv0 + i / FPS) + 9.130
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0)); g = ImageDraw.Draw(im)
        g.text((x0 + 20, 26), 'Square path in Cartesian space', font=F_H, fill=INK)
        g.text((x0 + 20, 58), '10.16 cm sides, 80 s per lap, 30 cm rod', font=F_M, fill=(90, 90, 90))
        cx, cy, half = x0 + 210, 300, 170
        k = lambda v: v / hm * 160.3
        # drawn as the camera sees it: the lap's first corner (-x, -y) is top-left in the video, so +x right, +y down
        c4 = [(cx - k(hm), cy - k(hm)), (cx + k(hm), cy - k(hm)), (cx + k(hm), cy + k(hm)), (cx - k(hm), cy + k(hm)), (cx - k(hm), cy - k(hm))]
        for (ax, ay), (bx, by) in zip(c4[:-1], c4[1:]):
            for f0 in np.arange(0, 1, 0.05):
                g.line((ax + (bx - ax) * f0, ay + (by - ay) * f0, ax + (bx - ax) * (f0 + 0.03), ay + (by - ay) * (f0 + 0.03)), fill=(120, 120, 120), width=2)
        m = (t >= max(td0, td - 80)) & (t <= td)                         # built up over the lap, like the dots on the video
        polyline(g, cx + k(X[m][::4]), cy + k(Y[m][::4]), BLU, 3)
        j = np.searchsorted(t, td); j = min(j, len(t) - 1)
        px, py = cx + k(X[j]), cy + k(Y[j])
        g.ellipse((px - 8, py - 8, px + 8, py + 8), fill=ORG, outline='white', width=2)
        g.text((cx - half, cy + half + 18), 'dashed box: commanded square   blue: measured', font=F_S, fill=(120, 120, 120))
        g.text((cx - half, cy + half + 38), 'dots on the video: the ball, tracked frame by frame', font=F_S, fill=(120, 120, 120))
        g.text((x0 + 20, 540), f'Gap to the square: RMS {g_rms:.1f} mm', font=F_MB, fill=INK)
        g.text((x0 + 20, 568), f'largest {g_max:.1f} mm, overshooting a corner', font=F_M, fill=INK)
        g.text((x0 + 20, 594), f'Chamber pressures stayed within ±{np.ceil(p_max):.0f} kPa', font=F_M, fill=INK)
        g.text((W - 12, H - 8), 'Path and gaps from the logged joint angles of this run', font=F_S, fill=(140, 140, 140), anchor='rb')
        pill(im, 'Square trajectory · 8×')
        yield im

# ============ S4: 1 kg step with gravity compensation ============
def gravity_scene():
    on = np.load(D + 'g00.npy'); off = np.load(D + 'g_off.npy')
    ton, qon, spon = on[:, 0], on[:, 12], on[:, 14]
    toff, qoff = off[:, 0] + 12.72, off[:, 13]          # same step program, steps 12.72 s earlier in that log
    tv0, tv1 = 12.6, 21.8
    for i, fr in enumerate(frames(GRAV, tv0, tv1 - tv0, 'crop=1080:1440:0:240', (PW, H))):
        td = 3.9951 * (tv0 + i / FPS) + 19.390
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0)); g = ImageDraw.Draw(im)
        g.text((x0 + 20, 26), '1 kg at 30 cm, pitch steps', font=F_H, fill=INK)
        g.text((x0 + 20, 58), 'MPC with a gravity term mgL sin q', font=F_M, fill=(90, 90, 90))
        X0, X1, Y0, Y1 = x0 + 62, W - 18, 120, 470
        ys = plot_axes(g, X0, X1, Y0, Y1, 40, 115, (40, 60, 80, 100))
        win = 30.0
        xs = lambda tt: X1 - (X1 - X0) * (td - tt) / win
        mo = (toff >= td - win) & (toff <= td)
        polyline(g, xs(toff[mo][::4]), ys(np.clip(qoff[mo][::4], 40, 115)), (245, 158, 11), 2)
        m = (ton >= td - win) & (ton <= td)
        polyline(g, xs(ton[m][::4]), ys(spon[m][::4]), (130, 130, 130), 2, dash=True)
        polyline(g, xs(ton[m][::4]), ys(np.clip(qon[m][::4], 40, 115)), BLU, 3)
        g.text((X0 + 8, Y0 + 4), 'with gravity term (this run)', font=F_MB, fill=BLU)
        g.text((X0 + 8, Y0 + 26), 'without (separate run, same steps)', font=F_M, fill=(217, 119, 6))
        g.text((X0 + 8, Y0 + 48), '- - target', font=F_M, fill=(120, 120, 120))
        g.text((X1, Y1 + 8), 'time: last 30 s', font=F_S, fill=(130, 130, 130), anchor='ra')
        g.text((x0 + 20, 88), 'Pitch angle (\u00b0)', font=F_S, fill=(120, 120, 120))
        g.text((x0 + 20, 520), 'Average overshoot', font=F_MB, fill=INK)
        g.text((x0 + 20, 548), 'pitch 32.8% → 8.3%', font=F_M, fill=INK)
        g.text((x0 + 20, 574), 'roll  26.0% → 8.2%', font=F_M, fill=INK)
        g.text((W - 12, H - 8), 'Angles logged in each run', font=F_S, fill=(140, 140, 140), anchor='rb')
        pill(im, '1 kg payload · 4×')
        yield im

# ============ S5: pick and place ============
def pick_scene():
    for fr in frames(CYCLE, 0.5, 8.0, 'crop=1080:810:0:700', (W, H)):
        im = caption_band(fr, '1-DOF gripper (0.14 kg), 16 s cycle: 20 of 20 transfers')
        pill(im, 'Pick and place · 4×')
        yield im


# ============ S6: disturbance trials (final version, Fig. 12) ============
def disturb_scene():
    for fr in frames(DIST, 0.0, 15.0, 'crop=1080:810:0:700', (W, H), 1.5):          # footage already 4x -> 6x
        im = caption_band(fr, 'Hits and pushes during the pick-and-place cycle (qualitative trials)')
        pill(im, 'External disturbance \u00b7 6\u00d7')
        yield im


w = Writer(OUT, crf=23)
grab = {}
w.scene(S1a, on_frame=lambda i, im: grab.setdefault('s1', im) if i == 75 else None)
w.scene(S1b)
w.scene(hold_scene())
w.scene(coupling_scene())
w.scene(square_scene())
w.scene(gravity_scene())
w.scene(pick_scene())
w.scene(disturb_scene())
print('seconds', w.close())
grab['s1'].save(OUT.replace('.mp4', '_still.png'))
