"""RN INVEST business card: one geometry source -> SVG (RGB), PDF (CMYK), spot-UV mask, render textures."""
import json, os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.basePen import BasePen

FONT = '/home/user/niko/design/v5/site/src/assets/fonts/archivo-latin-wdth-normal.woff2'
W, H, B = 85.0, 55.0, 3.0          # trim size and bleed, mm
M = 6.5                            # safe margin
PT = 25.4 / 72                     # mm per pt
K = 0.5522847498                   # circle approximation

# colour roles: RGB for screen/vector files, CMYK for print
RGB = {'carbon': '#171719', 'ultra': '#4535E8', 'paper': '#F5F4F0', 'white': '#F5F4F0', 'black': '#171719'}
CMYK = {'carbon': (0.50, 0.40, 0.40, 1.00),   # rich black for the flood, 230 % total ink
        'black': (0, 0, 0, 1.00),             # type: pure black
        'ultra': (0.85, 0.80, 0, 0),          # process approximation of #4535E8
        'white': (0, 0, 0, 0), 'paper': (0, 0, 0, 0)}

class Collect(BasePen):
    def __init__(self, gs, a, d, e, f):
        super().__init__(gs); self.t = (a, d, e, f); self.cmds = []
    def _p(self, pt):
        a, d, e, f = self.t
        return (a * pt[0] + e, d * pt[1] + f)
    def _moveTo(self, pt): self.cmds.append(('M', *self._p(pt)))
    def _lineTo(self, pt): self.cmds.append(('L', *self._p(pt)))
    def _curveToOne(self, p1, p2, p3): self.cmds.append(('C', *self._p(p1), *self._p(p2), *self._p(p3)))
    def _closePath(self): self.cmds.append(('Z',))
    def _endPath(self): self.cmds.append(('Z',))

_inst = {}
def inst(wght, wdth):
    k = (wght, wdth)
    if k not in _inst:
        f = instantiateVariableFont(TTFont(FONT), {'wght': wght, 'wdth': wdth})
        _inst[k] = (f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm, f['OS/2'].sCapHeight)
    return _inst[k]

def text(s, x, y, size_pt, wght=400, wdth=100, track=0.0, anchor='start'):
    """Outlined text, baseline at (x, y) in mm. Returns (commands, width_mm)."""
    gs, cmap, upm, _ = inst(wght, wdth)
    sc = size_pt * PT / upm
    adv, glyphs = 0, []
    for ch in s:
        g = cmap[ord(ch)]; glyphs.append((g, adv)); adv += gs[g].width + track * upm
    total = (adv - track * upm) * sc
    x0 = x - (total if anchor == 'end' else total / 2 if anchor == 'middle' else 0)
    cmds = []
    for g, a in glyphs:
        pen = Collect(gs, sc, -sc, x0 + a * sc, y); gs[g].draw(pen); cmds += pen.cmds
    return cmds, total

def rect(x0, y0, x1, y1):
    return [('M', x0, y0), ('L', x1, y0), ('L', x1, y1), ('L', x0, y1), ('Z',)]

