"""Pneu-SMA explainer (960x720) and hover loop (640x480): SMA springs inside a vacuum artificial muscle (KRoC 2023).

Facts: KRoC 2023 paper (KRoC_2023_공영진_v2.pdf) and poster. Footage: 01.Pneu_SMA/미디어1.wmv (10 kg lift; its
state labels switch to "SMA on" at 22.8 s and to "atmosphere" at 34.8 s).
Strain: the lower edge of the actuator's bottom plate, tracked frame by frame (pneusma_track.py -> WORK/ps/plate.npy),
divided by one pixel length fitted so the clip's vacuum and SMA plateaus map onto the paper's 0.26 and 0.40
(fit: 110 px; the plateaus then read 0.26 and 0.40). The clip is always decoded from t = 0: it has no packet
timestamps, and an input seek to 1.0 s lands at 7.73 s, which had put the old hover 6.7 s ahead of its readout.
Blocked force: logged run test_data/70kpa.xlsx, sheet 50-2 (131 N vacuum, 157.2 N with SMA).
Usage: python3 pneusma_video.py OUT_explainer.mp4 OUT_hover.mp4
"""
import os
import subprocess, sys
import numpy as np
import openpyxl
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import *

OUT, OUT_HOVER = sys.argv[1], sys.argv[2]
SRC = PHD + '/05.연구/01.Pneu_SMA/'
LIFT = SRC + '미디어1.wmv'
CFG = WORK + '/ps/pp/ppt/media/image3.png'          # poster: pneumatic muscle + SMA -> Pneu-SMA
BLU, RED = (37, 99, 235), (192, 0, 0)
F_S = fnt('Regular', 15)
F_M = fnt('Regular', 18)
F_MB = fnt('Bold', 18)
F_H = fnt('Bold', 22)
F_BIG = fnt('Bold', 40)
SMA_ON, VENT = 22.8, 34.8
VF = 'crop=406:676:437:0'                         # the clip's video panel, without its burnt-in labels


def white(path):
    im = Image.open(path).convert('RGBA')
    bg = Image.new('RGBA', im.size, (255, 255, 255, 255))
    return Image.alpha_composite(bg, im).convert('RGB')


# ---- tracked actuator plate -> contraction strain ----
_P = np.load(WORK + '/ps/plate.npy')                  # t, y of the bottom plate's lower edge (decoded from t = 0)
tt, yy = _P[:, 0], np.convolve(_P[:, 1], np.ones(5) / 5, mode='same')
_med = lambda a, b: float(np.median(_P[(_P[:, 0] > a) & (_P[:, 0] < b), 1]))
base, dv, ds = _med(1, 3.5), _med(1, 3.5) - _med(16, 22), _med(1, 3.5) - _med(30, 34.5)
LPX = (dv ** 2 + ds ** 2) / (dv * 0.26 + ds * 0.40)  # one scale fitted to the paper's two plateaus (about 110 px)
STRAIN = lambda t: float(np.clip((base - np.interp(t, tt, yy)) / LPX, 0, 0.5))
S_VAC = None                                        # strain when the SMA is switched on (set below)


S_VAC = STRAIN(SMA_ON)

# ---- logged blocked force ----
wb = openpyxl.load_workbook(SRC + 'test_data/70kpa.xlsx', read_only=True, data_only=True)
rows = list(wb['50-2'].iter_rows(values_only=True))[1:]
BF = np.array([[np.nan if (v is None or isinstance(v, str)) else float(v) for v in r[:5]] for r in rows])
BF = BF[~np.isnan(BF[:, 0])]
BF = BF[np.argsort(BF[:, 0], kind='stable')]
bt, bI, bT, bF = BF[:, 0], BF[:, 1], BF[:, 2], BF[:, 3]
T_VAC = 29.0                                       # vacuum applied (force starts to rise)
T_SMA = float(bt[np.argmax(bI > 500)])             # 1.5 A switched on


