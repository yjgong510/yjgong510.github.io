"""BRL Phase 2 highlight reel (960x720) and thumbnail loop (640x480).

Facts come from the BRL final report (공개용 v5) and the research-summary slides.
The avoidance shots carry a live top view of the balloon skin sensor (brl2_tacts.py): the logged contact angle, the
pressed zone and the direction the arm moves, synced to the logged run; the reel adds the measured shoulder angles.
The hover strings three shots together (no speed labels): touching the balloon skin moves the arm away, the pouring
motion, and a hug inside the inflatable body.
Usage: python3 brl2_video.py OUT_DIR [--hover-only]
"""
import os
import sys, subprocess
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import *
from brl2_tacts import Run, AvoidPanel, Inset, log_time

OUT = sys.argv[1]
M = PHD + '/05.연구/00.Multi DoF joint/01.Movie/'
KG7 = M + '240218_7kg/7kg_80kpa_q1.mp4'
AVOID = M + 'Avoidance_ToJH/00.Avoidandcewitharm.mp4'
POUR = M + '260406_BRL_last/Water_pour_3_edited.mp4'
DOWN = M + '260406_BRL_last/Put_Down_Water_Bottle_edited.mp4'
HRI = M + '260405_BRL_edited/'
POUR_CROP = 'crop=1160:870:210:100'
PW = 540   # width of the portrait video panel
AV_SS, AV_DUR, AV_SPEED = 0.5, 14.1, 1.5   # reel avoidance shot: zones 3, 1, 2, 4 each trigger a move

cad = Image.open(WORK + '/brl/shoulder_cad.png').convert('RGB')
RUN = Run()


def split_scene(path, ss, dur, crop, speed, panel, speed_txt):
    for fr in frames(path, ss, dur, crop, (PW, H), speed):
        im = Image.new('RGB', (W, H), 'white')
        im.paste(fr, (0, 0)); im.paste(panel, (PW, 0))
        tag(im, speed_txt, 14, H - 14)
        yield im


def avoid_scene():
    head, lay = side_panel(PW, 'Touch the skin, the arm moves away')
    panel = AvoidPanel(RUN, head, lay['fig_y'], log_time(AV_SS), log_time(AV_SS + AV_DUR))
    for k, fr in enumerate(frames(AVOID, AV_SS, AV_DUR, 'crop=1080:1440:0:120', (PW, H), AV_SPEED)):
        im = Image.new('RGB', (W, H), 'white')
        im.paste(fr, (0, 0)); im.paste(panel.render(log_time(AV_SS + k * AV_SPEED / FPS)), (PW, 0))
        tag(im, f'{AV_SPEED:g}×', 14, H - 14)
        yield im


def full_scene(path, ss, dur, speed, pill_txt, captions):
    n_total = int(dur / speed * FPS)
    for i, fr in enumerate(frames(path, ss, dur, POUR_CROP, (W, H), speed)):
        cap = captions[0][1]
        for frac, txt in captions:
            if i >= frac * n_total:
                cap = txt
        im = caption_band(fr, cap)
        pill(im, pill_txt)
        yield im


