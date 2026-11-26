"""Cut the RA-L Fig. 1(b)/(c) PowerPoint source into transparent PNG layers.

Each layer keeps only the listed shapes (by PowerPoint shape id) of slide 1 of
Source_Figure.pptx. Every layer is rendered twice by LibreOffice, on a white and on
a black slide background, and the alpha channel is recovered from the difference,
so semi-transparent shapes keep their real transparency.

usage: python3 rls_ppt_layers.py <Source_Figure.pptx> <out_dir> [dpi]
"""
import copy, glob, os, re, shutil, subprocess, sys, zipfile
import numpy as np
from lxml import etree
from PIL import Image
from paths import WORK

SRC, OUT = sys.argv[1], sys.argv[2]
DPI = int(sys.argv[3]) if len(sys.argv) > 3 else 200
NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
# group 16 = Fig. 1(b) Unlocked, group 368 = Fig. 1(c) Locked (shape ids from the slide XML)
LAYERS = {
    'slot':    ['485'],                                  # light-grey pawl guide inside the head
    'topbar':  ['487', '488', '489'],                    # head cross-bar with the SMA anchors
    'pawl':    ['490'],                                  # pawl (unlocked pose in Fig. 1b)
    'pawlln':  ['521', '522'],                           # SMA wires on the pawl ears
    'ghost':   ['486'],                                  # pawl, locked pose (drawn faded in Fig. 1b)
    'spring':  ['491'],
    'head':    ['492', '493', '494', '495', '496'],
    'ratchet': ['497'],
    'track':   ['498'],
    'fsa':     ['499', '500'],
    'fe':      ['501', '502'],
    'up':      ['503'],
    'hook':    ['508'],
    'hookg':   ['507'],
    'sma':     ['523', '524'],
    'labels':  ['509', '510', '511', '512', '513', '515', '516', '517', '518', '519', '520', '278', '282', '292', '291'],
    'yellow':  ['288'],
    'down':    ['391'],                                  # red down arrow of Fig. 1(c)
    'hook_c':  ['387'],                                  # Fig. 1(c) hook, locked pose
    'pawl_c':  ['371'],
    'spring_c': ['377'],
    'sma_c':   ['384', '385'],
    'head_c':  ['378', '379', '380', '381', '382'],
}


def cnv_id(el):
    c = el.find('.//p:cNvPr', NS)
    return c.get('id') if c is not None else None


def prune(tree_el, keep):
    """Remove every shape under tree_el (spTree or grpSp) not in keep; keep groups that hold kept shapes."""
    any_kept = False
    for ch in list(tree_el):
        tag = etree.QName(ch).localname
        if tag in ('nvGrpSpPr', 'grpSpPr', 'extLst'):
            continue
        sid = cnv_id(ch)
        if sid in keep:
            any_kept = True
            continue
        if tag == 'grpSp' and prune(ch, keep):
            any_kept = True
            continue
        tree_el.remove(ch)
    return any_kept


work = WORK + '/rf/layers_build'
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
base = os.path.join(work, 'base')
with zipfile.ZipFile(SRC) as z:
    z.extractall(base)
# keep only slide 1
pres = os.path.join(base, 'ppt/presentation.xml')
s = open(pres, encoding='utf8').read()
s = re.sub(r'<p:sldId id="\d+" r:id="rId(?!2")\d+"/>', '', s)
open(pres, 'w', encoding='utf8').write(s)
for k in range(2, 8):
    for f in (f'ppt/slides/slide{k}.xml', f'ppt/slides/_rels/slide{k}.xml.rels'):
        p = os.path.join(base, f)
        if os.path.exists(p):
            os.remove(p)
rels = os.path.join(base, 'ppt/_rels/presentation.xml.rels')
r = open(rels, encoding='utf8').read()
r = re.sub(r'<Relationship Id="rId\d+" Type="[^"]+/slide" Target="slides/slide[2-7]\.xml"/>', '', r)
open(rels, 'w', encoding='utf8').write(r)
ct = os.path.join(base, '[Content_Types].xml')
c = open(ct, encoding='utf8').read()
c = re.sub(r'<Override PartName="/ppt/slides/slide[2-7]\.xml"[^>]*/>', '', c)
open(ct, 'w', encoding='utf8').write(c)
# drop media no longer referenced (smaller files, faster LibreOffice)
refd = set()
for rf in glob.glob(os.path.join(base, '**/*.rels'), recursive=True, include_hidden=True):
    refd |= {os.path.basename(t) for t in re.findall(r'Target="[^"]*?([^/"]+)"', open(rf, encoding='utf8').read())}
for m in glob.glob(os.path.join(base, 'ppt/media/*')):
    if os.path.basename(m) not in refd:
        os.remove(m)

slide_xml = os.path.join(base, 'ppt/slides/slide1.xml')
orig = etree.parse(slide_xml)
files = []
for name, ids in LAYERS.items():
    for bgname, col in (('w', 'FFFFFF'), ('k', '000000')):
        t = copy.deepcopy(orig)
        root = t.getroot()
        csld = root.find('p:cSld', NS)
        old = csld.find('p:bg', NS)
        if old is not None:
            csld.remove(old)
        bg = etree.fromstring(f'<p:bg xmlns:p="{NS["p"]}" xmlns:a="{NS["a"]}"><p:bgPr><a:solidFill><a:srgbClr val="{col}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>')
        csld.insert(0, bg)
        prune(csld.find('p:spTree', NS), set(ids))
        d = os.path.join(work, f'{name}_{bgname}')
        shutil.copytree(base, d)
        t.write(os.path.join(d, 'ppt/slides/slide1.xml'), xml_declaration=True, encoding='UTF-8', standalone=True)
        out = os.path.join(work, f'{name}_{bgname}.pptx')
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for dp, _, fns in os.walk(d):
                for fn in fns:
                    fp = os.path.join(dp, fn)
                    z.write(fp, os.path.relpath(fp, d))
        shutil.rmtree(d)
        files.append(out)
subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', work] + files,
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
os.makedirs(OUT, exist_ok=True)
for name in LAYERS:
    rgb = {}
    for bgname in 'wk':
        pdf = os.path.join(work, f'{name}_{bgname}.pdf')
        subprocess.run(['pdftoppm', '-r', str(DPI), '-png', '-singlefile', pdf, os.path.join(work, f'{name}_{bgname}')], check=True)
        rgb[bgname] = np.asarray(Image.open(os.path.join(work, f'{name}_{bgname}.png')).convert('RGB')).astype(np.float32)
    w, k = rgb['w'], rgb['k']
    alpha = 1.0 - (w - k).mean(axis=2) / 255.0
    alpha = np.clip(alpha, 0, 1)
    alpha[:2, :] = alpha[-2:, :] = 0; alpha[:, :2] = alpha[:, -2:] = 0      # page-edge antialiasing
    colour = np.where(alpha[..., None] > 1e-3, k / np.maximum(alpha[..., None], 1e-3), 0)
    rgba = np.dstack([np.clip(colour, 0, 255), alpha * 255]).astype(np.uint8)
    Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, f'{name}.png'))
    print(name, rgba.shape, 'opaque px', int((alpha > 0.5).sum()))
