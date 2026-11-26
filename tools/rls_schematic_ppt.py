"""Animated RA-L Fig. 1(b)/(c), built from the paper's own PowerPoint shapes.

Static parts (head, pawl, ratchet line, track, labels, force symbols, arrows) are the
LibreOffice renders of the original shapes (rls_ppt_layers.py). Parts that change shape
in the figure (return spring, switching SMA coils, hook) are redrawn from their exact
PowerPoint geometry (rls_ppt_geom.py) with the original line widths and colours, the way
PowerPoint itself scales them between Fig. 1(b) and Fig. 1(c).

Figure units: slide width = 800. Fig. 1(b) (unlocked) is the reference pose; Fig. 1(c)
(locked) has the pawl 12.3 units lower and the hook top at the bottom of the track.
"""
import math
import os
import cairo
import numpy as np
from PIL import Image, ImageDraw

from rls_ppt_geom import Slide
from paths import WORK

K = 200 / 60                       # layer resolution: px per figure unit (2x of the output)
REG = (140.0, 196.0, 392.0, 436.0) # figure region shown (units)
OUT_W, OUT_H = 450, 400            # output box (the figure is 420x400, centred)
LAYER_DIR = os.environ.get('RLS_LAYERS', WORK + '/rf/L')
SLIDE_XML = os.environ.get('RLS_SLIDE_XML', WORK + '/rf/x/ppt/slides/slide1.xml')

DELTA = 12.3                       # pawl travel locked -> unlocked (Fig. 1c vs 1b)
P1 = (267.5, 281.3)                # hook top, locked (Fig. 1c)
P3 = (274.1, 257.7)                # hook top, held in the notch (Fig. 1b)
P2 = (283.0, 245.5)                # over-travel, right pocket
P4 = (258.5, 243.5)                # over-travel, left pocket
# way-points through the track channels (between the island and the outer wall)
PATHS = {
    (1, 2): [P1, (279.0, 277.0), (287.0, 268.0), (289.0, 258.0), (287.0, 249.5), P2],
    (2, 3): [P2, (279.5, 250.0), (275.5, 254.8), P3],
    (3, 4): [P3, (270.0, 253.0), (264.0, 247.5), P4],
    (4, 1): [P4, (252.8, 250.0), (252.8, 262.0), (255.5, 272.0), (261.0, 277.8), P1],
}
HOOK_BOTTOM_X = 272.1
GREEN, RED = (22, 163, 74), (192, 0, 0)


def _catmull(pts, n=60):
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = map(np.array, (p[i - 1], p[i], p[i + 1], p[i + 2]))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(np.array(pts[-1]))
    q = np.array(out)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    return q, s / s[-1]


_CURVES = {k: _catmull(v) for k, v in PATHS.items()}


def track_point(seg, u):
    """Hook top on the track drawing (figure units); seg = (from, to), u in 0..1 by arc length."""
    q, s = _CURVES[seg]
    u = float(np.clip(u, 0, 1))
    return (float(np.interp(u, s, q[:, 0])), float(np.interp(u, s, q[:, 1])))


def lift_of(hook_y):
    """Pawl lift from the hook height: 0 = locked (Fig. 1c), 1 = held unlocked (Fig. 1b)."""
    return (P1[1] - hook_y) / (P1[1] - P3[1])


def _surface(img):
    a = np.asarray(img.convert('RGBA')).astype(np.float32)
    al = a[..., 3:4] / 255.0
    bgra = np.dstack([a[..., 2:3] * al, a[..., 1:2] * al, a[..., 0:1] * al, a[..., 3:4]]).round().astype(np.uint8)
    bgra = np.ascontiguousarray(bgra)
    h, w = bgra.shape[:2]
    return cairo.ImageSurface.create_for_data(bytearray(bgra.tobytes()), cairo.FORMAT_ARGB32, w, h, w * 4)


_L = {}
_GEOM = {}
_W = int(round((REG[2] - REG[0]) * K))
_H = int(round((REG[3] - REG[1]) * K))


