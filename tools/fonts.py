"""Video text font: Arial when the files are available, otherwise the metric-compatible Liberation Sans."""
import os
from PIL import ImageFont
from paths import FONT_DIR
_D = FONT_DIR + '/'
_L = '/usr/share/fonts/truetype/liberation/'
REG = _D + 'arial.ttf' if os.path.exists(_D + 'arial.ttf') else _L + 'LiberationSans-Regular.ttf'
BOLD = _D + 'arialbd.ttf' if os.path.exists(_D + 'arialbd.ttf') else _L + 'LiberationSans-Bold.ttf'
def font(name_or_bold, size):
    bold = name_or_bold if isinstance(name_or_bold, bool) else ('Bold' in name_or_bold)
    return ImageFont.truetype(BOLD if bold else REG, size)
