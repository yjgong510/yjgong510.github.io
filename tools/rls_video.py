"""Explainer video for the RA-L 2022 Retractable Locking System paper (960x720, 4:3).

Scene 1 animates one switching cycle: Fig. 1(b)/(c) rebuilt from the paper's PowerPoint shapes
(rls_schematic_ppt.py), next to Fig. 2(d),
and the paper's timing (two 2.8 A pulses: 0.8 s on, 1.4 s off, 0.5 s on, 3.5 s off).
Scenes 2-4 reuse the experiment footage; footage is cropped, never stretched.
Usage: python3 rls_video.py OUT_explainer.mp4 [OUT_hover.mp4]
The hover (640x480) is its own layout with large labels: the switch cycle with the SA current, then the finger.
"""
import os
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from fonts import font as fnt

OUT = sys.argv[1]
W, H, FPS = 960, 720, 30
MOV = PHD + '/00.Paperwork/01.RA-L_locking/06.Movie/'
FIGD = WORK + '/tm/rp/'
f_pill, f_cap, f_state, f_small, f_lab = fnt('DejaVuSans-Bold.ttf', 22), fnt('DejaVuSans-Bold.ttf', 25), fnt('DejaVuSans-Bold.ttf', 34), fnt('DejaVuSans.ttf', 17), fnt('DejaVuSans-Bold.ttf', 18)
BLUE, RED, GREEN, INK = (37, 99, 235), (220, 38, 38), (22, 163, 74), (25, 25, 25)

def pill(im, txt):
    g = ImageDraw.Draw(im); w = g.textlength(txt, font=f_pill) + 24
    g.rounded_rectangle((14, 14, 14 + w, 50), radius=9, fill=(0, 0, 0))
    g.text((26, 32), txt, font=f_pill, fill='white', anchor='lm')

