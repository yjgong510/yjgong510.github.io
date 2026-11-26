"""Where the build scripts look for inputs. Override with environment variables on another machine.

PHD_ROOT       the 00.Phd folder           (Windows PC default: H:/00.Phd ; cloud session: /mnt/user-data/uploads/00.Phd)
HOMEPAGE_WORK  intermediate data folder    (Windows PC default: H:/00.Phd/homepage_handoff/work ; cloud session: /tmp)
FONT_DIR       folder holding arial.ttf and arialbd.ttf (Windows default: C:/Windows/Fonts)
"""
import os

_WIN = os.name == 'nt'
PHD = os.environ.get('PHD_ROOT', 'H:/00.Phd' if _WIN else '/mnt/user-data/uploads/00.Phd').rstrip('/\\')
WORK = os.environ.get('HOMEPAGE_WORK', 'H:/00.Phd/homepage_handoff/work' if _WIN else '/tmp').rstrip('/\\')
FONT_DIR = os.environ.get('FONT_DIR', 'C:/Windows/Fonts' if _WIN else '/home/claude/work/fonts').rstrip('/\\')
