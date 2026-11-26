"""Exact geometry of line-art groups in RA-L Fig. 1 (springs, SMA coils, hook) from the PowerPoint XML.

Coordinates are slide units (slide width = 800). Group transforms (child offset/extent,
flips, rotation) are applied the way PowerPoint does, so the primitives line up with
the LibreOffice renders of the same slide.
"""
import math
from lxml import etree

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}
EMU_PER_UNIT = 12192000 / 800


class Slide:
    def __init__(self, slide_xml):
        self.root = etree.parse(slide_xml).getroot()

    def el(self, sid):
        r = self.root.xpath(f'.//*[(p:nvGrpSpPr|p:nvCxnSpPr|p:nvSpPr)/p:cNvPr/@id="{sid}"]', namespaces=NS)
        return r[0]

    @staticmethod
    def _xfrm(el):
        tag = etree.QName(el).localname
        xf = el.find('p:grpSpPr/a:xfrm', NS) if tag == 'grpSp' else el.find('p:spPr/a:xfrm', NS)
        g = lambda n, a: float(xf.find(n, NS).get(a)) / EMU_PER_UNIT
        d = dict(x=g('a:off', 'x'), y=g('a:off', 'y'), cx=g('a:ext', 'cx'), cy=g('a:ext', 'cy'),
                 rot=float(xf.get('rot', 0)) / 60000.0, fh=xf.get('flipH') == '1', fv=xf.get('flipV') == '1')
        if tag == 'grpSp':
            d.update(chx=g('a:chOff', 'x'), chy=g('a:chOff', 'y'), chcx=g('a:chExt', 'cx'), chcy=g('a:chExt', 'cy'))
        return d

    @staticmethod
    def _flip_rot(p, d):
        cx, cy = d['x'] + d['cx'] / 2, d['y'] + d['cy'] / 2
        x, y = p
        if d['fh']: x = 2 * cx - x
        if d['fv']: y = 2 * cy - y
        if d['rot']:
            a = math.radians(d['rot']); dx, dy = x - cx, y - cy
            x, y = cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)
        return (x, y)

    def _to_slide(self, el, pts):
        """Map points given in el's parent coordinates up to slide coordinates."""
        par = el.getparent()
        while etree.QName(par).localname == 'grpSp':
            d = self._xfrm(par)
            sx = d['cx'] / d['chcx'] if d['chcx'] else 1.0
            sy = d['cy'] / d['chcy'] if d['chcy'] else 1.0
            pts = [self._flip_rot((d['x'] + (x - d['chx']) * sx, d['y'] + (y - d['chy']) * sy), d) for x, y in pts]
            par = par.getparent()
        return pts

    def prims(self, sid):
        """Lines and ellipses of a shape or group, in slide units."""
        out = []
        el = self.el(sid)
        todo = [el]
        while todo:
            e = todo.pop(0)
            tag = etree.QName(e).localname
            if tag == 'grpSp':
                todo += [c for c in e if etree.QName(c).localname in ('grpSp', 'cxnSp', 'sp')]
                continue
            d = self._xfrm(e)
            ln = e.find('p:spPr/a:ln', NS)
            w = float(ln.get('w', 9525)) / EMU_PER_UNIT if ln is not None else 0.0
            geom = e.find('p:spPr/a:prstGeom', NS).get('prst')
            if geom == 'line' or tag == 'cxnSp':
                p0, p1 = (d['x'], d['y']), (d['x'] + d['cx'], d['y'] + d['cy'])
                p0, p1 = self._flip_rot(p0, d), self._flip_rot(p1, d)
                out.append(('line', self._to_slide(e, [p0, p1]), w))
            elif geom == 'ellipse':
                c = (d['x'] + d['cx'] / 2, d['y'] + d['cy'] / 2)
                edge = (d['x'] + d['cx'], d['y'] + d['cy'] / 2)
                c2, e2 = self._to_slide(e, [c, edge])
                r = math.hypot(e2[0] - c2[0], e2[1] - c2[1])
                out.append(('ellipse', [c2], w, r))
        return out
