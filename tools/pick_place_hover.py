"""Hover loop (640x480) for the T-MECH entry: the pick-and-place cycle (260503_cycle/cycle_X4.mp4, already 4x), cut
from 0.5 s with the same 4:3 window as the explainer's pick-and-place scene, no text, crossfaded loop seam (8.0 s).
Usage: python3 pick_place_hover.py OUT.mp4
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD
from reel import frames, LoopWriter

CYCLE = PHD + '/05.연구/00.Multi DoF joint/01.Movie/260503_cycle/cycle_X4.mp4'
lw = LoopWriter(sys.argv[1], crf=24)
for fr in frames(CYCLE, 0.5, 8.4, 'crop=1080:810:0:700', (640, 480)):
    lw.put(fr)
print(lw.close())