def scene_config(dur=6.0):
    fig = white(CFG).crop((60, 15, 2445, 1700))
    f = fit(fig, W - 120, H - 64 - 62 - 40)
    for i in range(int(dur * FPS)):
        im = Image.new('RGB', (W, H), 'white'); im.paste(f, ((W - f.width) // 2, 60))
        g = ImageDraw.Draw(im)
        g.text((W - 24, H - 74), 'd = 30 mm, l = 80 mm, four SMA springs (0.51 mm wire)', font=F_S, fill=GREY, anchor='rb')
        pill(im, 'Pneu-SMA: SMA muscles inside a vacuum actuator')
        yield caption_band(im, 'Four SMA springs fill the empty chamber of a vacuum muscle')


def state_pill(g, x, y, txt, on, col):
    w = g.textlength(txt, font=F_MB) + 28
    g.rounded_rectangle((x, y, x + w, y + 34), radius=17, fill=col if on else (236, 236, 236))
    g.text((x + 14, y + 17), txt, font=F_MB, fill='white' if on else (150, 150, 150), anchor='lm')
    return x + w


SPEED = 2.5


def scene_lift():
    PW = 432
    hist = []
    for i, fr in enumerate(frames(LIFT, 0, 42.8, VF, (PW, H), speed=SPEED)):
        ts = i / FPS * SPEED                       # clip time
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0))
        g = ImageDraw.Draw(im)
        x0 = PW + 28
        g.text((x0, 26), 'Lifting 10 kg', font=F_H, fill=INK)
        vac_on, sma_on = ts < VENT, SMA_ON <= ts < VENT
        x = state_pill(g, x0, 70, 'Vacuum −50 kPa', vac_on, BLU)
        state_pill(g, x + 12, 70, 'SMA heated', sma_on, RED)
        s = STRAIN(ts)
        hist.append((ts, s))
        # strain bar: blue part from vacuum (up to 0.26), red part from SMA
        BX0, BX1, BY = x0, W - 40, 150
        g.text((BX0, BY), 'Contraction strain', font=F_M, fill=INK)
        sma_part = ts >= SMA_ON and s > S_VAC + 0.005      # red only for contraction added after the SMA is switched on
        g.text((BX1, BY - 6), f'{s:.2f}', font=F_BIG, fill=RED if sma_part else BLU, anchor='ra')
        sx = lambda v: BX0 + (BX1 - BX0) * v / 0.45
        g.rectangle((BX0, BY + 46, BX1, BY + 76), fill=(240, 240, 240))
        g.rectangle((BX0, BY + 46, sx(min(s, S_VAC) if ts >= SMA_ON else s), BY + 76), fill=BLU)
        if sma_part:
            g.rectangle((sx(S_VAC), BY + 46, sx(s), BY + 76), fill=RED)
        for v in (0.26, 0.40):
            g.line((sx(v), BY + 40, sx(v), BY + 82), fill=(90, 90, 90), width=2)
            g.text((sx(v), BY + 88), f'{v:.2f}', font=F_S, fill=GREY, anchor='mt')
        # trace
        X0, X1, Y0, Y1 = x0 + 46, W - 40, 340, 520
        g.line((X0, Y1, X1, Y1), fill=(200, 200, 200)); g.line((X0, Y0, X0, Y1), fill=(200, 200, 200))
        ys = lambda v: Y1 - (Y1 - Y0) * v / 0.45
        xs = lambda t: X0 + (X1 - X0) * t / 42.8
        for v in (0.26, 0.40):
            g.line((X0, ys(v), X1, ys(v)), fill=(225, 225, 225))
        g.rectangle((xs(SMA_ON), Y0, xs(min(ts, VENT)), Y1), fill=(253, 236, 236)) if ts > SMA_ON else None
        pts = [(xs(a), ys(b)) for a, b in hist]
        if len(pts) > 1:
            g.line(pts, fill=INK, width=3)
        g.text((X0 - 40, Y0 - 26), 'Contraction strain (tracked from the footage)', font=F_S, fill=GREY)
        for v in (0.0, 0.26, 0.40):
            g.text((X0 - 6, ys(v)), f'{v:.2f}', font=F_S, fill=GREY, anchor='rm')
        for s_ in range(10, 43, 10):
            g.text((xs(s_), Y1 + 6), f'{s_} s', font=F_S, fill=GREY, anchor='mt')
        g.rectangle((X0, Y1 + 34, X0 + 16, Y1 + 46), fill=(253, 236, 236), outline=(230, 190, 190))
        g.text((X0 + 22, Y1 + 40), 'SMA heated', font=F_S, fill=GREY, anchor='lm')
        pill(im, f'Pneu-SMA, 10 kg load · {SPEED:g}×')
        cap = ('Vacuum alone contracts the muscle to a strain of about 0.26' if ts < SMA_ON + 1.0 else
               'Heating the inner SMA adds about 0.14 more under the same load' if ts < VENT + 0.5 else
               'Venting to atmosphere lowers the load')
        yield caption_band(im, cap)


