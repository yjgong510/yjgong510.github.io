"""BRL Phase 1 highlight reel (960x720) and thumbnail loop (640x480).

Facts come from the Phase 1 final report (2023, 제출용 v2) and its figures.
Usage: python3 brl1_video.py OUT_DIR
"""
import os
import sys, subprocess
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK
from reel import *

OUT = sys.argv[1]
BRL = PHD + '/01.Project/BRL/'
COOP = WORK + '/brl/pp/yj/ppt/media/media3.mp4'                      # 1440x2560
WR = BRL + '02.3차년도/video/'                                       # AA / FE / SP, 1920x1080 pillarboxed
KG50 = BRL + 'BRL영상모음/2.1.4 상완부 골격 50kg Test (1).mp4'
CTRL = BRL + 'BRL영상모음/2.1.6 지능제어 알고리즘.mp4'
DUMB = BRL + '03.3차년도 후속과제 신청 대비/09.발표평가/[SHANA]1.mp4'   # 1080x1920
WATER = BRL + '03.3차년도 후속과제 신청 대비/09.발표평가/[SHANA]2.mp4'  # 1066x1576
PW = 540
F_SMALL = fnt('Regular', 15)
fig_coop = Image.open(WORK + '/brl/p1im/q-003.png').convert('RGB').crop((0, 0, 485, 328))
fig_wrist = Image.open(WORK + '/brl/p1im/q-008.png').convert('RGB')


def bottom_text(im, txt):
    g = ImageDraw.Draw(im); f = F_CAP
    while g.textlength(txt, font=f) > W - 40:
        f = fnt('Bold', f.size - 1)
    g.text((W // 2, H - 40), txt, font=f, fill='white', anchor='mm')


# ---- S1: cooperative antagonistic joint ----
p1, _ = side_panel(PW, 'Cooperative antagonistic joint', fig_coop, 260, [
    'One bidirectional actuator turns the joint both ways',
    'A second actuator on the same pulley adds torque instead of fighting it',
    'With 2 kg at the tip: 35° with −50 kPa on the upper actuator, 117° with +60 kPa added below'])
def s1():
    for fr in frames(COOP, 4, 24, 'crop=1440:1920:0:0', (PW, H), 3):
        im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0)); im.paste(p1, (PW, 0))
        tag(im, '3×', 14, H - 14); yield im

# ---- S2: 3-DOF forearm (FE / AdAb / SP) ----
MOTIONS = [('FE', 'Flexion / extension', '120°', 0), ('AA', 'Adduction / abduction', '83°', 2), ('SP', 'Supination / pronation', '290°', 0)]
def wrist_panel(active):
    im, lay = side_panel(PW, '3-DOF forearm from three linear actuators', fig_wrist, 130, [])
    g = ImageDraw.Draw(im); y = lay['text_y'] + 4
    for k, name, rng, _ in MOTIONS:
        on = k == active
        if on:
            g.rounded_rectangle((16, y - 8, (W - PW) - 16, y + 30), radius=8, fill=(232, 240, 254))
        g.text((28, y), name, font=F_BODYB if on else F_BODY, fill=BLUE if on else GREY)
        g.text(((W - PW) - 28, y), rng, font=F_BODYB if on else F_BODY, fill=BLUE if on else GREY, anchor='ra')
        y += 46
    y += 14
    for ln in wrap(g, 'Two parallel actuators on a linkage give flexion and adduction; a tendon–pulley turns the third into supination.', F_BODY, (W - PW) - 48):
        g.text((24, y), ln, font=F_BODY, fill=INK); y += 25
    return im
def s2():
    for k, name, rng, t0 in MOTIONS:
        pan = wrist_panel(k)
        for fr in frames(WR + k + '.mp4', t0, 12, 'crop=608:810:656:120', (PW, H), 4):
            im = Image.new('RGB', (W, H), 'white'); im.paste(fr, (0, 0)); im.paste(pan, (PW, 0))
            tag(im, '4×', 14, H - 14); yield im

# ---- S3: 50 kg upper arm, two camera views ----
def s3():
    A = frames(KG50, 5.6, 12, 'crop=390:676:166:0', (369, 640), 1.5)
    B = frames(KG50, 5.6, 12, 'crop=346:676:750:0', (328, 640), 1.5)
    for fa, fb in zip(A, B):
        im = Image.new('RGB', (W, H), 'black'); im.paste(fa, (123, 0)); im.paste(fb, (123 + 369 + 16, 0))
        pill(im, 'Upper arm lifts 50 kg · 1.5×')
        bottom_text(im, 'Two hyper-vacuum actuators in series lift 50 kg to 62°')
        yield im

# ---- S4: positive / negative pressure feedback control (elbow) ----
EPW = 404
p4, lay4 = side_panel(EPW, 'Multi-valve positive/negative pressure control', None, 317, [
    'Regulators set the compressor (positive) and vacuum pressures; a directional valve routes them to the chambers',
    'A rotary encoder closes the loop on the elbow angle',
    'This multi-valve pressure system later carried the joint-level MPC of my T-MECH paper'])
def s4():
    V = frames(CTRL, 20, 36, 'crop=404:720:100:0', (EPW, H), 4)
    G = frames(CTRL, 20, 36, 'crop=514:290:680:220', (508, 287), 4)
    for fv, fg in zip(V, G):
        im = Image.new('RGB', (W, H), 'white'); im.paste(fv, (0, 0)); im.paste(p4, (EPW, 0))
        im.paste(fg, (EPW + 24, lay4['fig_y']))
        g = ImageDraw.Draw(im)
        g.text((EPW + 24, lay4['fig_y'] + 293), 'Elbow angle (\u00b0): setpoint (blue) and encoder reading (red);', font=F_SMALL, fill=GREY)
        g.text((EPW + 24, lay4['fig_y'] + 312), 'x-axis: LabVIEW sample count', font=F_SMALL, fill=GREY)
        tag(im, '4×', 14, H - 14); yield im

# ---- S5: integrated 3-DOF soft arm ----
def pair(w, h, n=None):
    A = frames(DUMB, 0, 16.6, 'crop=1080:1620:0:0', (w, h), 2)
    B = frames(WATER, 0.5, 16.6, 'crop=1050:1575:8:0', (w, h), 2)
    return zip(A, B)
def s5(grab):
    for i, (fa, fb) in enumerate(pair(427, 640)):
        im = Image.new('RGB', (W, H), 'black'); im.paste(fa, (53, 0)); im.paste(fb, (480, 0))
        pill(im, 'Integrated 3-DOF soft arm · 2×')
        bottom_text(im, 'Handing over a dumbbell (left), pouring water with the skin cover on (right)')
        yield im

w = Writer(OUT + '/brl1_highlights.mp4', crf=24)
for sc in (s1(), s2(), s3(), s4(), s5(None)):
    w.scene(sc)
print('reel seconds', w.close())

# ---- thumbnail loop: both demos side by side, plain footage ----
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                        OUT + '/brl1.mp4'], stdin=subprocess.PIPE)
for fa, fb in pair(320, 480):
    im = Image.new('RGB', (640, 480)); im.paste(fa, (0, 0)); im.paste(fb, (320, 0)); enc.stdin.write(im.tobytes())
enc.stdin.close(); enc.wait()
a = next(frames(DUMB, 6.5, 0.2, 'crop=1080:1620:0:0', (400, 600)))
b = next(frames(WATER, 10.5, 0.2, 'crop=1050:1575:8:0', (400, 600)))
st = Image.new('RGB', (800, 600)); st.paste(a, (0, 0)); st.paste(b, (400, 0)); st.save(OUT + '/brl1.jpg', quality=88)
