"""activity.py - prints a year of real GitHub contributions as a DNA strand.
The strand swells in busy weeks, and its busiest rungs print red.
Runs daily in .github/workflows/strand.yml, which supplies GITHUB_TOKEN. Without a token it reuses activity.json."""
import json, os, urllib.request
from kit import *
DATA = HERE/'activity.json'; USER = os.environ.get('PROFILE_USER', 'RachitMittal-20')

def fetch():
    q = 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{firstDay contributionDays{contributionCount}}}}}}'
    r = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q, 'variables': {'u': USER}}).encode(),
                               {'Authorization': 'bearer '+os.environ['GITHUB_TOKEN'], 'Content-Type': 'application/json'})
    c = json.load(urllib.request.urlopen(r, timeout=30))['data']['user']['contributionsCollection']['contributionCalendar']
    return {'start': c['weeks'][0]['firstDay'], 'weeks': [sum(d['contributionCount'] for d in w['contributionDays']) for w in c['weeks']]}
if os.environ.get('GITHUB_TOKEN'): DATA.write_text(json.dumps(fetch()))
D = json.loads(DATA.read_text()); wk = np.array(D['weeks'], float); n = len(wk); total = int(wk.sum())

def strand(W, H, turns, vertical=False):
    """Two ribbons and one rung per week, splatted to a depth buffer. x runs through the year."""
    w, h = int(W*S), int(H*S); smooth = np.convolve(np.pad(np.sqrt(wk/wk.max()), 2, 'edge'), [.08,.22,.40,.22,.08], 'valid')
    amp = lambda t: (.20+.80*np.interp(t, (np.arange(n)+.5)/n, smooth))*(H/2-26)
    tone = np.zeros(w*h, np.float32); dep = np.full(w*h, -9e9, np.float32); red = np.zeros(w*h, np.float32); mask = np.zeros(w*h, bool)
    def splat(x, y, z, s, r):
        i = (x*S).astype(int); j = ((y+H/2)*S).astype(int); ok = (i>=0)&(i<w)&(j>=0)&(j<h); k = (j*w+i)[ok]; o = np.argsort(z[ok], kind='stable')
        k, zz, ss, rr = k[o], z[ok][o], s[ok][o], r[ok][o]; b = np.full(w*h, -9e9, np.float32); b[k] = zz; ts = np.zeros(w*h, np.float32); ts[k] = ss; rs = np.zeros(w*h, np.float32); rs[k] = rr
        m = b > dep; dep[m] = b[m]; tone[m] = ts[m]; red[m] = rs[m]; mask[m] = True
    hot = np.clip((wk-np.percentile(wk[wk>0], 72))/8, 0, 1)
    for i in range(n):                                # rungs: red in the busiest weeks
        t = (i+.5)/n; a = 2*np.pi*turns*t; A = float(amp(t)); k, v = np.meshgrid(np.linspace(0,1,700), np.linspace(-1,1,40))
        y0, z0, y1, z1 = A*np.cos(a), A*np.sin(a), A*np.cos(a+2.6), A*np.sin(a+2.6); hw = W/n*.27
        z = z0+(z1-z0)*k; splat((t*W+v*hw).ravel(), (y0+(y1-y0)*k).ravel(), (z-6).ravel(), (.86-.42*(v+1)/2-.12*(z<0)).ravel(), np.full(k.size, hot[i]))
    t, f = np.meshgrid(np.linspace(0,1,5200), np.linspace(-1,1,110))
    for off in (0, 2.6):                              # ribbons, thicker where the year was busier
        a = 2*np.pi*turns*t+off; A = amp(t); y, z = A*np.cos(a), A*np.sin(a); th = 8+.085*A
        nz = np.sqrt(1-f**2*.98); s = (.20+.85*np.clip(-f*.62+nz*.62, 0, 1))*(.62+.38*np.sin(a))
        splat((t*W).ravel(), (y+f*th).ravel(), (z+nz*th).ravel(), s.ravel(), (.75*np.interp(t, (np.arange(n)+.5)/n, hot)*(np.sin(a*.5+1) > .55)).ravel())
    return ink(tone.reshape(h,w), mask.reshape(h,w), red.reshape(h,w), 17, .75)
label = f'{total} GitHub contributions in the last 12 months, drawn as a DNA strand that swells in busy weeks'
W, H = 1200, 400; b = paper(W, H, [(0,0,1200,316)], seed=61)+image(strand(1200, 290, 5), 0, 13, 1200, 290)
b += lines([f'{total} CONTRIBUTIONS IN 12 MONTHS'], 64, 367, 22)+lines(['WIDER MEANS BUSIER'], 1136, 367, 22, right=True)
svg('activity.svg', W, H, label, b)
W, H = 640, 420; b = paper(W, H, [(0,0,640,300)], seed=62)+image(strand(640, 260, 3), 0, 20, 640, 260)
b += lines([f'{total} CONTRIBUTIONS IN 12 MONTHS'], 40, 370, 27)
svg('mobile/activity.svg', W, H, label, b)
