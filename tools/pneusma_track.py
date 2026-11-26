"""Track the lower edge of the Pneu-SMA actuator's bottom plate in 미디어1.wmv, frame by frame.

Decoded from t = 0 with no seeking: this WMV has no packet timestamps, and an input seek to 1.0 s lands at 7.73 s.
Output WORK/ps/plate.npy (WORK = HOMEPAGE_WORK, see paths.py): columns t (s, clip time at 30 fps), y (px, panel crop coordinates).
"""
import os
import sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import frames
S = PHD + '/05.연구/01.Pneu_SMA/미디어1.wmv'
SIDES = (range(160, 172), range(230, 242))           # plate ends seen against the grey wall, either side of the rail
out = []
prev = [280.0, 279.0]
for i, fr in enumerate(frames(S, 0, 42.84, 'crop=406:676:437:0', (406, 676), 1.0)):
    a = np.asarray(fr.convert('L')).astype(float)
    if a.mean() < 20:                                   # the clip fades in from black
        out.append((i / 30, np.nan, np.nan)); continue
    ys = []
    for k, cols in enumerate(SIDES):
        g = np.diff(np.convolve(a[:, list(cols)].mean(1), np.ones(3) / 3, mode='same'))
        lo, hi = int(prev[k] - 6), int(prev[k] + 7)
        j = lo + int(np.argmin(g[lo:hi]))
        y0, y1, y2 = g[j - 1], g[j], g[j + 1]
        den = y0 - 2 * y1 + y2
        y = j + 0.5 + (0.5 * (y0 - y2) / den if den else 0.0)
        prev[k] = y; ys.append(y)
    out.append((i / 30, ys[0], ys[1]))
R = np.array(out)
first = int(np.argmax(~np.isnan(R[:, 1])))
R[:first, 1:] = R[first, 1:]                         # hold the first visible position through the fade-in
np.save(WORK + '/ps/plate.npy', np.c_[R[:, 0], R[:, 1:].mean(1)])
t, y = R[:, 0], R[:, 1:].mean(1)
f = lambda a, b: float(np.median(y[(t > a) & (t < b)]))
rest, vac, sma, vent = f(1, 4.5), f(16, 22), f(30, 34.5), f(40.5, 42.5)
print('left/right disagreement (px): median %.2f, max %.2f' % (np.median(abs(R[:, 1] - R[:, 2])), np.max(abs(R[:, 1] - R[:, 2]))))
print('rest %.2f vac %.2f sma %.2f vent %.2f | rise vac %.2f sma %.2f ratio %.3f' % (rest, vac, sma, vent, rest - vac, rest - sma, (rest - sma) / (rest - vac)))
dv, ds = rest - vac, rest - sma
k = (dv * 0.26 + ds * 0.40) / (dv ** 2 + ds ** 2)
print('one linear scale fitted to the paper plateaus: L = %.1f px -> vac %.3f, sma %.3f' % (1 / k, k * dv, k * ds))
