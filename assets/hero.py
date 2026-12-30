"""hero.py - composes the profile hero: paper + panels (raster), strand (raster tile), type (outlines).
Output dna-hero.svg is fully self-contained because GitHub blocks scripts, fonts and linked files in SVG images.
Setup: pip install numpy scipy pillow fonttools brotli
       npm pack @fontsource/abril-fatface @fontsource/space-mono, unpack each to f/<name>/package
Run:   python strand.py && python hero.py"""
import base64, io, glob
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

W, H, S = 1200, 780, 1.4                       # SVG size and raster scale
CREAM, BLACK, INK, RED = '#E8DBCA', '#1B1A18', '#120F0B', '#D23A1E'
rgb = lambda c: tuple(int(c[i:i+2], 16) for i in (1, 3, 5))
rng = np.random.default_rng(7)

# ---------- background plate: cream paper, worn black panels, halftone red disc ----------
w, h = int(W*S), int(H*S)
yy, xx = np.mgrid[0:h, 0:w]/S
def rank(s):
    n = gaussian_filter(rng.standard_normal((h, w)), s).ravel(); r = np.empty(n.size)
    r[np.argsort(n)] = np.linspace(0, 1, n.size); return r.reshape(h, w)
fine, blob, cloud = rank(.8), rank(1.6), rank(60)
bg = np.zeros((h, w, 3), np.uint8); bg[:] = rgb(CREAM)
bg[(fine > .985) & (cloud > .55)] = (205, 190, 172)               # paper fibres
bg[(blob > .9985)] = rgb(BLACK)                                   # stray ink
panels = [(560,0,1010,300), (640,300,1090,560), (470,560,930,780), (1010,0,1080,120)]
for x0,y0,x1,y1 in panels:
    d = np.minimum.reduce([xx-x0, x1-xx, yy-y0, y1-yy])           # distance to panel edge
    m = (d > 0) & ~((d < 2.2) & (blob > .62))                     # nibbled edges
    bg[m] = rgb(BLACK)
    bg[m & (blob > .994) & (cloud > .4)] = rgb(CREAM)             # missing ink
    bg[m & (fine > .93) & (cloud > .6)] = (45, 41, 36)
r = np.hypot(xx-1040, yy-385)                                     # red disc, right of the strand
disc = r < 128
bg[disc & (blob > .10 + .25*(cloud > .5))] = rgb(RED)
fade = np.clip((yy-560)/200, 0, 1)                                # red ink fading down a side strip
bg[(xx > 930) & (xx < 1010) & (yy > 560) & (blob > .25 + fade*.8)] = rgb(RED)

def uri(img, colors=None):
    b = io.BytesIO(); img = img.quantize(colors, dither=0) if colors else img
    img.save(b, 'PNG', optimize=True); return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
bg_uri = uri(Image.fromarray(bg), 8)
st = Image.open('strand.png'); tw, th = 720, 1240                 # must match W, P in strand.py
a = np.array(st); lut = np.zeros(a.shape[:2], np.uint8)           # 4-colour palette keeps it small
for i, c in enumerate(((232,219,202),(18,15,11),(210,58,30)), 1): lut[(a[...,3]>0)&(a[...,:3]==c).all(-1)] = i
pal = Image.fromarray(lut, 'P'); pal.putpalette([0,0,0, 232,219,202, 18,15,11, 210,58,30])
b = io.BytesIO(); pal.save(b, 'PNG', transparency=0, bits=2, optimize=True)
strand_uri = 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()

# ---------- type, converted to outlines ----------
find = lambda p: sorted(glob.glob('f/*/package/files/'+p))[0]
DIDONE, MONO = TTFont(find('abril-fatface-latin-400-normal.woff2')), TTFont(find('space-mono-latin-400-normal.woff2'))
def text(s, x, y, size, font=MONO, sx=1, track=0, fit=None):
    gs, cm, k = font.getGlyphSet(), font.getBestCmap(), size/font['head'].unitsPerEm
    if fit: sx = fit/(sum(gs[cm[ord(c)]].width for c in s)*k)     # squeeze to an exact width
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    for c in s:
        g = gs[cm[ord(c)]]; g.draw(TransformPen(pen, (k*sx, 0, 0, -k, x, y))); x += g.width*k*sx + track
    return pen.getCommands()
