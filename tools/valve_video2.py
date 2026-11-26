"""On/off-valve paper (Actuators 2026, 15, 290): explainer (960x720), hover loop and thumbnail (640x480).

Footage 260424_MDPI, cropped 950x1425 (2:3) and scaled proportionally; the right side is Figure 1(b) of the paper
(identical in the v2 PDF) with the four valves lit from LOGGED valve on-times of the same run, chamber tint from
logged P1/P2 and the logged joint angle q.
  Scene 1  IMG_8312, 4 -> 98 -> 4 deg staircase   <-> 01.step_0_90_15_5s.xlsx  (video - log = +3.73 s)
  Scene 2  IMG_8315, sinusoids 15-75 deg, 0.5 Hz then 1 Hz  <-> 04.sin_0_90_0.5-1.0.xlsx, long sheet
           (video - log = -247.77 s; tracked link angle vs logged q: RMS 1.1 deg, slope 1.01)
The hover and thumbnail use scene 2 (one 0.5 Hz and one 1 Hz burst) with no speed or other labels.
Usage: python3 valve_video2.py OUT_explainer.mp4 OUT_hover.mp4 OUT_thumb.jpg
"""
import os
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from fonts import font
from reel import frames, Writer

OUT, OUT_HOVER, OUT_JPG = sys.argv[1:4]
MOV = PHD + '/05.연구/00.Multi DoF joint/01.Movie/260424_MDPI/'
LEFT_VF = 'split[a][b];[b]crop=50:1425:130:478,gblur=sigma=12[bl];[a]crop=950:1425:130:478[c];[c][bl]overlay=0:0'
W, H = 480, 720
f_title, f_mode, f_sub = font(True, 21), font(True, 19), font(False, 15)
f_lab, f_lab2, f_note, f_pill = font(True, 15), font(False, 12), font(False, 11), font(True, 18)
GREEN, ORANGE, BLUE = (22, 163, 74), (234, 88, 12), (37, 99, 235)

# ---------- schematic (Figure 1b) ----------
S = 6271 / 1254
x0s, y0s, x1s, y1s = 430, 0, 1250, 515
FIG = Image.open(WORK + '/rev/v2fig/f-000.png').convert('RGB').crop((int(x0s * S), int(y0s * S), int(x1s * S), int(y1s * S)))
_sc0 = 470 / (x1s - x0s)
ImageDraw.Draw(FIG).rectangle((0, 0, 40 / _sc0 * S, 30 / _sc0 * S), fill='white')   # hide the "(b)" panel label


class Schematic:
    def __init__(self, width, x, y):
        self.sc = width / (x1s - x0s)
        self.img = FIG.resize((width, round((y1s - y0s) * self.sc)), Image.LANCZOS)
        self.x, self.y = x, y
        b = self.box
        self.valves = {'V1': (b(798, 128, 858, 272), GREEN, 'Ch1 supply'), 'V2': (b(638, 38, 698, 202), ORANGE, 'Ch1 exhaust'),
                       'V3': (b(798, 353, 858, 500), GREEN, 'Ch2 supply'), 'V4': (b(638, 256, 698, 412), ORANGE, 'Ch2 exhaust')}
        self.ch1, self.ch2 = b(937, 64, 1066, 186), b(937, 188, 1066, 310)

    def box(self, a, b, c, d):
        return (self.x + (a - x0s) * self.sc, self.y + (b - y0s) * self.sc, self.x + (c - x0s) * self.sc, self.y + (d - y0s) * self.sc)

    def draw(self, im, d, p1, p2, open_tags=True, kpa=True):
        im.paste(self.img, (self.x, self.y))
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
        dr.rectangle(self.ch1, fill=(37, 99, 235, int(np.clip(p1 / 50, 0, 1) * 110)))
        dr.rectangle(self.ch2, fill=(220, 38, 38, int(np.clip(p2 / 50, 0, 1) * 110)))
        lw = max(2, round(4 * self.sc / 0.573))
        for v, (r, col, _) in self.valves.items():
            if d[v] > 0:
                dr.rounded_rectangle(r, radius=6, fill=col + (int(40 + 70 * d[v]),), outline=col + (255,), width=lw)
        im2 = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
        g = ImageDraw.Draw(im2)
        if open_tags:
            for v, (r, col, _) in self.valves.items():
                if d[v] > 0:
                    g.text(((r[0] + r[2]) / 2, r[3] + 2), 'OPEN', font=f_lab2, fill=col, anchor='mt')
        if kpa:
            for box_, p_ in ((self.ch1, p1), (self.ch2, p2)):
                g.text(((box_[0] + box_[2]) / 2, (box_[1] + box_[3]) / 2), f'{p_:.0f} kPa', font=f_lab, fill='white',
                       anchor='mm', stroke_width=3, stroke_fill=(30, 30, 30))
        return im2


