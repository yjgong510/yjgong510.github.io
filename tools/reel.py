"""Helpers for the project highlight reels (960x720, 4:3).

Footage is only cropped and scaled proportionally, never stretched.
Frames are streamed straight into ffmpeg so long reels do not sit in memory.
"""
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 960, 720, 30
from fonts import font as fnt
F_PILL = fnt('DejaVuSans-Bold.ttf', 21)
F_CAP = fnt('DejaVuSans-Bold.ttf', 23)
F_HEAD = fnt('DejaVuSans-Bold.ttf', 25)
F_BODY = fnt('DejaVuSans.ttf', 18)
F_BODYB = fnt('DejaVuSans-Bold.ttf', 18)
F_TAG = fnt('DejaVuSans-Bold.ttf', 20)
INK, GREY, BLUE = (25, 25, 25), (105, 105, 105), (37, 99, 235)


def frames(path, ss, dur, vf, size, speed=1.0):
    """Yield RGB frames of a footage segment: dur seconds of source starting at ss, played at speed."""
    cw, ch = size
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(ss), '-t', str(dur), '-i', path, '-an',
           '-vf', f'setpts=PTS/{speed},{vf},scale={cw}:{ch}:flags=lanczos,fps={FPS}',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = cw * ch * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield Image.frombuffer('RGB', (cw, ch), b, 'raw', 'RGB', 0, 1).copy()
    p.wait()


def wrap(g, text, font, width):
    out, line = [], ''
    for w in text.split():
        t = (line + ' ' + w).strip()
        if g.textlength(t, font=font) <= width:
            line = t
        else:
            out.append(line); line = w
    if line:
        out.append(line)
    return out


def fit(img, bw, bh):
    s = min(bw / img.width, bh / img.height)
    return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)


def pill(im, txt, xy=(14, 14)):
    g = ImageDraw.Draw(im)
    w = g.textlength(txt, font=F_PILL) + 24
    x, y = xy
    g.rounded_rectangle((x, y, x + w, y + 36), radius=9, fill=(0, 0, 0))
    g.text((x + 12, y + 18), txt, font=F_PILL, fill='white', anchor='lm')


def tag(im, txt, x, y):
    """Small speed tag, bottom-left anchored at (x, y)."""
    g = ImageDraw.Draw(im)
    w = g.textlength(txt, font=F_TAG) + 18
    g.rounded_rectangle((x, y - 32, x + w, y), radius=7, fill=(0, 0, 0))
    g.text((x + 9, y - 16), txt, font=F_TAG, fill='white', anchor='lm')


def caption_band(im, txt):
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rectangle((0, H - 62, W, H), fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB')
    ImageDraw.Draw(im).text((W // 2, H - 31), txt, font=F_CAP, fill='white', anchor='mm')
    return im


def side_panel(x0, heading, fig=None, fig_h=0, bullets=(), y_after_fig=None, gap=14):
    """Static right-hand panel (white). Returns (image, layout) where layout gives the y of each block."""
    pw = W - x0
    im = Image.new('RGB', (pw, H), 'white')
    g = ImageDraw.Draw(im)
    tw = pw - 48
    y = 34
    for ln in wrap(g, heading, F_HEAD, tw):
        g.text((24, y), ln, font=F_HEAD, fill=INK); y += 33
    g.line((24, y + 6, 84, y + 6), fill=BLUE, width=4)
    y += 26
    lay = {'fig_y': y}
    if fig is not None:
        f = fit(fig, tw, fig_h)
        im.paste(f, (24 + (tw - f.width) // 2, y)); y += f.height + 22
    elif fig_h:
        y += fig_h + 22
    if y_after_fig is not None:
        y = y_after_fig
    lay['text_y'] = y
    for b in bullets:
        lines = wrap(g, b, F_BODY, tw - 20)
        g.text((24, y), '•', font=F_BODY, fill=BLUE)
        for ln in lines:
            g.text((44, y), ln, font=F_BODY, fill=INK); y += 25
        y += gap
    lay['end_y'] = y
    return im, lay


class Writer:
    """Streams frames to ffmpeg; consecutive scenes are joined with a crossfade of xf seconds."""
    def __init__(self, out, xf=0.4, crf=23):
        self.xf = int(xf * FPS)
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf),
                                   '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        self.pending = []   # last frames of the current scene, held back for the next crossfade
        self.n = 0

    def _put(self, im):
        self.p.stdin.write(im.tobytes()); self.n += 1

    def scene(self, gen, on_frame=None):
        tail, self.pending = self.pending, []
        for i, im in enumerate(gen):
            if on_frame is not None:
                on_frame(i, im)
            if i < len(tail):
                self._put(Image.blend(tail[i], im, (i + 1) / (len(tail) + 1)))
                continue
            self.pending.append(im)
            if len(self.pending) > self.xf:
                self._put(self.pending.pop(0))

    def close(self):
        for im in self.pending:
            self._put(im)
        self.p.stdin.close(); self.p.wait()
        return round(self.n / FPS, 1)


class LoopWriter:
    """Streams a hover loop (640x480 by default, no audio) to ffmpeg. The first xf frames are held back and the last xf
    frames are crossfaded into them, so the loop restarts without a jump (output = input frames - xf)."""
    def __init__(self, out, size=(640, 480), xf=0.4, crf=24):
        self.xf = int(round(xf * FPS))
        self.head, self.tail, self.n = [], [], 0
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size[0]}x{size[1]}',
                                   '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(crf),
                                   '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)

    def _put(self, im):
        self.p.stdin.write(im.tobytes()); self.n += 1

    def put(self, im):
        if len(self.head) < self.xf:
            self.head.append(im); return
        self.tail.append(im)
        if len(self.tail) > self.xf:
            self._put(self.tail.pop(0))

    def close(self):
        for q, (a, b) in enumerate(zip(self.tail, self.head)):
            self._put(Image.blend(a, b, (q + 1) / (len(self.head) + 1)))
        self.p.stdin.close(); self.p.wait()
        return round(self.n / FPS, 2)
