"""Hover loops (640x480) for the co-author papers, cut from each paper's published supplementary video.
Panels are cropped and scaled proportionally only; source speed labels and captions are cropped out.
The loop seam is crossfaded (reel.LoopWriter). A panel's start can be a list of contiguous (start, seconds, speed)
pieces, so long holds in the source play fast while the motion stays near real time.
Usage: python3 supp_hovers.py OUTDIR [name ...] [--preview]
"""
import sys, os
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import frames, LoopWriter
from fonts import font
F_LAB = font(True, 28)

S = PHD + '/00.CV_research_summary/공영진_paper/'
BIPAM = S + '1-s2.0-S0957415823001551-mmc1.mp4'            # Mechatronics 2024, mmc1
FISC = S + 'supp1-3511428.mp4'                               # RA-L 2025 (LRA.2024.3511428)
FABRIC = S + 'sj-mp4-1-srb-10.1089_soro.2023.0171.mp4'       # Soft Robotics 2024
HYBRID = S + 'supp1-3150875.mp4'                             # RA-L 2022 (LRA.2022.3150875)
BIONIC = WORK + '/supp/zip/YangSupplementaryVideo.mp4'          # Soft Robotics 2023, sj-zip-1 (soro.2021.0058)


def crop(w, h, x, y):
    return f'crop={w}:{h}:{x}:{y}'


# name: list of panels (source, start, source seconds, crop, (slot w, slot h), speed, slot x[, label])
ITEMS = {
    # CoAM slide: animated schematic and the joint lifting 2 kg to 117 deg (header bar cropped off)
    'bipam': [(BIPAM, 55.5, 30.5, crop(828, 621, 236, 78), (640, 480), 3.0, 0)],
    # finger-suction combined grasp: descend, suction contact (the video's zoomed-in hold, played fast), lift by suction,
    # hold (fast), the fingers close around the box, hold (fast)
    'fisc': [(FISC, [(88.0, 2.2, 1.5), (90.2, 5.6, 10.0), (95.8, 2.5, 1.5), (98.3, 6.4, 8.0), (104.7, 2.0, 1.0), (106.7, 2.3, 4.0)],
              None, crop(440, 330, 420, 140), (640, 480), None, 0)],
    # left: lifting 2 kg on the bench (lower half of the muscle and the weight); right: biceps-flexion assist
    'fabric': [(FABRIC, 69.0, 28.0, crop(500, 752, 711, 310), (319, 480), 2.8, 0),
               (FABRIC, 101.5, 11.5, crop(608, 915, 656, 165), (319, 480), 1.15, 321)],
    # left: elbow step-angle control; right: 3-DOF hand (top labels cropped off)
    'hybrid': [(HYBRID, 61.5, 11.5, crop(270, 406, 576, 66), (319, 480), 1.0, 0),
               (HYBRID, 61.5, 11.5, crop(262, 394, 285, 80), (319, 480), 1.0, 321)],
    # the whole arm (elbow 20 -> 100 deg) beside the index-finger hand panel; starts after the title fade
    'bionic': [(BIONIC, 33.5, 7.5, crop(684, 774, 1236, 194), (424, 480), 1.0, 0, 'Elbow 20°–100°'),
               (BIONIC, 33.5, 7.5, crop(380, 852, 412, 50), (214, 480), 1.0, 426, 'Hand')],
}


def label(im, txt, x, w):
    g = ImageDraw.Draw(im)
    tw = g.textlength(txt, font=F_LAB)
    g.rounded_rectangle((x + 10, 480 - 56, x + 10 + tw + 24, 480 - 12), radius=10, fill=(20, 20, 20))
    g.text((x + 22, 480 - 34), txt, font=F_LAB, fill='white', anchor='lm')


def compose(clips, panels, i):
    im = Image.new('RGB', (640, 480), 'white')
    for c, p in zip(clips, panels):
        im.paste(c[min(i, len(c) - 1)], (p[6], 0))
    for p in panels:
        if len(p) > 7:
            label(im, p[7], p[6], p[4][0])
    return im


def panel_frames(p):
    src, start, dur, vf, size, speed = p[:6]
    pieces = start if isinstance(start, list) else [(start, dur, speed)]
    out = []
    for s0, d0, sp in pieces:
        out += list(frames(src, s0, d0, vf, size, sp))
    return out


def render(name, out, preview=False):
    panels = ITEMS[name]
    clips = [panel_frames(p) for p in panels]
    n = max(len(c) for c in clips)
    if preview:
        sheet = Image.new('RGB', (640 * 3 + 8, 480), 'white')
        for j, f in enumerate((0.1, 0.5, 0.9)):
            sheet.paste(compose(clips, panels, int(n * f)), (j * 644, 0))
        sheet.save(out.replace('.mp4', '_preview.jpg'), quality=85)
        return n / 30
    w = LoopWriter(out, crf=25)
    for i in range(n):
        w.put(compose(clips, panels, i))
    return w.close()


if __name__ == '__main__':
    outdir = sys.argv[1]
    names = [a for a in sys.argv[2:] if not a.startswith('--')] or list(ITEMS)
    for nm in names:
        print(nm, render(nm, os.path.join(outdir, nm + '.mp4'), '--preview' in sys.argv))