# ---------- logged runs ----------
COLS = json.load(open(WORK + '/tm/valve_cols.json'))


class Run:
    def __init__(self, arr, off):
        self.t = arr[:, 0]
        self.duty = np.stack([arr[:, COLS[f'v{k} (ms)']] for k in range(1, 5)], 1) / 5.0     # on-time / 5 ms PWM period
        self.p1, self.p2, self.q, self.qd = (arr[:, COLS[c]] for c in ('P1', 'P2', 'q', 'qd'))
        self.off = off                                                                         # video time - log time

    def at(self, tv, span):
        lo = np.searchsorted(self.t, tv - self.off - span); hi = np.searchsorted(self.t, tv - self.off)
        w = slice(lo, max(hi, lo + 1)); k = min(w.stop, len(self.t)) - 1
        dd = self.duty[w].mean(0)
        d = dict(V1=float(dd[0]), V2=float(dd[1]), V3=float(dd[2]), V4=float(dd[3]))
        return d, dict(p1=float(self.p1[k]), p2=float(self.p2[k]), q=float(self.q[k]), qd=float(self.qd[k]))


STEP = Run(np.load(WORK + '/tm/valve_data.npy'), 3.73)
SIN = Run(np.load(WORK + '/rev/sin_long.npy'), -247.77)

CH_STATE = lambda sup, exh: 'charge' if sup > exh and sup > 0 else ('discharge' if exh > 0 else 'hold')
MODE_TXT = {'rise': 'Raising the joint', 'fall': 'Lowering the joint', 'settle': 'Settling on the target', 'hold': 'Holding: all valves closed'}
MODE_COL = {'rise': GREEN, 'fall': BLUE, 'settle': (120, 90, 10), 'hold': (90, 90, 90)}


def mode_of(d):
    up, down = d['V3'] + d['V2'], d['V1'] + d['V4']
    if max(up, down) < 0.02: return 'hold'
    if up > 2 * down and up > 0.35: return 'rise'
    if down > 2 * up and down > 0.35: return 'fall'
    return 'settle'


# ---------- explainer panel (480x720) ----------
SCH = Schematic(470, 5, 44)
SH = SCH.img.height
WIN, N_BINS = 4.0, 100                               # both plots show the last 4 s of the log, in real time
QX0, QX1, QY0, QY1 = 62, 466, 412, 472              # joint angle plot
TR_X0, TR_X1, ROW0, ROW_H = 132, 466, 512, 38       # valve duty raster