def hri_scene():
    """High five, handshake and hug side by side: three uncropped 9:16 panels."""
    PWd, PHd = 320, 569
    clips = [frames(HRI + '01.Highfives.mp4', 0, 8.8, 'null', (PWd, PHd), 1.1),
             frames(HRI + '02.Handshake.mp4', 0, 14.9, 'null', (PWd, PHd), 1.86),
             frames(HRI + '03.Hug_2_1.5x.mp4', 0, 9.2, 'null', (PWd, PHd), 1.15)]
    labels = ['High five', 'Handshake', 'Hug']
    for fa, fb, fc in zip(*clips):
        im = Image.new('RGB', (W, H), 'black')
        for k, fr in enumerate((fa, fb, fc)):
            im.paste(fr, (k * PWd, 58))
            g = ImageDraw.Draw(im)
            g.rounded_rectangle((k * PWd + 10, 58 + PHd - 44, k * PWd + 10 + g.textlength(labels[k], font=F_TAG) + 20, 58 + PHd - 10), radius=7, fill=(0, 0, 0))
            g.text((k * PWd + 20, 58 + PHd - 27), labels[k], font=F_TAG, fill='white', anchor='lm')
        pill(im, 'Physical interaction with an inflatable body')
        g = ImageDraw.Draw(im)
        g.text((W // 2, 58 + PHd + 46), 'Compliant actuators and a soft, air-filled body keep contact safe', font=F_CAP, fill='white', anchor='mm')
        yield im


p1, _ = side_panel(PW, '3-DOF tendon–pulley shoulder', cad, 300, [
    'Differential 2-DOF drive plus a 1-DOF pulley stage, machined in Al7075',
    'Driven by bidirectional linear soft actuators',
    'Holds 7 kg on every shoulder axis (abduction to 40°, the other axes ±40°)',
    'Joint PID control: 0.99°, 0.33°, 3.01° steady-state error'])
if '--hover-only' not in sys.argv:
    w = Writer(OUT + '/brl2_highlights.mp4', crf=24)
    w.scene(split_scene(KG7, 0, 32, 'crop=1080:1440:0:240', 4, p1, '4×'))
    w.scene(avoid_scene())
    still = {}
    w.scene(full_scene(POUR, 1.8, 23.6, 2, '9-DOF dual-arm soft cobot · 2×', [
        (0.0, 'Two 9-DOF soft arms: a 6-DOF arm and a 3-DOF hand on each side'),
        (0.36, 'The arm picks up the bottle and brings it to the cup'),
        (0.68, 'Forearm rotation and flexion tilt the bottle over the cup')]),
        on_frame=lambda i, im: still.setdefault('pour', im) if i == 150 else None)
    w.scene(full_scene(DOWN, 0, 5.33, 1, 'Setting the bottle down · 1×', [
        (0.0, 'Compliant joints absorb the impact, without impedance control')]))
    w.scene(hri_scene())
    print('reel seconds', w.close())

# ---- hover loop (640x480): three shots with large content labels, crossfaded, no speed labels ----
F_HOV = fnt('DejaVuSans-Bold.ttf', 28)


def hover_label(im, txt):
    g = ImageDraw.Draw(im)
    tw = g.textlength(txt, font=F_HOV)
    g.rounded_rectangle((12, 480 - 58, 12 + tw + 28, 480 - 12), radius=10, fill=(20, 20, 20))
    g.text((26, 480 - 35), txt, font=F_HOV, fill='white', anchor='lm')
    return im


SHOTS = [(AVOID, 0.8, 4.8, 'crop=1080:810:0:320', 1.2, 'Touch the skin: the arm moves away'),
         (POUR, 12.0, 13.4, POUR_CROP, 3.0, 'Pouring motion'),
         (HRI + '03.Hug_2_1.5x.mp4', 1.6, 6.0, 'crop=1080:810:0:640', 1.5, 'Hug')]
inset = Inset(RUN)
parts = []
for src, ss, dur, vf, sp, lab in SHOTS:
    part = []
    for k, fr in enumerate(frames(src, ss, dur, vf, (640, 480), sp)):
        if src == AVOID:
            inset.paste(fr, log_time(ss + k * sp / FPS), (640 - 12 - inset.w, 12))
        part.append(hover_label(fr, lab))
    parts.append(part)
parts[1] += [parts[1][-1]] * int(0.6 * FPS)                  # rest on the tilted bottle before the cut
XF = int(0.4 * FPS)
seq = []
for k, part in enumerate(parts):
    seq += part[XF:len(part) - XF]
    nxt = parts[(k + 1) % len(parts)]
    seq += [Image.blend(part[len(part) - XF + q], nxt[q], (q + 1) / (XF + 1)) for q in range(XF)]
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                        OUT + '/brl2.mp4'], stdin=subprocess.PIPE)
for f in seq:
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait()
print('hover seconds', round(len(seq) / FPS, 1))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '12', '-i', POUR, '-frames:v', '1',
                '-vf', f'{POUR_CROP},scale=800:600:flags=lanczos', '-q:v', '3', OUT + '/brl2.jpg'], check=True)