def _load():
    if _L:
        return
    box = tuple(int(round(v * K)) for v in (REG[0], REG[1], REG[2], REG[3]))
    for n in ('slot', 'topbar', 'pawl', 'head', 'ratchet', 'track', 'fsa', 'fe', 'up', 'down', 'labels', 'pawlln', 'yellow'):
        im = Image.open(os.path.join(LAYER_DIR, n + '.png')).crop(box)
        if n == 'down':                                    # Fig. 1(c) arrow, moved into the Fig. 1(b) frame
            full = Image.open(os.path.join(LAYER_DIR, n + '.png'))
            dx, dy = -247.2, 0.6
            im = full.crop(tuple(int(round(v * K)) for v in (REG[0] - dx, REG[1] - dy, REG[2] - dx, REG[3] - dy)))
        _L[n] = _surface(im)
    S = Slide(SLIDE_XML)
    _GEOM['spring'] = [p[1] for p in S.prims('491')]       # return spring, Fig. 1(b)
    _GEOM['spring_w'] = S.prims('491')[0][2]
    _GEOM['sma'] = [p[1] for p in S.prims('523')] + [p[1] for p in S.prims('524')]
    _GEOM['sma_w'] = S.prims('523')[0][2]
    hk = S.prims('508')
    _GEOM['hook_w'] = hk[0][2]
    _GEOM['hook_r'] = hk[1][3]
    (bx, by), = hk[1][1]
    (tx, ty), = hk[2][1]
    _GEOM['hook_len'] = math.hypot(bx - tx, by - ty)
    ys = [y for seg in _GEOM['spring'] for _, y in seg]
    _GEOM['spring_y'] = (min(ys), max(ys))
    ys = [y for seg in _GEOM['sma'] for _, y in seg]
    _GEOM['sma_y'] = (min(ys), max(ys))
    # ratchet tooth period (px) from the render
    a = np.asarray(Image.open(os.path.join(LAYER_DIR, 'ratchet.png')))[..., 3].astype(float)
    seg = a[int(390 * K):int(398 * K), int(170 * K):int(384 * K)].mean(axis=0)
    seg -= seg.mean()
    ac = np.correlate(seg, seg, 'full')[len(seg) - 1:]
    lag = int(np.argmax(ac[20:120]) + 20)
    y0, y1, y2 = ac[lag - 1], ac[lag], ac[lag + 1]
    _GEOM['period'] = lag + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)


def _px(x, y):
    return ((x - REG[0]) * K, (y - REG[1]) * K)


def _paint(ctx, name, dx=0.0, dy=0.0, alpha=1.0, clip=None):
    if alpha <= 0.003:
        return
    ctx.save()
    if clip is not None:
        x0, y0, x1, y1 = clip
        ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
        ctx.clip()
    ctx.set_source_surface(_L[name], dx * K, dy * K)
    ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def _lines(ctx, segs, width, rgb, ymap):
    ctx.save()
    ctx.set_source_rgb(*[c / 255 for c in rgb])
    ctx.set_line_width(width * K)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    for (x0, y0), (x1, y1) in segs:
        ctx.move_to(*_px(x0, ymap(y0)))
        ctx.line_to(*_px(x1, ymap(y1)))
        ctx.stroke()
    ctx.restore()


def _arrow(ctx, x0, x1, y, rgb, both=False, w=1.9, head=4.2):
    ctx.save()
    ctx.set_source_rgb(*[c / 255 for c in rgb])
    ctx.set_line_width(w * K)
    d = 1 if x1 > x0 else -1
    xa = x0 + (d * head * 0.9 if both else 0)
    ctx.move_to(*_px(xa, y)); ctx.line_to(*_px(x1 - d * head * 0.9, y)); ctx.stroke()
    for xe, dd in ([(x1, d)] + ([(x0, -d)] if both else [])):
        ctx.move_to(*_px(xe, y)); ctx.line_to(*_px(xe - dd * head * 1.5, y - head)); ctx.line_to(*_px(xe - dd * head * 1.5, y + head))
        ctx.close_path(); ctx.fill()
    ctx.restore()


