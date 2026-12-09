import json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
FONT='/home/user/niko/design/v5/site/src/assets/fonts/archivo-latin-wdth-normal.woff2'
V5='/tmp/claude-0/-home-user-niko/dcb2420b-3914-593e-966e-91bcfe3a463c/scratchpad/v5/out/logo/'
P=json.load(open(V5+'monogram-paths.json')); INV=json.load(open(V5+'invest-path.json'))
INK='#171719'; ULTRA='#4535E8'; ULTRA2='#3A2BD9'; PORC='#ECECE9'; PAPER='#F4F4F1'; GRAPH='#5C5C60'
_cache={}
def inst(wght,wdth):
    k=(wght,wdth)
    if k not in _cache:
        f=instantiateVariableFont(TTFont(FONT),{'wght':wght,'wdth':wdth}); _cache[k]=(f,f.getGlyphSet(),f.getBestCmap(),f['head'].unitsPerEm)
    return _cache[k]
PT=0.352778  # mm per pt
def text(s,x,y,size_pt,wght=400,wdth=100,track=0.0,fill=INK,anchor='start',upper=False):
    """Outlined text. x,y in mm (baseline). Returns svg path element and width in mm."""
    f,gs,cmap,upm=inst(wght,wdth)
    if upper: s=s.upper()
    sc=size_pt*PT/upm; adv=0; parts=[]
    widths=[]
    for ch in s:
        g=cmap[ord(ch)]; widths.append((g,adv)); adv+=gs[g].width+track*upm
    total=(adv-track*upm)*sc
    x0=x-(total if anchor=='end' else total/2 if anchor=='middle' else 0)
    for g,a in widths:
        pen=SVGPathPen(gs); tp=TransformPen(pen,(sc,0,0,-sc,x0+a*sc,y)); gs[g].draw(tp); parts.append(pen.getCommands())
    d=''.join(parts)
    import re
    d=re.sub(r'(-?\d+\.\d{3})\d+',r'\1',d)
    return f'<path fill="{fill}" d="{d}"/>', total
def logo(x,y,h,fill):
    md,mw=P['text']; cap=36; k=cap/INV['cap']; gap=28; s=h/100
    return f'<g transform="translate({x} {y}) scale({s:.5f})" fill="{fill}"><path d="{md}"/><g transform="translate({mw+gap} {100-cap}) scale({k:.5f})"><path d="{INV["d"]}"/></g></g>', (mw+gap+INV['w']*k)*s
def mono(x,y,h,fill,size='display'):
    d,w=P[size]; s=h/100
    return f'<g transform="translate({x:.3f} {y:.3f}) scale({s:.5f})" fill="{fill}"><path d="{d}"/></g>', w*s
def slashes(x,y,h,fill):
    s=h/20
    return f'<g transform="translate({x} {y}) scale({s:.5f})" fill="{fill}"><path d="M0 0h5l6.4 20h-5zM10.6 0h5l6.4 20h-5z"/></g>', 22*s
W,H,B=85,55,3
def page(body,bg,bleed=True,clip=True):
    b=B if bleed else 0
    cp=f'<clipPath id="c"><rect x="{-b}" y="{-b}" width="{W+2*b}" height="{H+2*b}"/></clipPath>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W+2*b}mm" height="{H+2*b}mm" viewBox="{-b} {-b} {W+2*b} {H+2*b}"><defs>{cp}</defs><rect x="{-b}" y="{-b}" width="{W+2*b}" height="{H+2*b}" fill="{bg}"/><g clip-path="url(#c)">{body}</g></svg>'
M=6.5
def front(paper=PAPER, bleed=True):
    out=[]
    l,_=logo(M,M,6.6,INK); out.append(l)
    for i,line in enumerate(['rn@rninvest.de','Lochhamer Schlag 12','82166 Gräfelfing']):
        t,_=text(line,W-M,M+1.95+i*3.5,7.0,wght=400,wdth=100,fill=INK,anchor='end'); out.append(t)
    n,_=text('Niko Roncevic',M,H-M-5.1,11.6,wght=300,wdth=125,track=-0.03); out.append(n)
    s,sw=slashes(M,H-M-1.83,1.8,ULTRA); out.append(s)
    r,_=text('Gründer und Geschäftsführer',M+sw+1.3,H-M-0.03,5.6,wght=500,wdth=125,track=0.14,upper=True,fill=GRAPH); out.append(r)
    return page(''.join(out),paper,bleed)
def back_a(bleed=True):
    # ultramarine flood, giant cropped monogram tone-on-tone, small porcelain INVEST lockup? -> only monogram crop
    h=86; d,w=P['display']; mw=w*h/100
    m,_=mono(W-mw+9,-13.5,h,ULTRA2)
    lg,_=logo(M,H-M-5.2,5.2,PORC)
    return page(m+lg,ULTRA,bleed)
def back_b(bleed=True):
    h=25; d,w=P['display']; mw=w*h/100
    m,_=mono((W-mw)/2,(H-h)/2,h,PORC)
    return page(m,ULTRA,bleed)
def back_c(bleed=True):
    h=86; d,w=P['display']; mw=w*h/100
    m,_=mono(W-mw+9,-13.5,h,'#222225')
    lg,_=logo(M,H-M-5.2,5.2,PORC)
    return page(m+lg,INK,bleed)
import os
os.makedirs('out',exist_ok=True)
for name,fn in [('vorderseite',front),('rueckseite-ultramarine',back_a),('rueckseite-carbon',back_c),('rueckseite-monogramm',back_b)]:
    open(f'out/visitenkarte-{name}-druck.svg','w').write(fn(bleed=True))
    open(f'out/visitenkarte-{name}-endformat.svg','w').write(fn(bleed=False))
print('ok')