def panel(d, info, run, tv, title, yr):
    im = Image.new('RGB', (W, H), 'white')
    im = SCH.draw(im, d, info['p1'], info['p2'])
    g = ImageDraw.Draw(im); mode = mode_of(d)
    g.text((12, 10), title, font=f_title, fill=(25, 25, 25))
    g.text((12, SCH.y + SH + 6), MODE_TXT[mode], font=f_mode, fill=MODE_COL[mode])
    g.text((12, SCH.y + SH + 31), f"Ch1 {CH_STATE(d['V1'], d['V2'])} \u00b7 Ch2 {CH_STATE(d['V3'], d['V4'])}",
           font=f_sub, fill=(60, 60, 60))
    lt = run.t + run.off
    m = (lt >= tv - WIN) & (lt <= tv)
    # joint angle: measured q (blue) and target (dashed grey), last 4 s
    g.text((12, QY0 - 18), 'Joint angle (\u00b0), last 4 s', font=f_lab2, fill=(90, 90, 90))
    g.text((QX1, QY0 - 18), f"q = {info['q']:.1f}\u00b0   target {info['qd']:.0f}\u00b0", font=f_lab2, fill=BLUE, anchor='ra')
    lo, hi = yr
    ys = lambda v: QY1 - (QY1 - QY0) * (np.clip(v, lo, hi) - lo) / (hi - lo)
    xs = lambda t: QX0 + (QX1 - QX0) * (t - (tv - WIN)) / WIN
    g.line((QX0, QY0, QX0, QY1), fill=(190, 190, 190)); g.line((QX0, QY1, QX1, QY1), fill=(190, 190, 190))
    for v in (lo, (lo + hi) / 2, hi):
        g.text((QX0 - 5, ys(v)), f'{v:.0f}', font=f_note, fill=(120, 120, 120), anchor='rm')
    if m.sum() > 1:
        pts = list(zip(xs(lt[m][::2]), ys(run.qd[m][::2])))
        for k in range(0, len(pts) - 1, 6):
            g.line(pts[k:k + 3], fill=(150, 150, 150), width=2)
        g.line(list(zip(xs(lt[m][::2]), ys(run.q[m][::2]))), fill=BLUE, width=3)
    # valve duty raster, real time
    g.text((12, ROW0 - 22), 'Valve duty, logged (bar height: 0\u2013100% on-time per PWM cycle)', font=f_lab2, fill=(90, 90, 90))
    edges = np.linspace(tv - WIN, tv, N_BINS + 1)
    idx = np.clip(np.searchsorted(lt, edges), 0, len(lt))
    bw = (TR_X1 - TR_X0) / N_BINS
    for k, (v, (r, col, lab)) in enumerate(SCH.valves.items()):
        y = ROW0 + k * ROW_H
        g.text((12, y + 2), v, font=f_lab, fill=col); g.text((42, y + 4), lab, font=f_lab2, fill=(90, 90, 90))
        g.line((TR_X0, y + 32, TR_X1, y + 32), fill=(205, 205, 205), width=1)
        for q in range(N_BINS):
            a_, b_ = idx[q], idx[q + 1]
            if b_ > a_:
                val = float(run.duty[a_:b_, k].mean())
                if val > 0:
                    xq = TR_X0 + q * bw
                    g.rectangle((xq, y + 32 - 28 * val, xq + bw - 0.4, y + 32), fill=col)
        cx = TR_X0 - 14
        g.ellipse((cx - 6, y + 12, cx + 6, y + 24), fill=col if d[v] > 0 else (225, 225, 225))
    yb = ROW0 + 4 * ROW_H + 2
    g.text((TR_X0, yb), '\u22124 s', font=f_note, fill=(120, 120, 120)); g.text((TR_X1, yb), 'now', font=f_note, fill=(120, 120, 120), anchor='ra')
    g.text((12, H - 28), 'Valve commands, pressures and angle logged in the same run', font=f_note, fill=(130, 130, 130))
    g.text((12, H - 14), '(2 ms minimum pulse).', font=f_note, fill=(130, 130, 130))
    return im


def pill(im, txt):
    g = ImageDraw.Draw(im); w = g.textlength(txt, font=f_pill) + 20
    g.rounded_rectangle((10, 10, 10 + w, 40), radius=8, fill=(0, 0, 0))
    g.text((20, 25), txt, font=f_pill, fill='white', anchor='lm')


def scene(src, t0, dur, run, active, slow_reps, title, pill_txt, yr):
    """Footage frames at 1x from t0; active frames repeated slow_reps times, the rest decimated 8x."""
    for i, fr in enumerate(frames(src, t0, dur, LEFT_VF, (W, H), 1.0)):
        tv = t0 + i / 30
        act = active(tv)
        reps = slow_reps if act else (1 if i % 8 == 0 else 0)
        if not reps:
            continue
        d, info = run.at(tv, 1 / 30 if act else 8 / 30)
        left = fr.copy(); pill(left, pill_txt(act))
        im = Image.new('RGB', (960, 720)); im.paste(left, (0, 0)); im.paste(panel(d, info, run, tv, title, yr), (480, 0))
        for _ in range(reps):
            yield im


# scene 1: staircase, 0.5x around each step, 8x while holding
steps = STEP.t[1:][np.diff(STEP.qd) != 0] + STEP.off
act_step = lambda tv: any(s0 - 0.1 <= tv <= s0 + 1.0 for s0 in steps)
# scene 2: sinusoid bursts at 1x, 8x while holding at 45 deg
_dq = np.r_[0, np.abs(np.diff(SIN.qd))] > 1e-4                     # setpoint changing in this 10 ms sample
moving = np.convolve(_dq.astype(float), np.ones(51), mode='same') > 0  # ...or within 0.25 s of it (holds are flat)
mv_t = SIN.t[moving] + SIN.off
act_sin = lambda tv: bool(np.any(np.abs(mv_t - tv) < 0.4))


def bursts():
    """(start, end) of the setpoint bursts in video time."""
    t = SIN.t + SIN.off; m = moving.astype(int); e = np.diff(m)
    s, f = t[1:][e == 1], t[1:][e == -1]
    return [(a, b) for a, b in zip(s, f) if 0 < a < 54]


# ---------- hover (640x480): footage + compact schematic, no labels ----------
HSCH = Schematic(310, 325, 22)


F_H1, F_H2 = font(True, 22), font(False, 20)


