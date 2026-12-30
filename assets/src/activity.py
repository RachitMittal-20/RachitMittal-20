"""activity.py - prints a year of real GitHub contributions as a DNA strand.
The strand swells in busy weeks; the barcode under it gives each week's exact count.
Runs daily in .github/workflows/strand.yml, which supplies GITHUB_TOKEN. Without a token it reuses activity.json."""
import datetime as dt, json, os, urllib.request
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
day0 = dt.date.fromisoformat(D['start']); peak = int(wk.argmax()); active = int((wk > 0).sum())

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
def barcode(x, y, W, H, c):                           # one bar per week, exact height
    o = ''
    for i, v in enumerate(wk):
        q = max(2, v/wk.max()*H); o += f'<rect x="{x+i*W/n:.1f}" y="{y-q:.1f}" width="{W/n*.62:.1f}" height="{q:.1f}" fill="{RED if i == peak else c}"/>'
    return o
def months(x, y, W, size, c, step=1):
    o, last = '', None
    for i in range(n):
        m = (day0+dt.timedelta(days=7*i+3)); 
        if m.month != last and i < n-1 and (i or (m+dt.timedelta(days=21)).month == m.month):
            if (m.month-1) % step == 0: o += path(m.strftime('%b').upper(), x+i*W/n, y, size)
            last = m.month
    return f'<path fill="{c}" d="{o}"/>'
pk = (day0+dt.timedelta(days=7*peak)).strftime('%d %b').upper(); label = f'{total} GitHub contributions in the last 12 months, busiest in the week of {pk.title()} with {int(wk.max())}'
css = '@keyframes scan{from{transform:none}to{transform:translateX(var(--w))}}.scan{animation:scan 14s linear infinite alternate}'
W, H = 1200, 560; b = paper(W, H, [(0,150,1200,452)], [(1080,150,70)], [], seed=61)+grid(0,150,1200,452)
b += title(str(total), 37, 122, 118, RED)+lines(['CONTRIBUTIONS IN THE LAST 12 MONTHS.','THE STRAND SWELLS IN MY BUSIEST WEEKS.'], 60+width(str(total),118,DIDONE)*.66, 88, 18, 28)
b += image(strand(1120, 290, 5), 40, 156, 1120, 290)+f'<path class="scan" style="--w:1120px" d="M40 150V452" stroke="{CREAM}" stroke-opacity=".7"/>'
b += barcode(40, 512, 1120, 46, INK)+months(40, 538, 1120, 14, INK)
svg('activity.svg', W, H, label, b, css)
W, H = 640, 700; b = paper(W, H, [(0,200,640,470)], [(560,200,56)], [], seed=62)+grid(0,200,640,470)
b += title(str(total), 32, 130, 130, RED)+lines(['CONTRIBUTIONS','LAST 12 MONTHS'], 52+width(str(total),130,DIDONE)*.66, 84, 25, 36)
b += image(strand(600, 260, 3), 20, 205, 600, 260)+f'<path class="scan" style="--w:600px" d="M20 200V470" stroke="{CREAM}" stroke-opacity=".7"/>'
b += barcode(32, 590, 576, 90, INK)+months(32, 626, 576, 22, INK, 2)+lines([f'BUSIEST WEEK: {pk}, {int(wk.max())}'], 32, 670, 22)
svg('mobile/activity.svg', W, H, label, b, css)
