"""Hover loop for the dissertation entry (640x480): CTC-SMC and CTC-C-EC runs side by side, 8x."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD
from reel import frames, fnt
import subprocess
OUT = sys.argv[1]
MOV = PHD + '/05.연구/00.Multi DoF joint/01.Movie/260518_CTC_4DOF/'
F = fnt('Bold', 26)
VF = 'crop=960:1440:120:230'                       # 2:3 window on the 1080x1920 footage
a = list(frames(MOV + 'CTC-SMC-noload-4x.mp4', 0, 21.27, VF, (320, 480), speed=2.0))
b = list(frames(MOV + 'CTC-C-Ec-noload-4x.mp4', 0, 14.2, VF, (320, 480), speed=2.0))
n = max(len(a), len(b))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '640x480', '-r', '30', '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '24', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT],
                     stdin=subprocess.PIPE)
for i in range(n):
    im = Image.new('RGB', (640, 480), 'white')
    im.paste(a[min(i, len(a) - 1)], (0, 0)); im.paste(b[min(i, len(b) - 1)], (320, 0))
    g = ImageDraw.Draw(im)
    g.line((320, 0, 320, 480), fill='white', width=3)
    for x, t in ((10, 'CTC-SMC'), (330, 'CTC-C-EC')):
        w = g.textlength(t, font=F) + 22
        g.rounded_rectangle((x, 10, x + w, 50), radius=8, fill=(0, 0, 0))
        g.text((x + 11, 30), t, font=F, fill='white', anchor='lm')
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait()
print(n / 30)