def hover_frame(fr, d, info, hist_q):
    im = Image.new('RGB', (640, 480), 'white'); im.paste(fr, (0, 0))
    im = HSCH.draw(im, d, info['p1'], info['p2'], open_tags=False, kpa=False)
    g = ImageDraw.Draw(im)
    X0, X1, Y0, Y1 = 384, 628, 262, 408                 # last 4 s: target (grey dashed) and measured q (blue)
    g.text((336, 228), 'Joint angle (\u00b0)', font=F_H1, fill=(60, 60, 60))
    g.line((X0, Y1, X1, Y1), fill=(190, 190, 190), width=2); g.line((X0, Y0, X0, Y1), fill=(190, 190, 190), width=2)
    ys = lambda v: Y1 - (Y1 - Y0) * (v - 10) / 70.0
    for v in (15, 45, 75):
        g.text((X0 - 6, ys(v)), f'{v}', font=F_H2, fill=(110, 110, 110), anchor='rm')
    if len(hist_q) > 1:
        xs = [X1 - (len(hist_q) - 1 - k) * (X1 - X0) / 120 for k in range(len(hist_q))]
        qd_pts = [(x, ys(b)) for x, (a, b) in zip(xs, hist_q)]
        for k in range(0, len(qd_pts) - 1, 4):
            g.line(qd_pts[k:k + 3], fill=(150, 150, 150), width=3)
        g.line([(x, ys(a)) for x, (a, b) in zip(xs, hist_q)], fill=BLUE, width=4)
    ly = 458                                              # legend
    g.line((338, ly, 362, ly), fill=BLUE, width=4); g.text((368, ly), 'measured', font=F_H2, fill=BLUE, anchor='lm')
    for k in range(3): g.line((470 + 9 * k, ly, 475 + 9 * k, ly), fill=(150, 150, 150), width=3)
    g.text((502, ly), 'target', font=F_H2, fill=(110, 110, 110), anchor='lm')
    g.text((X0, Y1 + 4), '\u22124 s', font=F_H2, fill=(110, 110, 110), anchor='lt')
    g.text((X1, Y1 + 4), 'now', font=F_H2, fill=(110, 110, 110), anchor='rt')
    return im


if __name__ == '__main__':
    if '--hover-only' not in sys.argv:
        w = Writer(OUT, xf=0.4, crf=21)
        w.scene(scene(MOV + 'IMG_8312.MOV', 13, 57, STEP, act_step, 2, 'Four on/off valves, C-EC control',
                      lambda a: '0.5\u00d7 slow motion' if a else '8\u00d7', (0, 100)))
        w.scene(scene(MOV + 'IMG_8315.MOV', 7.0, 34.5, SIN, act_sin, 1, 'Sinusoid tracking, 0.5 Hz and 1 Hz',
                      lambda a: '1\u00d7' if a else '8\u00d7', (10, 80)))
        print('explainer seconds', w.close())

    B = bursts(); print('bursts (video s):', [(round(a, 2), round(b, 2)) for a, b in B])
    segs = [(B[0][0] - 0.6, B[0][1] + 0.3), (B[2][0] - 0.3, B[2][1] + 0.6)]           # first 0.5 Hz and first 1 Hz burst
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', '30', '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT_HOVER],
                         stdin=subprocess.PIPE)
    parts, thumb = [], None
    for a, b in segs:
        hist_q = []
        for k in range(120):                                                             # the real 4 s before this cut
            info0 = SIN.at(a - (120 - k) / 30, 1 / 30)[1]; hist_q.append((info0['q'], info0['qd']))
        part = []
        for i, fr in enumerate(frames(MOV + 'IMG_8315.MOV', a, b - a, LEFT_VF, (320, 480), 1.0)):
            tv = a + i / 30
            d, info = SIN.at(tv, 1 / 30)
            hist_q.append((info['q'], info['qd'])); hist_q = hist_q[-121:]
            im = hover_frame(fr, d, info, hist_q)
            part.append(im)
            if thumb is None and len(parts) == 0 and i > 100 and d['V3'] > 0.3 and d['V2'] > 0.3:
                thumb = im
        parts.append(part)
    XF = 9                                                                               # 0.3 s crossfades: between the cuts and at the loop
    seq = []
    for k, part in enumerate(parts):
        body = part[XF:len(part) - XF]
        seq += body
        nxt = parts[(k + 1) % len(parts)]
        seq += [Image.blend(part[len(part) - XF + q], nxt[q], (q + 1) / (XF + 1)) for q in range(XF)]
    for im in seq:
        p.stdin.write(im.tobytes())
    n = len(seq)
    p.stdin.close(); p.wait()
    (thumb or seq[0]).resize((800, 600), Image.LANCZOS).save(OUT_JPG, quality=90)
    print('hover seconds', n / 30)