def monogram(x, y, h, ts, td, Wc, gap=6.0, bowl=0.56, tb=None):
    """RN monogram, top-left at (x, y), height h mm. Units of the construction are 100 high."""
    tb = td if tb is None else tb
    s = h / 100.0
    def P(px, py): return (x + px * s, y + py * s)
    s1R = ts; s2L = ts + Wc; s2R = s2L + ts; s3L = s2R + Wc; s3R = s3L + ts
    out = []
    for a, b in ((0, s1R), (s2L, s2R), (s3L, s3R)):
        out += rect(*P(a, 0), *P(b, 100))
    out += [('M', *P(s2L, 0)), ('L', *P(s2L + td, 0)), ('L', *P(s3R, 100)), ('L', *P(s3R - td, 100)), ('Z',)]
    bh = 100 * bowl; r = bh / 2; bx = s2L - gap - r; rx = r - tb; ry = r - ts; cy = r
    # outer half circle (clockwise over the right side), then inner half ellipse back
    out += [('M', *P(s1R, 0)), ('L', *P(bx, 0)),
            ('C', *P(bx + K * r, 0), *P(bx + r, cy - K * r), *P(bx + r, cy)),
            ('C', *P(bx + r, cy + K * r), *P(bx + K * r, bh), *P(bx, bh)),
            ('L', *P(s1R, bh)), ('L', *P(s1R, bh - ts)), ('L', *P(bx, bh - ts)),
            ('C', *P(bx + K * rx, cy + ry), *P(bx + rx, cy + K * ry), *P(bx + rx, cy)),
            ('C', *P(bx + rx, cy - K * ry), *P(bx + K * rx, cy - ry), *P(bx, cy - ry)),
            ('L', *P(s1R, ts)), ('Z',)]
    y0 = bh - ts; run = (s3R - td) - s2L; r2 = run * (100 - y0) / 100
    out += [('M', *P(s2R - td - r2, y0)), ('L', *P(s2R - r2, y0)), ('L', *P(s2R, 100)), ('L', *P(s2R - td, 100)), ('Z',)]
    return out, s3R * s

MONO = {'display': dict(ts=4, td=16, Wc=40), 'text': dict(ts=6, td=15, Wc=38)}

def logo(x, y, h):
    """Logo: monogram (text cut) + the word INVEST on the same baseline."""
    m, mw = monogram(x, y, h, **MONO['text'])
    gs, cmap, upm, cap = inst(500, 125)
    cap_mm = 0.36 * h
    size_pt = cap_mm / (cap / upm) / PT
    t, tw = text('INVEST', x + mw + 0.28 * h, y + h, size_pt, wght=500, wdth=125, track=0.14)
    return m + t, mw + 0.28 * h + tw

def slashes(x, y, h):
    s = h / 20.0
    def P(px, py): return (x + px * s, y + py * s)
    out = []
    for o in (0, 10.6):
        out += [('M', *P(o, 0)), ('L', *P(o + 5, 0)), ('L', *P(o + 11.4, 20)), ('L', *P(o + 6.4, 20)), ('Z',)]
    return out, 22 * s

CONTACT = ['+49 152 01935755', 'rn@rninvest.de', 'www.rninvest.de']
ADDRESS = ['Lochhamer Schlag 12', '82166 Gräfelfing']
NAME, ROLE = 'Niko Roncevic', 'GESCHÄFTSFÜHRENDER GESELLSCHAFTER'
LEAD, GROUP_GAP = 3.5, 1.9        # line spacing and extra space between contact and address, mm

def front():
    items = []
    lg, _ = logo(M, M, 6.6); items.append(('black', lg))
    y = M + 1.95
    for line in CONTACT:
        t, _ = text(line, W - M, y, 7.0, anchor='end'); items.append(('black', t)); y += LEAD
    y += GROUP_GAP
    for line in ADDRESS:
        t, _ = text(line, W - M, y, 7.0, anchor='end'); items.append(('black', t)); y += LEAD
    n, _ = text(NAME, M, H - M - 5.0, 11.6 * 0.9, wght=300, wdth=125, track=-0.03); items.append(('black', n))
    sl, sw = slashes(M, H - M - 1.83, 1.8); items.append(('ultra', sl))
    r, _ = text(ROLE, M + sw + 1.3, H - M - 0.03, 5.6, wght=500, wdth=125, track=0.14); items.append(('black', r))
    return 'paper', items

BIG = dict(h=86.0, y=-13.5)
def big_monogram():
    mw = (4 + 40 + 4 + 40 + 4) * BIG['h'] / 100
    m, _ = monogram(W - mw + 9, BIG['y'], BIG['h'], **MONO['display'])
    return m

def back():
    lg, _ = logo(M, H - M - 5.4, 5.4)
    return 'carbon', [('white', lg)]

def varnish():
    return 'paper', [('black', big_monogram())]

# ---------- writers ----------
def d_attr(cmds):
    out = []
    for c in cmds:
        out.append(c[0] + ' '.join(f'{v:.4f}'.rstrip('0').rstrip('.') for v in c[1:]))
    return ''.join(out)

