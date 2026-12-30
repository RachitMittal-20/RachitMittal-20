"""kit.py - the shared print shop: palette, type, paper, 3D shapes and halftone ink.
plates.py and activity.py build every image on the profile from these pieces."""
import base64, io, pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = pathlib.Path(__file__).parent; OUT = HERE.parent
CREAM, BLACK, INK, RED = '#E8DBCA', '#1B1A18', '#120F0B', '#D23A1E'
PAL = [0,0,0, 232,219,202, 18,15,11, 210,58,30]       # index 0 transparent, 1 cream, 2 ink, 3 red
S = 1.4                                               # raster pixels per SVG unit
DIDONE = TTFont(HERE/'fonts/abril-fatface-latin-400-normal.woff2')
MONO = TTFont(HERE/'fonts/space-mono-latin-400-normal.woff2')

# ---------------- type: letters become outlines, because GitHub blocks fonts inside SVG images ----------------
def width(s, size, font=MONO):
    gs, cm = font.getGlyphSet(), font.getBestCmap()
    return sum(gs[cm[ord(c)]].width for c in s)*size/font['head'].unitsPerEm
def path(s, x, y, size, font=MONO, fit=None, right=False):
    gs, cm, k = font.getGlyphSet(), font.getBestCmap(), size/font['head'].unitsPerEm
    sx = fit/width(s, size, font) if fit else 1
    if right: x -= width(s, size, font)*sx
    pen = SVGPathPen(gs, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
    for c in s:
        g = gs[cm[ord(c)]]; g.draw(TransformPen(pen, (k*sx, 0, 0, -k, x, y))); x += g.width*k*sx
    return pen.getCommands()
def lines(rows, x, y, size=17, lead=25, fill=INK, right=False):
    return f'<path fill="{fill}" d="' + ''.join(path(r, x, y+i*lead, size, right=right) for i, r in enumerate(rows)) + '"/>'
def title(s, x, y, size, fill=INK, fit=None):         # condensed Didone, squeezed like the hero
    return f'<path fill="{fill}" d="{path(s, x, y, size, DIDONE, fit=fit or width(s, size, DIDONE)*.66)}"/>'

# ---------------- noise and ink ----------------
def rank(rng, h, w, s):                               # blurred noise with an even 0..1 spread
    n = gaussian_filter(rng.standard_normal((h, w)).astype(np.float32), s).ravel()
    r = np.empty(n.size, np.float32); r[np.argsort(n)] = np.linspace(0, 1, n.size, dtype=np.float32)
    return r.reshape(h, w)
def ink(tone, mask, red=None, seed=1, wear=1., dust=True):
    """Turns shading into three flat inks with torn edges. Returns palette indexes."""
    h, w = tone.shape; rng = np.random.default_rng(seed)
    fine, mid, coarse, patch = (rank(rng, h, w, s) for s in (.8, 1.5, 2.6, 60))
    g = np.where(patch > .66, coarse, np.where(patch > .3, mid, fine))
    lit = (tone-.08)/.90 > g*.94+.03
    out = np.zeros((h, w), np.uint8); out[mask] = 2; out[mask & lit] = 1
    if red is not None: out[mask & lit & (red > g*.6+.2)] = 3
    if wear:
        i, o = distance_transform_edt(mask), distance_transform_edt(~mask)
        z = (.25+.75*patch)*wear
        out[mask & (i/(11*z) < coarse*.9-.15)] = 0
        if dust:
            d = (~mask) & (mid > 1-.22*z*np.exp(-o/(13*z))); out[d] = np.where(fine[d] > .45, 1, 2)
            if red is not None and red.max() > 0: out[d & (coarse > .82)] = 3
    return out
def png(idx, clear=True):
    im = Image.fromarray(idx.astype(np.uint8), 'P'); im.putpalette(PAL); b = io.BytesIO()
    im.save(b, 'PNG', bits=2, optimize=True, **({'transparency': 0} if clear else {}))
    return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def image(idx, x, y, w, h, extra=''): return f'<image x="{x}" y="{y}" width="{w}" height="{h}" {extra} href="{png(idx)}"/>'

def paper(W, H, panels=(), discs=(), strips=(), dark=False, seed=3):
    """Cream stock with worn black panels, red discs and fading red strips, all in SVG units."""
    w, h = int(W*S), int(H*S); rng = np.random.default_rng(seed); yy, xx = np.mgrid[0:h, 0:w]/S
    fine, blob = rank(rng, h, w, .8), rank(rng, h, w, 1.5); a = np.full((h, w), 2 if dark else 1, np.uint8)
    a[blob > (.9982 if dark else .9992)] = 1 if dark else 2
    for x0,y0,x1,y1 in panels:
        d = np.minimum.reduce([xx-x0 if x0>0 else xx*0+9, x1-xx if x1<W else xx*0+9, yy-y0 if y0>0 else yy*0+9, y1-yy if y1<H else yy*0+9])
        m = (d > 0) & ~((d < 2.2) & (blob > .6)); a[m] = 2; a[m & (blob > .9988)] = 1
    for x,y,r in discs: a[(np.hypot(xx-x, yy-y) < r) & (blob > .2)] = 3
    for x0,y0,x1,y1 in strips:
        a[(xx>x0)&(xx<x1)&(yy>y0)&(yy<y1)&(blob > .15+.85*(yy-y0)/(y1-y0))] = 3
    return image(a, 0, 0, W, H)
def grid(x0, y0, x1, y1, n=60, c=CREAM):
    d = ''.join(f'M{x} {y0}V{y1}' for x in range(x0+n, x1, n)) + ''.join(f'M{x0} {y}H{x1}' for y in range(y0+n, y1, n))
    return f'<path d="{d}" stroke="{c}" stroke-opacity=".22" fill="none"/>'
def cross(x, y, c=INK): return f'<g stroke="{c}" fill="none"><circle cx="{x}" cy="{y}" r="9"/><path d="M{x-17} {y}h34M{x} {y-17}v34"/></g>'
def svg(name, W, H, label, body, css=''):
    t = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{body}</svg>'''
    (OUT/name).write_text(t); print(f'{name:34s}{len(t)//1024:5d} KB')

# ---------------- 3D: signed-distance shapes under an orthographic camera ----------------
V = lambda *a: np.array(a, np.float32)
def box(p, c, b, r=.0): q = np.abs(p-V(*c))-(V(*b)-r); return np.linalg.norm(np.maximum(q, 0), axis=1)+np.minimum(q.max(1), 0)-r
def cyl(p, c, R, hh, r=.02):
    q = np.stack([np.hypot(p[:,0]-c[0], p[:,2]-c[2])-R+r, np.abs(p[:,1]-c[1])-hh+r], 1)
    return np.linalg.norm(np.maximum(q, 0), axis=1)+np.minimum(q.max(1), 0)-r
def camera(yaw, pitch):
    y, p = np.radians(yaw), np.radians(pitch)
    return (V([np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]) @ V([1,0,0],[0,np.cos(p),np.sin(p)],[0,-np.sin(p),np.cos(p)])).astype(np.float32)
def project(v, R, scale): q = V(*v)@R; return q[0]*scale, -q[1]*scale     # 3D direction to SVG direction
def render(scene, W, H, scale, R, light=(-.5,.8,.5), centre=(0,0,0), shadow=None):
    """Marches rays through scene(p). Returns tone, mask and hit points for texturing."""
    w, h = int(W*S), int(H*S); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (xx/S-W/2)/scale, -(yy/S-H/2)/scale
    o = np.stack([x, y, np.full_like(x, 6)], -1).reshape(-1, 3)@R.T+V(*centre); d = R@V(0,0,-1)
    t = np.zeros(len(o), np.float32); act = np.arange(len(o)); hit = np.zeros(len(o), bool)
    for _ in range(110):
        s = scene(o[act]+d*t[act][:,None]); t[act] += s*.95; k = s < .0015; hit[act[k]] = True
        act = act[(~k) & (t[act] < 13)]
        if not len(act): break
    i = np.where(hit)[0]; p = o[i]+d*t[i][:,None]; e = .003
    n = np.stack([scene(p+V(*(e*(j==m) for m in range(3))))-scene(p-V(*(e*(j==m) for m in range(3)))) for j in range(3)], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; L = V(*light)/np.linalg.norm(light); sh = np.ones(len(p), np.float32); ts = np.full(len(p), .04, np.float32)
    f = shadow or scene
    for _ in range(24): s = f(p+n*.01+L*ts[:,None]); sh = np.minimum(sh, np.clip(9*s/ts, 0, 1)); ts += np.clip(s, .02, .25)
    ao = np.clip(1-sum((q-f(p+n*q))*z for q, z in ((.05,2.6),(.15,1.4))), 0, 1)
    rim = (1-np.clip(-(n@d), 0, 1))**3
    tone = np.zeros(w*h, np.float32); tone[i] = ao*(.10+.95*np.clip(n@L, 0, 1)*(.12+.88*sh))+.30*rim
    P = np.zeros((w*h, 3), np.float32); P[i] = p; N = np.zeros((w*h, 3), np.float32); N[i] = n
    return tone.reshape(h, w), hit.reshape(h, w), P.reshape(h, w, 3), N.reshape(h, w, 3)