def scene_force(dur=9.0):
    rend = fit(white(CFG).crop((1770, 15, 2445, 1700)), 280, 470)       # the Pneu-SMA rendering of the poster figure
    X0, X1, Y0, Y1 = 380, W - 40, 110, 470
    t0, t1 = T_VAC - 3, 92.0
    xs = lambda t: X0 + (X1 - X0) * (t - t0) / (t1 - t0)
    ys = lambda f: Y1 - (Y1 - Y0) * f / 180
    n = int(dur * FPS)
    for i in range(n):
        tc = t0 + (t1 - t0) * min(1.0, i / (n - 1.2 * FPS))
        im = Image.new('RGB', (W, H), 'white'); im.paste(rend, (40 + (280 - rend.width) // 2, 140))
        g = ImageDraw.Draw(im)
        g.text((40, 70), 'Blocked force, logged', font=F_H, fill=INK)
        g.text((40, 100), 'Vacuum −50 kPa, then SMA at 1.5 A', font=F_S, fill=GREY)
        g.line((X0, Y1, X1, Y1), fill=(170, 170, 170)); g.line((X0, Y0, X0, Y1), fill=(170, 170, 170))
        for f in (0, 50, 100, 150):
            g.line((X0 - 4, ys(f), X1, ys(f)), fill=(232, 232, 232))
            g.text((X0 - 8, ys(f)), f'{f} N', font=F_S, fill=GREY, anchor='rm')
        for s in range(0, 61, 10):
            g.text((xs(T_VAC + s), Y1 + 8), f'{s} s', font=F_S, fill=GREY, anchor='mt')
        g.text((X0 - 8, Y0 - 24), 'Blocked force (N)', font=F_S, fill=GREY)
        g.text((X0, Y1 + 62), 'time after the vacuum is applied', font=F_S, fill=GREY)
        g.rectangle((X0, Y1 + 32, X0 + 16, Y1 + 44), fill=(253, 236, 236), outline=(230, 190, 190))
        g.text((X0 + 22, Y1 + 38), 'SMA at 1.5 A', font=F_S, fill=GREY, anchor='lm')
        if tc > T_SMA:
            g.rectangle((xs(T_SMA), Y0, xs(min(tc, 77.4)), Y1), fill=(253, 236, 236))
        m = (bt >= t0) & (bt <= tc)
        pts = list(zip(xs(bt[m]), ys(bF[m])))
        if len(pts) > 1:
            g.line(pts, fill=BLU, width=4)
        if tc > T_SMA + 2:
            g.line((xs(T_VAC + 5), ys(131), xs(92), ys(131)), fill=(120, 120, 120), width=1)
            g.text((xs(T_VAC + 12), ys(131) - 4), '131 N, vacuum only', font=F_MB, fill=BLU, anchor='lb')
        if tc > 77.4:
            g.line((xs(T_VAC + 5), ys(157.2), xs(92), ys(157.2)), fill=(120, 120, 120), width=1)
            g.text((xs(T_SMA - 1), ys(157.2) - 6), '157 N with SMA at 50 °C (+20%)', font=F_MB, fill=RED, anchor='rb')
        k = int(np.searchsorted(bt, tc)); k = min(k, len(bt) - 1)
        tmp = f'SMA temperature {bT[k]:.0f} °C' if tc <= 78 else f'SMA temperature peaked at {np.nanmax(bT):.0f} °C'
        g.text((X1, Y1 + 40), tmp, font=F_M, fill=RED if bI[k] > 500 else GREY, anchor='ra')
        pill(im, 'Same volume, more force')
        yield caption_band(im, 'The SMA adds 26 N (+20%) on top of the 131 N vacuum force')


def hover():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', '30', '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT_HOVER],
                         stdin=subprocess.PIPE)
    fb = fnt('Bold', 30); fs = fnt('Bold', 64); fl = fnt('Regular', 22)
    for i, fr in enumerate(frames(LIFT, 0, 42.5, VF, (288, 480), speed=3.0)):   # no input seek (see docstring)
        ts = i / FPS * 3.0
        if ts < 1.0:
            continue
        im = Image.new('RGB', (640, 480), 'white'); im.paste(fr, (0, 0))
        g = ImageDraw.Draw(im)
        vac_on, sma_on = ts < VENT, SMA_ON <= ts < VENT
        for y, txt, on, c in ((26, 'Vacuum', vac_on, BLU), (82, 'SMA', sma_on, RED)):
            g.rounded_rectangle((310, y, 620, y + 46), radius=23, fill=c if on else (236, 236, 236))
            g.text((465, y + 23), txt, font=fb, fill='white' if on else (160, 160, 160), anchor='mm')
        s = STRAIN(ts)
        g.text((465, 176), 'contraction strain', font=fl, fill=GREY, anchor='mm')
        sma_part = ts >= SMA_ON and s > S_VAC + 0.005
        g.text((465, 236), f'{s:.2f}', font=fs, fill=RED if sma_part else BLU, anchor='mm')
        BX0, BX1 = 320, 610
        sx = lambda v: BX0 + (BX1 - BX0) * v / 0.45
        g.rectangle((BX0, 300, BX1, 340), fill=(240, 240, 240))
        g.rectangle((BX0, 300, sx(min(s, S_VAC) if ts >= SMA_ON else s), 340), fill=BLU)
        if sma_part:
            g.rectangle((sx(S_VAC), 300, sx(s), 340), fill=RED)
        for v, lab in ((0.0, '0'), (0.26, '0.26'), (0.40, '0.40')):
            g.line((sx(v), 340, sx(v), 350), fill=(120, 120, 120), width=2)
            g.text((sx(v), 354), lab, font=fl, fill=GREY, anchor='mt')
        g.text((465, 420), '10 kg load', font=fb, fill=INK, anchor='mm')
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()


if __name__ == '__main__':
    w = Writer(OUT, xf=0.4, crf=22)
    w.scene(scene_config())
    w.scene(scene_lift())
    w.scene(scene_force())
    print('seconds', w.close())
    hover()