def draw(lift, heat, slide, hook_xy, fonts, up=1.0, free=0.0, blocked=0.0):
    """One frame of the switch (450x400 RGB).

    lift    : pawl lift, 0 = locked (Fig. 1c), 1 = held unlocked (Fig. 1b), >1 over-travel
    heat    : 0..1 switching-SMA temperature (black -> red coils, F_SA shown)
    slide   : ratchet-line travel in teeth (moves only while unlocked)
    hook_xy : hook top on the track, figure units (from track_point)
    up      : 1 shows the figure's red "up" arrow, 0 its "down" arrow
    """
    _load()
    f_lab = fonts[0]
    off = (1.0 - lift) * DELTA                               # pawl displacement from Fig. 1(b), +down
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, _W, _H)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(1, 1, 1); ctx.paint()
    ctx.set_source_surface(_L['slot'], 0, 0); ctx.paint()
    _paint(ctx, 'topbar')
    _paint(ctx, 'pawl', dy=off)
    # return spring: top on the head, bottom on the pawl (scaled along its axis, constant line width)
    y_t, y_b = _GEOM['spring_y']
    fs = (y_b + off - y_t) / (y_b - y_t)
    _lines(ctx, _GEOM['spring'], _GEOM['spring_w'], (89, 89, 89), lambda y: y_t + (y - y_t) * fs)
    _paint(ctx, 'head')
    # ratchet line: periodic, slides by whole teeth
    P = _GEOM['period'] / K
    s = (slide % 1.0) * P
    clip_l, clip_r = 168.0, 385.8
    cy0, cy1 = 385.0, 410.0
    xs = round(_px(clip_l + s, 0)[0])                        # seam on a whole pixel: no hairline gap
    _paint(ctx, 'ratchet', dx=s, clip=(xs, _px(0, cy0)[1], _px(clip_r, 0)[0], _px(0, cy1)[1]))
    if s > 0:
        _paint(ctx, 'ratchet', dx=s - P, clip=(round(_px(clip_l, 0)[0]), _px(0, cy0)[1], xs, _px(0, cy1)[1]))
    _paint(ctx, 'track')
    _paint(ctx, 'fsa', alpha=float(np.clip(heat * 1.6, 0, 1)))
    _paint(ctx, 'fe', dy=off)
    _paint(ctx, 'up', alpha=float(np.clip(2 * up - 1, 0, 1)))          # one arrow at a time
    _paint(ctx, 'down', alpha=float(np.clip(1 - 2 * up, 0, 1)))
    # hook: rigid wire, top rides in the track, bottom slides on the pawl axis
    tx, ty = hook_xy
    L = _GEOM['hook_len']
    bx = HOOK_BOTTOM_X
    by = ty + math.sqrt(max(L * L - (bx - tx) ** 2, 1.0))
    ctx.save()
    ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(_GEOM['hook_w'] * K)
    ctx.move_to(*_px(bx, by)); ctx.line_to(*_px(tx, ty)); ctx.stroke()
    r = _GEOM['hook_r']
    for cx, cy in ((bx, by), (tx, ty)):
        ctx.new_sub_path(); ctx.arc(*_px(cx, cy), r * K, 0, 2 * math.pi)
        ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
        ctx.set_source_rgb(0, 0, 0); ctx.stroke()
    ctx.restore()
    _paint(ctx, 'labels')
    _paint(ctx, 'pawlln', dy=off)
    # switching SMA coils: top on the head ears, bottom on the pawl ears; colour = temperature
    y_t, y_b = _GEOM['sma_y']
    fs = (y_b + off - y_t) / (y_b - y_t)
    col = tuple(int(round(c * heat)) for c in RED)
    _lines(ctx, _GEOM['sma'], _GEOM['sma_w'], col, lambda y: y_t + (y - y_t) * fs)
    _paint(ctx, 'yellow')
    # ratchet-line freedom hints
    if free > 0.02:
        ctx.push_group()
        _arrow(ctx, 318.0, 384.0, 416.5, GREEN, both=True)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(min(1.0, free))
    if blocked > 0.02:
        ctx.push_group()
        _arrow(ctx, 318.0, 384.0, 416.5, RED)
        ctx.set_source_rgb(*[c / 255 for c in RED]); ctx.set_line_width(2.2 * K)
        cx, cy, h = 351.0, 416.5, 4.6
        ctx.move_to(*_px(cx - h, cy - h)); ctx.line_to(*_px(cx + h, cy + h)); ctx.stroke()
        ctx.move_to(*_px(cx - h, cy + h)); ctx.line_to(*_px(cx + h, cy - h)); ctx.stroke()
        ctx.pop_group_to_source(); ctx.paint_with_alpha(min(1.0, blocked))
    surf.flush()
    buf = np.ndarray((_H, _W, 4), np.uint8, surf.get_data())
    rgb = Image.fromarray(buf[..., [2, 1, 0]].copy())
    fig = rgb.resize((int(round(_W / 2)), int(round(_H / 2))), Image.LANCZOS)
    out = Image.new('RGB', (OUT_W, OUT_H), 'white')
    ox = (OUT_W - fig.width) // 2
    out.paste(fig, (ox, (OUT_H - fig.height) // 2))
    g = ImageDraw.Draw(out)
    tx_ = lambda x: ox + (x - REG[0]) * K / 2
    ty_ = lambda y: (OUT_H - fig.height) // 2 + (y - REG[1]) * K / 2
    if free > 0.02:
        a = min(1.0, free)
        c = tuple(int(255 - (255 - v) * a) for v in GREEN)
        g.text((tx_(351), ty_(424.5)), 'free', font=f_lab, fill=c, anchor='mt')
    if blocked > 0.02:
        a = min(1.0, blocked)
        c = tuple(int(255 - (255 - v) * a) for v in RED)
        g.text((tx_(351), ty_(424.5)), 'blocked', font=f_lab, fill=c, anchor='mt')
    return out
