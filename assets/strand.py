"""strand.py - renders ONE seamless turn of the DNA strand as a transparent 3-ink PNG.
Because a helix repeats every turn, sliding this tile along its axis looks like rotation.
hero.py imports the output (strand.png) and places it inside the animated SVG."""
import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from PIL import Image

rng = np.random.default_rng(20)
S = 1.5                          # render pixels per SVG unit
W, P = 720, 1240                 # tile width and pitch (length of one full turn), in SVG units
w, h = int(W*S), int(P*S)
R = 205                          # helix radius
A, B = 66, 31                    # ribbon half-width (along axis) and half-thickness (radial)
TILT = np.radians(17)            # leans the axis toward the camera so the loops open up
CREAM, INK, RED = (232,219,202), (18,15,11), (210,58,30)   # cream/ink sampled from the poster

L = np.array([-.62, -.50, .60]); L /= np.linalg.norm(L)    # one hard key light, upper left
ct, st = np.cos(TILT), np.sin(TILT)
stretch = 1/ct                   # axis is pre-stretched so the projected pitch is exactly P

pts = []                         # list of (x, y, depth, shade, part, coord-along)
def add(pos, nrm, part, k):
    """Project surface points and light them; everything lands in one z-buffer."""
    x, y, z = pos; nx, ny, nz = nrm
    Y, Z = y*ct - z*st, y*st*0 + z*ct      # drop the axial depth ramp so the tile stays periodic
    NY, NZ = ny*ct - nz*st, ny*st + nz*ct
    lam = np.clip(nx*L[0] + NY*L[1] + NZ*L[2], 0, 1)
    fog = np.clip((Z + R)/(2*R), 0, 1)     # far side falls into shadow
    shade = (0.17 + .92*lam**1.15) * (0.55 + 0.47*fog)
    keep = NZ > -0.05
    pts.append(np.stack([a[keep].astype(np.float32) for a in
               np.broadcast_arrays(x, Y, Z + ny*0, shade, np.float32(part), k)]))

def centre(t, off):              # point on a backbone; t in turns
    a = 2*np.pi*t + off
    return R*np.cos(a), P*stretch*t, R*np.sin(a), a

OFF = [0.0, 2*np.pi*0.44]        # uneven spacing gives the major and minor grooves
c = P*stretch/(2*np.pi)
for i, off in enumerate(OFF):    # two backbones: an elliptical ribbon swept along the helix
    t, f = np.meshgrid(np.linspace(-.35, 1.35, 7000), np.linspace(0, 2*np.pi, 900), indexing='ij')
    x, y, z, a = centre(t, off)
    q = np.hypot(R, c)
    rad = (np.cos(a), 0*a, np.sin(a))                         # radial direction
    bi  = (c*np.sin(a)/q, 0*a + R/q, -c*np.cos(a)/q)          # across the ribbon
    cf, sf = np.cos(f), np.sin(f)
    pos = [p + A*cf*b + B*sf*r for p, b, r in zip((x, y, z), bi, rad)]
    n = [cf/A*b + sf/B*r for b, r in zip(bi, rad)]
    ln = np.sqrt(sum(v*v for v in n)); n = [v/ln for v in n]
    add(pos, n, i, f)

N = 17                           # rungs per turn: flat planks joining the backbones
for j in range(-4, N+4):
    t0 = (j+.5)/N
    x0,y0,z0,_ = centre(t0, OFF[0]); x1,y1,z1,_ = centre(t0, OFF[1])
    d = np.array([x1-x0, 0, z1-z0]); d /= np.linalg.norm(d)
    up = np.array([0,1,0]); side = np.cross(d, up)
    hw, th = 20, 15              # plank half-height and half-thickness
    k, v = np.meshgrid(np.linspace(0,1,1400), np.linspace(-1,1,170), indexing='ij')
    base = [x0+(x1-x0)*k, y0+0*k, z0+(z1-z0)*k]
    for nv, tv, hn, ht in ((side,up,th,hw),(-side,up,th,hw),(up,side,hw,th),(-up,side,hw,th)):
        pos = [b + nv[m]*hn + tv[m]*ht*v for m, b in enumerate(base)]
        add(pos, [np.full_like(k, nv[m]) for m in range(3)], 2, k)

