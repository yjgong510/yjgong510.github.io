"""Rebuild the intermediates that are plain extracts of a .pptx or .zip under PHD_ROOT (see paths.py).

Writes into HOMEPAGE_WORK:
  supp/zip/*                       Soft Robotics 2023 supplementary archive, YangSupplementaryVideo.mp4 (supp_hovers.py, bionic)
  brl/pp/yj/ppt/media/media3.mp4     BRL follow-up proposal presentation, cooperation clip (brl1_video.py)
  ps/pp/ppt/media/image3.png         KRoC 2023 poster, Pneu-SMA concept picture (pneusma_video.py)
  rf/x/ppt/slides/slide1.xml         RA-L 2022 source figure slide (rls_schematic_ppt.py)
Existing files are overwritten. Usage: python unpack_sources.py [name ...]   (names: supp brl ps rf; default all)
"""
import os
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import PHD, WORK

SOURCES = {
    'supp': ('00.CV_research_summary/공영진_paper/sj-zip-1-srb-10.1089_soro.2021.0058.zip', 'supp/zip', lambda n: not n.endswith('/')),
    'brl': ('01.Project/BRL/03.3차년도 후속과제 신청 대비/09.발표평가/00.발표자료/발표자료_소프트 공압 코봇 연구실_영진.pptx',
            'brl/pp/yj', lambda n: n == 'ppt/media/media3.mp4'),
    'ps': ('00.Paperwork/88.KRoC/2023/2023_KRoC_포스터_공영진.pptx', 'ps/pp', lambda n: n == 'ppt/media/image3.png'),
    'rf': ('00.Paperwork/01.RA-L_locking/11.Final_submission/Source_Figure.pptx', 'rf/x', lambda n: n == 'ppt/slides/slide1.xml'),
}

if __name__ == '__main__':
    names = sys.argv[1:] or list(SOURCES)
    for name in names:
        src, dst, keep = SOURCES[name]
        src = os.path.join(PHD, src)
        with zipfile.ZipFile(src) as z:
            members = [m for m in z.namelist() if keep(m)]
            for m in members:
                out = os.path.join(WORK, dst, *m.split('/'))
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with z.open(m) as fi, open(out, 'wb') as fo:
                    fo.write(fi.read())
        print(f'{name}: {len(members)} file(s) -> {os.path.join(WORK, dst)}')