def block(lines, x, y, size=15, lead=21, fill=INK, cls='cap'):
    return f'<path class="{cls}" fill="{fill}" d="'+''.join(text(l, x, y+i*lead, size) for i, l in enumerate(lines))+'"/>'

grid = ''.join(f'M{x} 0V300' for x in range(620,1010,60)) + ''.join(f'M560 {y}H1010' for y in range(60,300,60)) \
     + ''.join(f'M{x} 560V780' for x in range(530,930,60)) + ''.join(f'M470 {y}H930' for y in range(620,780,60))
cross = lambda x, y, c: f'<g stroke="{c}" fill="none"><circle cx="{x}" cy="{y}" r="9"/><path d="M{x-17} {y}h34M{x} {y-17}v34"/></g>'
TURN = 26                                                          # seconds per full rotation

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Rachit Mittal, full-stack engineer building LLM and RAG systems">
<style>
/* the strand slides exactly one pitch per loop, which reads as endless rotation */
.turn{{animation:turn {TURN}s linear infinite}}
@keyframes turn{{to{{transform:translateY({th}px)}}}}
/* opening sequence: lines draw, red lands off-register, name stamps, strand prints downward */
.grid{{stroke-dasharray:800;animation:draw 1.6s ease-out both}}
@keyframes draw{{from{{stroke-dashoffset:800}}to{{stroke-dashoffset:0}}}}
.print{{animation:print 2.6s cubic-bezier(.6,0,.2,1) .7s both}}
@keyframes print{{from{{transform:translateY(-{H+20}px)}}to{{transform:none}}}}
.n1{{animation:stamp .45s cubic-bezier(.2,1.4,.4,1) 1.1s both}}
.n2{{animation:slam .5s cubic-bezier(.2,1.3,.4,1) 1.5s both}}
@keyframes stamp{{from{{opacity:0;transform:translateY(-26px)}}}}
@keyframes slam{{from{{opacity:0;transform:translateX(-60px)}}}}
.ghost{{animation:reg 1.1s ease-out 1.5s both}}
@keyframes reg{{from{{transform:translate(16px,10px);opacity:.9}}to{{transform:none;opacity:0}}}}
.cap{{animation:cap .7s ease 2.4s both}}
@keyframes cap{{from{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.ghost{{opacity:0}}}}
</style>
<defs><clipPath id="c"><rect class="print" width="{W}" height="{H+20}"/></clipPath>
<clipPath id="f"><rect width="{W}" height="{H}"/></clipPath>
<image id="s" width="{tw}" height="{th}" xlink:href="{strand_uri}" href="{strand_uri}"/></defs>
<g clip-path="url(#f)">
<image width="{W}" height="{H}" xlink:href="{bg_uri}" href="{bg_uri}"/>
<path class="grid" d="{grid}" stroke="{CREAM}" stroke-opacity=".28" fill="none"/>
<path class="grid" d="M0 150H560M36 640H470M1130 0V680M930 440H1200" stroke="{INK}" stroke-opacity=".55" fill="none"/>
<g clip-path="url(#c)"><g transform="translate(800 390) rotate(24) scale(.86) translate({-tw/2} {-th/2})"><g class="turn">
<use xlink:href="#s" href="#s" y="{-2*th}"/><use xlink:href="#s" href="#s" y="{-th}"/><use xlink:href="#s" href="#s"/><use xlink:href="#s" href="#s" y="{th}"/></g></g></g>
<path class="n1" fill="{INK}" d="{text('RACHIT', 30, 352, 232, DIDONE, fit=500)}"/>
<path class="ghost" fill="{INK}" d="{text('MITTAL', 30, 540, 232, DIDONE, fit=500)}"/>
<path class="n2" fill="{RED}" d="{text('MITTAL', 30, 540, 232, DIDONE, fit=500)}"/>
{block(['FULL-STACK ENGINEER','LLM + RAG SYSTEMS'], 36, 46, 19, 27)}
{block(['B.TECH CSE / SRMIST','CLASS OF 2027','DELHI NCR, INDIA'], 36, 676, 16, 24)}
{cross(1130,440,INK)}{cross(620,60,CREAM)}{cross(470,640,INK)}
{block(['BUILT TO','BE TESTED.'], 1040, 724, 16, 24)}
</g></svg>'''
open('dna-hero.svg','w').write(svg); print(len(svg)//1024, 'KB', len(bg_uri)//1024, len(strand_uri)//1024)