P_ = np.concatenate(pts, 1); del pts
px = ((P_[0]+W/2)*S).astype(int); py = np.floor(P_[1]*S).astype(int)
ok = (px>=0)&(px<w)&(py>=0)&(py<h)
px, py, P_ = px[ok], py[ok], P_[:,ok]
o = np.argsort(P_[2], kind='stable')                         # painter's order: nearest wins
idx = (py*w+px)[o]
tone = np.zeros(w*h, np.float32); part = np.full(w*h, -1, np.float32); dep = np.zeros(w*h, np.float32)
tone[idx] = P_[3][o]; part[idx] = P_[4][o]; dep[idx] = P_[2][o]
tone, part, dep = (a.reshape(h, w) for a in (tone, part, dep))
mask = part >= 0

def noise(sy, sx=None):
    """Blurred noise ranked to an even 0..1 spread. Wraps vertically so the tile is seamless."""
    n = gaussian_filter(rng.standard_normal((h, w)), (sy, sx or sy), mode='wrap').ravel()
    r = np.empty(n.size, np.float32); r[np.argsort(n)] = np.linspace(0, 1, n.size, dtype=np.float32)
    return r.reshape(h, w)

fine, mid, coarse = noise(.8), noise(1.7), noise(3.0)
streak = noise(.8, 5)            # horizontal scratches for the planks
patch = noise(75)                # slow variation choosing where grain is coarse
bleed = noise(48)                # slow variation choosing where red ink pools

# occlusion: darken surfaces sitting just behind a nearer edge, which separates the layers
# close pinholes left by point sampling so they do not read as a dot pattern
from scipy.ndimage import median_filter
tone = np.where(part == 2, tone, median_filter(tone, 5, mode='wrap'))
near = gaussian_filter(np.where(mask, dep, -R).astype(np.float32), 13, mode='wrap')
tone = tone*np.clip(1 - np.clip(near-dep, 0, 170)/330, .5, 1)

g = np.where(patch > .60, coarse, np.where(patch > .25, mid, fine))
g = np.where(part == 2, .45*streak + .55*np.where(patch > .5, mid, fine), g)
lo, hi = .10, 1.02
light = (tone-lo)/(hi-lo) > g*.93 + .035                     # cream where lit beyond the grain
# red replaces shadow-side ink where it pools; some of it floods the lit cells too
redzone = np.clip((bleed-.71)/.20, 0, 1)
red = mask & (((~light) & (tone > .10) & (redzone*.88 > mid)) | (light & (redzone*.62 > coarse)))

# disintegration: bite specks out of the edges and throw matching specks outward
inside = distance_transform_edt(np.pad(mask, ((60,60),(0,0)), 'wrap'))[60:-60]
outside = distance_transform_edt(~np.pad(mask, ((60,60),(0,0)), 'wrap'))[60:-60]
wear = .30 + .70*np.clip((patch-.35)/.4, 0, 1)
alive = mask & ((inside/(24*wear)) > (coarse*.9 - .15))
dust = (~mask) & (mid > 1 - .30*wear*np.exp(-outside/(20*wear)))
alpha = alive | dust
dustink = noise(6)
rgb = np.zeros((h, w, 4), np.uint8)
rgb[alive] = (*INK, 255); rgb[alive & light] = (*CREAM, 255); rgb[alive & red] = (*RED, 255)
rgb[dust] = (*CREAM, 255); rgb[dust & (dustink > .52)] = (*INK, 255)
rgb[dust & (bleed > .74)] = (*RED, 255)
Image.fromarray(rgb).save('strand.png')
# contact sheet: tile repeated, on black and on cream, to check seam and grain
t = Image.fromarray(np.tile(rgb, (2,1,1))[: int(1.5*h)])
sheet = Image.new('RGB', (2*w, t.height), CREAM); sheet.paste((27,26,24), (0,0,w,t.height))
sheet.paste(t, (0,0), t); sheet.paste(t, (w,0), t); sheet.save('sheet.png'); print(sheet.size)