def svg(side, bleed=True, colors=RGB, extra=''):
    bg, items = side
    b = B if bleed else 0
    body = ''.join(f'<path fill="{colors[role]}" d="{d_attr(c)}"/>' for role, c in items)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 2 * b}mm" height="{H + 2 * b}mm" '
            f'viewBox="{-b} {-b} {W + 2 * b} {H + 2 * b}"><defs><clipPath id="c"><rect x="{-b}" y="{-b}" width="{W + 2 * b}" height="{H + 2 * b}"/></clipPath></defs>'
            f'<rect x="{-b}" y="{-b}" width="{W + 2 * b}" height="{H + 2 * b}" fill="{colors[bg]}"/><g clip-path="url(#c)">{body}{extra}</g></svg>')

def pdf(path, sides, title, marks=False):
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    PW, PH = (W + 2 * B) * mm, (H + 2 * B) * mm
    c = canvas.Canvas(path, pagesize=(PW, PH), pageCompression=1)
    c.setTitle(title); c.setAuthor('RN INVEST'); c.setCreator('RN INVEST Corporate Design V5')
    for bg, items in sides:
        c.setPageSize((PW, PH))
        # boxes: bleed = media, trim = final format
        c._pagesize = (PW, PH)
        tb = (B * mm, B * mm, (B + W) * mm, (B + H) * mm)
        c.setTrimBox(tb); c.setBleedBox((0, 0, PW, PH)); c.setArtBox(tb)
        def X(v): return (v + B) * mm
        def Y(v): return (H + B - v) * mm
        if CMYK[bg] != (0, 0, 0, 0):
            c.setFillColorCMYK(*CMYK[bg]); c.rect(0, 0, PW, PH, stroke=0, fill=1)
        c.saveState()
        cp = c.beginPath(); cp.rect(0, 0, PW, PH); c.clipPath(cp, stroke=0, fill=0)
        for role, cmds in items:
            c.setFillColorCMYK(*CMYK[role])
            p = c.beginPath()
            for cmd in cmds:
                if cmd[0] == 'M': p.moveTo(X(cmd[1]), Y(cmd[2]))
                elif cmd[0] == 'L': p.lineTo(X(cmd[1]), Y(cmd[2]))
                elif cmd[0] == 'C': p.curveTo(X(cmd[1]), Y(cmd[2]), X(cmd[3]), Y(cmd[4]), X(cmd[5]), Y(cmd[6]))
                elif cmd[0] == 'Z': p.close()
            c.drawPath(p, stroke=0, fill=1, fillMode=1)   # non-zero winding
        c.restoreState()
        c.showPage()
    c.save()

if __name__ == '__main__':
    os.makedirs('out', exist_ok=True)
    F, Bk, V = front(), back(), varnish()
    for name, side in (('vorderseite', F), ('rueckseite', Bk), ('rueckseite-lackmaske', V)):
        colors = dict(RGB, paper='#FFFFFF', black='#000000') if 'lack' in name else RGB
        open(f'out/rn-invest-visitenkarte-{name}-beschnitt.svg', 'w').write(svg(side, True, colors))
        open(f'out/rn-invest-visitenkarte-{name}-endformat.svg', 'w').write(svg(side, False, colors))
    pdf('out/rn-invest-visitenkarte-druck-cmyk.pdf', [F, Bk], 'RN INVEST Visitenkarte, Vorder- und Rückseite, CMYK')
    pdf('out/rn-invest-visitenkarte-vorderseite-cmyk.pdf', [F], 'RN INVEST Visitenkarte, Vorderseite, CMYK')
    pdf('out/rn-invest-visitenkarte-rueckseite-cmyk.pdf', [Bk], 'RN INVEST Visitenkarte, Rückseite, CMYK')
    pdf('out/rn-invest-visitenkarte-rueckseite-lackmaske.pdf', [V], 'RN INVEST Visitenkarte, Lackmaske partieller Glanzlack Rückseite (100 % K = Lack)')
    print('built')