def caption(im, txt):
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); g = ImageDraw.Draw(ov)
    g.rectangle((0, H - 64, W, H), fill=(0, 0, 0, 165))
    im2 = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    ImageDraw.Draw(im2).text((W // 2, H - 32), txt, font=f_cap, fill='white', anchor='mm')
    return im2

def fit(img, box_w, box_h):
    s = min(box_w / img.width, box_h / img.height)
    return img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)

def clip(path, ss, t, vf, size=(W, H)):
    """Decode a footage segment to RGB frames; the crop in vf must have the same aspect as size."""
    cw, ch = size
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-t', str(t), '-i', path, '-an',
                        '-vf', vf + f',scale={cw}:{ch}:flags=lanczos,fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True, check=True)
    a = np.frombuffer(p.stdout, np.uint8).reshape(-1, ch, cw, 3)
    return [Image.fromarray(x) for x in a]

scenes = []

# ---------------- Scene 1: one switching cycle (paper figures + paper timing) ----------------
fig2 = Image.open(FIGD + 'im-002.png').convert('RGB')           # 4000x2491
k2 = 4000 / 1600
trk_box = (1228, 0, 1570, 395)                                  # Fig 2(d), small coords
trk = fig2.crop(tuple(int(v * k2) for v in trk_box))
BOXW, BOXH = 450, 400
def boxed(img):
    c = Image.new('RGB', (BOXW, BOXH), 'white'); f_ = fit(img, BOXW, BOXH)
    c.paste(f_, ((BOXW - f_.width) // 2, (BOXH - f_.height) // 2)); return c
trk_f = fit(trk, BOXW, BOXH)
ts = trk_f.width / (trk_box[2] - trk_box[0])
TX, TY = 495 + (BOXW - trk_f.width) // 2, 64
def tp(x, y): return (TX + (x - trk_box[0]) * ts, TY + (y - trk_box[1]) * ts)
P = {1: tp(1474, 318), 2: tp(1482, 84), 3: tp(1428, 172), 4: tp(1352, 84)}
CTRL = {(1, 2): tp(1560, 200), (2, 3): tp(1470, 120), (3, 4): tp(1385, 105), (4, 1): tp(1290, 250)}
def bez(a, b, t):
    c = CTRL[(a, b)]; p0, p1 = P[a], P[b]
    return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1])
# paper timing: on 0.8 / off 1.4 / on 0.5 / off 3.5  (6.4 s per cycle)
PH = [(0.0, 0.8, 'on'), (0.8, 2.2, 'off'), (2.2, 2.7, 'on'), (2.7, 6.4, 'off')]
def hook(t):
    """(segment, progress, state, phase) of the hook in the heart-shaped track."""
    if t < 0.8: return (1, 2), t / 0.8, 'LOCKED', 'SA heated: hook rides (1) \u2192 (2), pawl lifts'
    if t < 2.2:
        u = min(1, (t - 0.8) / 0.5); s = 'UNLOCKED' if u >= 1 else 'LOCKED'
        return (2, 3), u, s, 'SA cools: hook drops into (3), pawl stays up'
    if t < 2.7: return (3, 4), (t - 2.2) / 0.5, 'UNLOCKED', 'SA heated again: hook moves (3) \u2192 (4)'
    u = min(1, (t - 2.7) / 0.7); s = 'LOCKED' if u >= 1 else 'UNLOCKED'
    return (4, 1), u, s, 'SA cools: spring drives pawl into the ratchet at (1)'
import rls_schematic_ppt as SCH          # Fig. 1(b)/(c) rebuilt from the paper's PowerPoint shapes
smooth = lambda x: float(np.clip(x, 0, 1)) ** 2 * (3 - 2 * float(np.clip(x, 0, 1)))
def heat(t):
    h = 0.0
    for t0, t1, st in PH:
        if st != 'on' or t < t0:
            continue
        up = 1 - np.exp(-(min(t, t1) - t0) / 0.25)
        h = max(h, up * (np.exp(-(t - t1) / 0.5) if t > t1 else 1.0))
    return float(h)
INTRO = 0.6
n1 = int((INTRO + 6.4 + 0.8) * FPS)
PLX0, PLX1, PLY0, PLY1 = 300, 930, 520, 640
for i in range(n1):
    traw = i / FPS - INTRO
    t = min(max(0.0, traw), 6.4)
    seg, u, state, phase = hook(t)
    hx, hy = bez(seg[0], seg[1], u)
    im = Image.new('RGB', (W, H), 'white')
    # animated Fig. 1(b)/(c): pawl lift follows the hook height in the track
    hook_ppt = SCH.track_point(seg, u)
    lift = SCH.lift_of(hook_ppt[1])
    slide = smooth((t - 1.25) / 0.85)                      # one ratchet tooth while unlocked
    free = smooth((t - 1.1) / 0.2) * (1 - smooth((t - 2.3) / 0.2))
    blocked = smooth((traw - 3.7) / 0.2)
    up = smooth(traw / 0.25) * (1 - smooth((traw - 2.75) / 0.25))
    left = SCH.draw(lift, heat(t), slide, hook_ppt, (fnt('Bold', 17),), up=up, free=free, blocked=blocked)
    im.paste(left, (20, 64))
    im.paste(trk_f, (TX, TY))
    g = ImageDraw.Draw(im)
    g.ellipse((hx - 13, hy - 13, hx + 13, hy + 13), fill=RED, outline='white', width=3)
    # current plot
    g.text((PLX0, PLY0 - 30), 'Switching SMA (SA) current: two 2.8 A pulses per cycle', font=f_small, fill=(90, 90, 90))
    sx = lambda tt: PLX0 + (PLX1 - PLX0) * tt / 6.4
    sy = lambda v: PLY1 - (PLY1 - (PLY0 + 8)) * v / 2.8
    g.line((PLX0, PLY0 + 2, PLX0, PLY1), fill=(160, 160, 160), width=2)          # current axis
    g.line((PLX0, PLY1, PLX1, PLY1), fill=(160, 160, 160), width=2)              # time axis
    for v, lab in ((0.0, '0 A'), (2.8, '2.8 A')):
        g.line((PLX0 - 5, sy(v), PLX0, sy(v)), fill=(160, 160, 160), width=2)
        g.text((PLX0 - 9, sy(v)), lab, font=f_small, fill=(120, 120, 120), anchor='rm')
    g.line((PLX0, sy(2.8), PLX1, sy(2.8)), fill=(232, 232, 232), width=1)
    ov_ = Image.new('RGBA', im.size, (0, 0, 0, 0)); dov = ImageDraw.Draw(ov_)
    for t0, t1, s in PH:
        if s == 'on': dov.rectangle((sx(t0), sy(2.8), sx(t1), PLY1), fill=(234, 88, 12, 45))
    im.paste(Image.alpha_composite(im.convert('RGBA'), ov_).convert('RGB')); g = ImageDraw.Draw(im)
    wave = [(PLX0, PLY1)]
    for t0, t1, s in PH:
        if s == 'on': wave += [(sx(t0), PLY1), (sx(t0), sy(2.8)), (sx(t1), sy(2.8)), (sx(t1), PLY1)]
    wave.append((PLX1, PLY1))
    g.line(wave, fill=(234, 88, 12), width=3)
    for tt in range(0, 7):
        g.text((sx(tt), PLY1 + 6), f'{tt} s', font=f_small, fill=(120, 120, 120), anchor='mt')
    g.line((sx(t), PLY0, sx(t), PLY1 + 2), fill=INK, width=3)
    col = BLUE if state == 'LOCKED' else GREEN
    g.text((22, PLY0 - 6), state, font=f_state, fill=col)
    g.text((22, PLY0 + 40), 'one cycle = 2 pulses', font=f_small, fill=(110, 110, 110))
    g.text((22, PLY0 + 62), '12.47 J, 6.4 s', font=f_small, fill=(110, 110, 110))
    g.text((W // 2, 476), phase, font=f_lab, fill=INK, anchor='mm')
    pill(im, 'Retractable switch: one pulse toggles lock / unlock')
    scenes.append([im])
scenes = [sum(scenes, [])]

# ---------------- Scene 2: energy saving, footage + LOGGED currents (paper Fig. 4b dataset) ----------------
# 02.Data/Test_2/00.Test_2.xlsx, sheet "Total": FA on 10.03 s, SA 19.56-20.72 s, FA2 off 20.72 s, FA1 off 25.15 s.
# Video labels (supplementary, 4x): FA on 59.2, SA on 60.2, locked 61.2, FA off (left) 63.2 -> piecewise time map.
TOT = np.load(WORK + '/tm/rls_total.npy')
def series(tc, ic):
    t, v = TOT[:, tc], TOT[:, ic]; m = np.isfinite(t) & np.isfinite(v); return t[m], v[m]
tF1, iF1 = series(6, 10); tF2, iF2 = series(14, 18); tSA, iSA = series(14, 19)
VK = [55.0, 59.2, 60.2, 61.2, 63.2, 70.0]; DK = [10.03 - 4.2 * 4, 10.03, 19.56, 20.72, 25.15, 25.15 + 6.8 * 4]
data_t = lambda vt: float(np.interp(vt, VK, DK))
S2_T0, S2_DUR = 58.8, 6.4
foot = clip(MOV + 'RAL_Gong_movie_revision_2/Supplementary_Retractable_Locking_System_revision2_RAL.mp4', S2_T0, S2_DUR,
            'crop=1268:660:326:226', size=(960, 500))   # the two footage panels, proportional scale
GX0, GX1, GY0, GY1, TA, TB = 120, 930, 584, 668, 8.0, 28.0
s2 = []
for i, fr in enumerate(foot):
    vt = S2_T0 + i / FPS; td = data_t(vt)
    im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 66)); g = ImageDraw.Draw(im)
    g.text((W // 2, 30), 'Holding 1 kg: locking instead of heating saves 5.6 W', font=f_cap, fill=INK, anchor='mm')
    g.text((20, GY0 - 4), 'Current', font=f_lab, fill=INK); g.text((20, GY0 + 20), '(A)', font=f_small, fill=(110, 110, 110))
    g.line((GX0, GY1, GX1, GY1), fill=(160, 160, 160), width=2)
    xs = lambda tt: GX0 + (GX1 - GX0) * (tt - TA) / (TB - TA)
    ys = lambda v: GY1 - (GY1 - GY0) * v / 3.0
    for tt in range(10, 29, 5): g.text((xs(tt), GY1 + 4), f'{tt} s', font=f_small, fill=(120, 120, 120), anchor='mt')
    g.line((GX0, GY0 - 2, GX0, GY1), fill=(160, 160, 160), width=2)
    for v in (0, 1, 2, 3):
        g.line((GX0 - 5, ys(v), GX0, ys(v)), fill=(160, 160, 160), width=2)
        g.text((GX0 - 9, ys(v)), f'{v}', font=f_small, fill=(120, 120, 120), anchor='rm')
    for (tt_, vv_), col, wdt in (((tF1, iF1), RED, 4), ((tF2, iF2), BLUE, 4), ((tSA, iSA), (234, 88, 12), 3)):
        m = (tt_ >= TA) & (tt_ <= min(td, TB))
        if m.sum() > 1: g.line([(xs(a_), ys(b_)) for a_, b_ in zip(tt_[m], vv_[m])], fill=col, width=wdt)
    if TA <= td <= TB: g.line((xs(td), GY0 - 6, xs(td), GY1), fill=INK, width=2)
    if td >= 20.9: g.text((xs(21.2), ys(2.05) + 6), '5.6 W saved', font=f_lab, fill=BLUE)
    g.text((GX1, GY0 - 18), 'FA, w/o locking', font=f_small, fill=RED, anchor='rt')
    g.text((GX1 - 150, GY0 - 18), 'FA, w/ locking', font=f_small, fill=BLUE, anchor='rt')
    g.text((GX1 - 290, GY0 - 18), 'SA', font=f_small, fill=(234, 88, 12), anchor='rt')
    g.text((W - 16, H - 6), 'Logged currents (paper Fig. 4b data), time-aligned to the events in the video', font=f_small, fill=(130, 130, 130), anchor='rb')
    s2.append(im)
scenes.append(s2)

# ---------------- Scene 3: finger (footage, 1:1 crop) + Fig. 7 ----------------
# Timing read from the clip itself (Flexion_locked_3.8V_2.8A.mp4; its audio starts 0.092 s after the video):
#  - supply switched on at 10.19 s and off at 20.85 s: button clicks in the audio, with the same press/release signature
#    as in Flexion_unlocked_3.8V_2.8A.mp4, whose on-click precedes the end of its flexion by 2.0 s (paper: 2 s unlocked);
#  - five ratchet clicks at 11.63, 11.92, 12.39, 12.63 and 13.16 s, each followed by a step of finger motion
#    (frame differences on the clip's own timestamps); full flexion 3.0 s after switch-on (paper: 3.2 s while locked).
F3 = MOV + 'Finger_step/Flexion_locked_3.8V_2.8A.mp4'
FA_ON, FA_OFF, FLEX_END = 10.19, 20.85, 13.2
CLICKS = [11.63, 11.92, 12.39, 12.63, 13.16]
SEG3 = [(9.7, 14.0, 1), (14.0, 20.4, 4), (20.4, 23.4, 1)]      # (start, end, speed): the powered hold runs at 4x
s3raw, s3t, s3sp = [], [], []
for a_, b_, sp_ in SEG3:
    fr_ = clip(F3, a_, b_ - a_, 'crop=960:720:530:235')
    for k in range(0, len(fr_), sp_):
        s3raw.append(fr_[k]); s3t.append(a_ + k / FPS); s3sp.append(sp_)
S3_T0, S3_T1 = SEG3[0][0], SEG3[-1][1]
cur3 = lambda tt: 2.8 if FA_ON <= tt < FA_OFF else 0.0


def fa_state(tt):
    if tt < FA_ON: return '', INK
    if tt < CLICKS[0]: return 'SMA heating', RED
    if tt < FLEX_END: return 'flexing: the pawl clicks over the ratchet', RED
    if tt < FA_OFF: return 'flexed, current still on', INK
    return 'current off: stays bent, locked', BLUE


s3 = []
for fr, vt, sp_ in zip(s3raw, s3t, s3sp):
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(ov)
    dg.rounded_rectangle((20, 520, W - 20, 656), radius=10, fill=(255, 255, 255, 220))
    im = Image.alpha_composite(fr.convert('RGBA'), ov).convert('RGB'); g = ImageDraw.Draw(im)
    X0, X1, Y0, Y1 = 215, 920, 572, 626
    xs = lambda tt: X0 + (X1 - X0) * (tt - S3_T0) / (S3_T1 - S3_T0)
    ys = lambda a: Y1 - (Y1 - Y0) * a / 3.0
    g.text((36, 556), 'Finger actuator', font=f_lab, fill=INK); g.text((36, 580), 'current (A)', font=f_small, fill=(110, 110, 110))
    g.line((X0, Y1, X1, Y1), fill=(160, 160, 160), width=2)
    g.line((X0, Y0 - 4, X0, Y1), fill=(160, 160, 160), width=2)
    for v, lab in ((0.0, '0'), (2.8, '2.8')):
        g.line((X0 - 5, ys(v), X0, ys(v)), fill=(160, 160, 160), width=2)
        g.text((X0 - 9, ys(v)), lab, font=f_small, fill=(120, 120, 120), anchor='rm')
    for k in (0, 5, 10):
        g.text((xs(FA_ON + k), Y1 + 12), f'{k} s', font=f_small, fill=(120, 120, 120), anchor='mt')
    for c in CLICKS:                                               # ratchet clicks heard in the clip, as ticks once heard
        if c <= vt:
            g.line((xs(c), Y1 - 12, xs(c), Y1 - 2), fill=(234, 88, 12), width=3)
    if vt >= CLICKS[0]:
        g.text((xs(CLICKS[-1]) + 10, Y1 - 7), 'ratchet clicks', font=f_small, fill=(234, 88, 12), anchor='lm')
    q = np.linspace(S3_T0, vt, 400)
    g.line([(xs(t_), ys(cur3(t_))) for t_ in q], fill=RED, width=4)
    g.line((xs(vt), Y0 - 6, xs(vt), Y1), fill=INK, width=2)
    txt, col = fa_state(vt)
    if txt: g.text((X1, 532), txt, font=f_lab, fill=col, anchor='ra')
    im = caption(im, '30 g SMA finger: RLS locks it in 7.81\u00b0 steps'); pill(im, f'Underactuated finger \u00b7 {sp_}\u00d7')
    s3.append(im)
fig7 = Image.open(FIGD + 'im-007.png').convert('RGB')          # 4008x850
k7 = 4008 / 1600
c7 = fig7.crop((int(608 * k7), int(80 * k7), int(948 * k7), int(306 * k7)))     # Fig 7(c) locking points
ef = fig7.crop((int(1352 * k7), 0, int(1600 * k7), int(304 * k7)))            # Fig 7(e)(f) lifting test
eff = fit(ef, 300, 560)
c7f = fit(c7, 560, 420)
NP = int(3.4 * FPS)
pane = Image.new('RGB', (W, H), 'white')
pane.paste(c7f, (40, 120)); pane.paste(eff, (W - 40 - eff.width, 80))
g = ImageDraw.Draw(pane)
g.text((40 + c7f.width // 2, 120 + c7f.height + 16), 'The finger at each locking step', font=f_small, fill=(90, 90, 90), anchor='mt')
g.text((40 + c7f.width // 2, 120 + c7f.height + 40), '(blue: theoretical, photo: actual)', font=f_small, fill=(90, 90, 90), anchor='mt')
g.text((W - 40 - eff.width // 2, 80 + eff.height + 16), 'Lifting test, locked', font=f_small, fill=(90, 90, 90), anchor='mt')
pane = caption(pane, 'Locked, unpowered finger holds 1, 2 and 3 kg plates for 5 min'); pill(pane, 'Underactuated finger')
for q in range(NP):
    s3.append(pane)
scenes.append(s3)

# ---------------- Scene 4: repeatability (x64 footage, 1:1 crop) ----------------
S4_T0, S4_DUR = 12, 4.6
s4raw = clip(MOV + 'Rep/x64.mp4', S4_T0, S4_DUR, 'crop=960:720:250:180')
REP = np.load(WORK + '/tm/rep_log.npy'); rt, rI, rd = REP[:, 0], REP[:, 1] / 1000.0, REP[:, 2]
edges = rt[1:][(rI[1:] > 1.5) & (rI[:-1] <= 1.5)]
elapsed = lambda vt: 64 * vt + 90             # timer reading in the footage (s), assumed equal to log time
s4 = []
for i, fr in enumerate(s4raw):
    vt = S4_T0 + i / FPS; e = elapsed(vt); cyc = int(np.searchsorted(edges, e) // 2)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(ov)
    dg.rounded_rectangle((20, 70, 470, 396), radius=10, fill=(255, 255, 255, 228))
    im = Image.alpha_composite(fr.convert('RGBA'), ov).convert('RGB'); g = ImageDraw.Draw(im)
    g.text((40, 84), f'cycle {cyc}', font=f_state, fill=INK)
    g.text((40, 130), 'logged in this run (last 40 s)', font=f_small, fill=(110, 110, 110))
    X0, X1 = 86, 450; win = 40.0; m = (rt >= e - win) & (rt <= e)
    xs = lambda tt: X0 + (X1 - X0) * (tt - (e - win)) / win
    # SA current
    g.text((40, 160), 'SA current (A)', font=f_small, fill=(234, 88, 12))
    Y0, Y1 = 182, 250; g.line((X0, Y1, X1, Y1), fill=(170, 170, 170), width=1); g.line((X0, Y0, X0, Y1), fill=(170, 170, 170), width=1)
    for v, lab in ((0, '0'), (3, '3')):
        g.text((X0 - 8, Y1 - (Y1 - Y0) * v / 3.0), lab, font=f_small, fill=(120, 120, 120), anchor='rm')
    if m.sum() > 1: g.line([(xs(a_), Y1 - (Y1 - Y0) * max(b_, 0) / 3.0) for a_, b_ in zip(rt[m], rI[m])], fill=(234, 88, 12), width=3)
    # ToF distance = pawl position
    g.text((40, 262), 'ToF distance to the switch (mm)', font=f_small, fill=BLUE)
    Y0, Y1 = 284, 362; g.line((X0, Y1, X1, Y1), fill=(170, 170, 170), width=1); g.line((X0, Y0, X0, Y1), fill=(170, 170, 170), width=1)
    for v, lab in ((0, '0'), (70, '70')):
        g.text((X0 - 8, Y1 - (Y1 - Y0) * v / 70.0), lab, font=f_small, fill=(120, 120, 120), anchor='rm')
    g.text((X0, Y1 + 4), '\u221240 s', font=f_small, fill=(120, 120, 120), anchor='lt'); g.text((X1, Y1 + 4), 'now', font=f_small, fill=(120, 120, 120), anchor='rt')
    if m.sum() > 1: g.line([(xs(a_), Y1 - (Y1 - Y0) * np.clip(b_, 0, 70) / 70.0) for a_, b_ in zip(rt[m], rd[m])], fill=BLUE, width=3)
    im = caption(im, '877 cycles before the first miss, fixed by +200 ms heating'); pill(im, 'Repeatability (64\u00d7)')
    s4.append(im)
scenes.append(s4)

# ---------------- join with 0.4 s crossfades and encode ----------------
XF = int(0.4 * FPS)
out = list(scenes[0])
for sc in scenes[1:]:
    tail = out[-XF:]; out = out[:-XF]
    for q in range(XF):
        out.append(Image.blend(tail[q], sc[q], (q + 1) / (XF + 1)))
    out += sc[XF:]
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for f in out: wr.stdin.write(f.tobytes())
wr.stdin.close(); wr.wait()
out[int((INTRO + 1.5) * FPS)].save(OUT.replace('.mp4', '_still.png'))
print('frames', len(out), 'seconds', round(len(out) / FPS, 1))

# ---------------- hover loop (640x480): large labels that read in the 240 px thumbnail ----------------
if len(sys.argv) > 2:
    HOV = sys.argv[2]
    fB, fBig, fT = fnt('Bold', 28), fnt('Bold', 36), fnt('Regular', 24)
    ORG = (234, 88, 12)
    hov = []

    def axes(g, X0, X1, Y0, Y1, ytick, x_labels):
        g.line((X0, Y0 - 4, X0, Y1), fill=(150, 150, 150), width=2); g.line((X0, Y1, X1, Y1), fill=(150, 150, 150), width=2)
        for v, lab in ytick:
            g.line((X0 - 6, v, X0, v), fill=(150, 150, 150), width=2)
            g.text((X0 - 10, v), lab, font=fT, fill=(110, 110, 110), anchor='rm')
        for x, lab in x_labels:
            g.text((x, Y1 + 6), lab, font=fT, fill=(110, 110, 110), anchor='mt')

    # part 1: one switching cycle, the SA current under it
    for i, fr in enumerate(scenes[0]):
        traw = i / FPS - INTRO; t = min(max(0.0, traw), 6.4)
        state = hook(t)[2]
        top = fr.crop((10, 56, 950, 470)).resize((640, 282), Image.LANCZOS)
        im = Image.new('RGB', (640, 480), 'white'); im.paste(top, (0, 0)); g = ImageDraw.Draw(im)
        g.text((14, 292), 'Switching SMA current', font=fB, fill=ORG)
        g.text((626, 288), state, font=fBig, fill=BLUE if state == 'LOCKED' else GREEN, anchor='ra')
        X0, X1, Y0, Y1 = 92, 626, 346, 432
        sx = lambda tt: X0 + (X1 - X0) * tt / 6.4
        sy = lambda v: Y1 - (Y1 - Y0) * v / 2.8
        axes(g, X0, X1, Y0, Y1, ((sy(2.8), '2.8 A'), (sy(0), '0')), [(sx(k), f'{k} s') for k in (2, 4, 6)])
        wave = [(X0, Y1)]
        for t0, t1, st in PH:
            if st == 'on': wave += [(sx(t0), Y1), (sx(t0), sy(2.8)), (sx(t1), sy(2.8)), (sx(t1), Y1)]
        wave.append((X1, Y1))
        g.line(wave, fill=ORG, width=4)
        g.line((sx(t), Y0 - 6, sx(t), Y1), fill=INK, width=3)
        hov.append(im)
    # part 2: the finger flexes in ratchet steps, then stays bent when its current is cut
    HSTATE = lambda tt: ('Heating', RED) if FA_ON <= tt < CLICKS[0] else (('Flexing', RED) if CLICKS[0] <= tt < FLEX_END else
                        (('Locked at 0 A', BLUE) if tt >= FA_OFF else ('', INK)))
    for fr, vt in zip(s3raw, s3t):
        im = fr.resize((640, 480), Image.LANCZOS)
        ov = Image.new('RGBA', (640, 480), (0, 0, 0, 0)); dg = ImageDraw.Draw(ov)
        dg.rounded_rectangle((10, 300, 630, 472), radius=12, fill=(255, 255, 255, 230))
        im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); g = ImageDraw.Draw(im)
        g.text((26, 310), 'Finger SMA current', font=fB, fill=RED)
        X0, X1, Y0, Y1 = 92, 612, 368, 432
        xs = lambda tt: X0 + (X1 - X0) * (tt - S3_T0) / (S3_T1 - S3_T0)
        ys = lambda a: Y1 - (Y1 - Y0) * a / 2.8
        axes(g, X0, X1, Y0, Y1, ((ys(2.8), '2.8 A'), (ys(0), '0')), [(xs(FA_ON + k), f'{k} s') for k in (0, 5, 10)])
        q = np.linspace(S3_T0, vt, 400)
        g.line([(xs(t_), ys(cur3(t_))) for t_ in q], fill=RED, width=4)
        g.line((xs(vt), Y0 - 6, xs(vt), Y1), fill=INK, width=3)
        txt, col = HSTATE(vt)
        if txt:
            g.text((614, 310), txt, font=fB, fill=col, anchor='ra')
        hov.append(im)
    # hold the last frame, crossfade back into the first for a seamless loop
    hov += [hov[-1]] * int(0.8 * FPS)
    xf = int(0.4 * FPS)
    loop = [Image.blend(hov[-xf + q], hov[q], (q + 1) / (xf + 1)) for q in range(xf)]
    seq = hov[xf:-xf] + loop
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', HOV],
                           stdin=subprocess.PIPE)
    for f in seq: enc.stdin.write(f.tobytes())
    enc.stdin.close(); enc.wait()
    print('hover seconds', round(len(seq) / FPS, 1))
