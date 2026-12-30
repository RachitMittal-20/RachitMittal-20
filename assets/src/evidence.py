"""evidence.py - prints the four evidence plates and the phone hero for the profile README.
Each plate makes one claim in its headline and proves it in the picture; numbers come from evidence.json.
Run: python assets/src/evidence.py"""
import json
from kit import *
DATA = json.loads((HERE/'evidence.json').read_text())
SW, SH = 640, 520                                     # canvas for the turbofan drawing
yy, xx = np.mgrid[0:int(SH*S), 0:int(SW*S)].astype(np.float32)/S; X, Y = xx-SW/2, yy-SH/2
im = lambda idx, cls='', st='': image(idx, 0, 0, SW, SH, f'class="{cls}" style="{st}"')
GREY = '#B9AE9F'

def turbofan():                                       # nacelle stays lit from one side while the fan turns
    r, a = np.hypot(X, Y), np.arctan2(Y, X); L = np.cos(a+2.25)      # light from the upper left
    rn = (r-207)/36; nac = np.abs(rn) < 1
    t = np.clip(.42+.55*(np.sin(np.arcsin(np.clip(rn,-1,1)))*L*.95)+.28*np.sqrt(np.clip(1-rn**2,0,1)), 0, 1)
    t = np.where(np.abs(r-196) < 1.6, 0, t); bolts = (np.abs(r-224) < 3.4) & (np.abs(np.mod(a*24/np.pi, 1)-.5) < .10); t = np.where(bolts, 0, t)
    case = im(ink(t, nac, None, 5, 1.))
    n = 20; q = np.mod(a*n/(2*np.pi)+1.15*(r/172)**1.4, 1); fan = (r < 172)
    blade = np.clip(.98-1.02*q, 0, 1)*(.55+.45*r/172); blade = np.where(q > .90, 0, blade)
    red = np.where(np.floor(np.mod(a*n/(2*np.pi)+1.15*(r/172)**1.4, n)) == 3, 1., 0)     # one failing blade
    hub = r < 50; sp = np.abs(np.mod(a/(2*np.pi)+r/62, 1)-.5) < .13
    blade = np.where(hub, np.where(sp & (r > 7), .02, .93), blade); blade = np.where(np.abs(r-51) < 2.5, 0, blade)
    disc = im(ink(blade, fan, red*(~hub), 6, 0), 'fan')
    shade = ink(np.zeros_like(r), fan & (rank(np.random.default_rng(9), *r.shape, 1.3) < np.clip(.36-.5*L*r/172, 0, .8)), None, 9, 0)
    return disc+im(shade)+case, '.fan{transform-origin:320px 260px;animation:fan 16s linear infinite}@keyframes fan{to{transform:rotate(360deg)}}'

def ball(red):                                        # one small football, drawn large and scaled down
    n = 150; b, a = np.mgrid[0:n, 0:n].astype(np.float32); x, y = (a-n/2+.5)/(n/2-3), (b-n/2+.5)/(n/2-3); r = np.hypot(x, y); m = r < 1
    z = np.sqrt(np.clip(1-r**2, 0, 1)); N = np.stack([x, -y, z], -1); g = (1+5**.5)/2
    ico = np.array([(0,s,u*g) for s in (1,-1) for u in (1,-1)]); ico = np.concatenate([ico, np.roll(ico,1,1), np.roll(ico,2,1)])/np.hypot(1, g)
    d = np.sort(N@(ico@camera(20, 24).astype(float).T).T, -1)[...,-1]          # nearest pentagon centre
    t = np.where(d > .925, 0, .35+.75*np.clip(N@np.array([-.5,.62,.6]), 0, 1))
    i = ink(t, m, np.ones_like(t) if red else None, 5+red, 0); i[m & (r > .93)] = 3 if red else 1
    return png(i)

# ---------------- the four figures: each fills a black band of w x h and returns (svg, css) ----------------
def fig_atrium(w, h, small):                          # one dimension line, measured wrongly and then correctly
    m, y, a = (44, 235, 74) if small else (96, 205, 150); k = 21 if small else 20; H = 34 if small else 46
    R = camera(0, 34); sc = 100; ww = w-2*m                                    # the wall being measured
    f = lambda p: box(p, (0,0,0), (ww/2/sc, .16, .26), .01)
    t, mk, P, N = render(f, w, 150, sc, R); u, v = P[...,0], P[...,2]; top = N[...,1] > .7
    hatch = top & (np.mod(u+v, .16) < .035); wall = ink(np.where(hatch, .05, np.where(top, .85, t*.7)), mk, None, 3, .5)
    o = image(wall, 0, 26 if small else 14, w, 150)
    o += f'<path d="M{m} {y-70}V{y+118}M{w-m} {y-70}V{y+118}" stroke="{CREAM}" stroke-opacity=".5"/>'
    tri = lambda x, s: f'M{x} {y}l{s*a} {-H/2}v{H}z'
    o += f'<path class="tip" d="{tri(m,1)}{tri(w-m,-1)}" fill="{CREAM}"/><path d="M{m+a} {y}H{w-m-a}" stroke="{CREAM}" stroke-width="3"/>'
    br = lambda x0, x1, yy_, c: f'<path d="M{x0} {yy_-10}v20M{x1} {yy_-10}v20M{x0} {yy_}H{x1}" stroke="{c}" stroke-width="4" fill="none"/>'
    lab = lambda s, yy_, c: f'<path fill="{c}" d="{path(s, w/2-width(s,k)/2, yy_, k)}"/>'
    o += br(m+a, w-m-a, y+56, GREY)+lab('WHAT IT MEASURED', y+86, GREY)
    o += f''+br(m, w-m, y+118, RED)+lab('THE REAL LENGTH', y+148, RED)
    if not small: o += lines(['ARROWS ENLARGED'], w-m-20, y+94, 15, fill=GREY, right=True)
    return o, f'.tip{{animation:tip 4s ease-in-out infinite}}@keyframes tip{{0%,25%,100%{{fill:{CREAM}}}50%,80%{{fill:{RED}}}}}'     # the missed arrowheads blink red
def fig_worldcup(w, h, small):                        # every season: Elo in cream, the model in red, lower is better
    S_ = DATA['worldcup']['seasons']; m = 34 if small else 84; D = 26 if small else 40; step = (w-2*m)/(len(S_)-1); k = 21 if small else 17
    y = lambda v: 84+(.99-v)/(.99-.785)*(h-84-84); o = f'<defs><image id="e" width="{D}" height="{D}" href="{ball(0)}"/><image id="r" width="{D}" height="{D}" href="{ball(1)}"/></defs>'
    for v in (.80,.85,.90,.95): o += f'<path d="M{m-20} {y(v):.0f}H{w-m+20}" stroke="{CREAM}" stroke-opacity=".12"/>'
    css = '.r{transform-box:fill-box;transform-origin:center;animation:roll 14s linear infinite}@keyframes roll{to{transform:rotate(360deg)}}'     # balls roll in place; data never moves
    for i, (yr, e, d) in enumerate(S_):
        x = m+i*step; o += f'<path d="M{x:.0f} {y(e):.0f}V{y(d):.0f}" stroke="{RED}" stroke-width="3"/><use href="#e" x="{x-D/2:.1f}" y="{y(e)-D/2:.1f}"/>'
        o += f'<g class="r"><use href="#r" x="{x-D/2:.1f}" y="{y(d)-D/2:.1f}"/></g>'
        if i % (4 if small else 2) == 0: o += f'<path fill="{GREY}" d="{path(str(yr), x-width(str(yr),k)/2, h-22, k)}"/>'
    ky = 38; o += f'<use href="#r" x="{m-16}" y="{ky-D/2-6}"/>'+lines(['MY MODEL'], m-16+D+10, ky, k+2, fill=CREAM)
    x2 = m-16+D+10+width('MY MODEL', k+2)+30; o += f'<use href="#e" x="{x2:.0f}" y="{ky-D/2-6}"/>'+lines(['ELO RATINGS'], x2+D+10, ky, k+2, fill=CREAM)
    if not small: o += lines(['ERROR PER SEASON, LOWER IS BETTER'], w-m+20, ky, k+2, fill=GREY, right=True)
    return o, css
def crates():                                         # 12 crates; the front three on top are the ones in dispute
    R, sc = camera(-34, 30), 62; pos = [((x-1)*.96, y_*.80, (z-.5)*.96) for y_ in (0,1) for z in (0,1) for x in (0,1,2)]; W_, H_ = 340, 270
    def layer(ps, red):
        f = lambda p: np.min([box(p, c, (.44,.36,.44), .03) for c in ps], 0)
        t, m, P, N = render(f, W_, H_, sc, R, centre=(0,.40,0)); a = np.abs(N).argmax(-1); u = np.where(a == 0, P[...,2], P[...,0])+.48+.96*3+(0 if red is None else 0)
        v = np.where(a == 1, P[...,2]+.48, P[...,1]+.40); fu, fv = np.mod(u, .96)-.48, np.mod(v, .96 if False else .80)-.40
        plank = np.where(a == 1, np.abs(np.mod(P[...,0]+.48, .24)-.12) > .108, np.abs(np.mod(fv+.40, .24)-.12) > .106); return ink(np.where(plank, .04, t*1.12), m, np.ones_like(t) if red else None, 9 if red else 8, .45), m
    base, _ = layer(pos[:9], None); top, mt = layer(pos[9:], True); topc, _ = layer(pos[9:], None)
    from scipy.ndimage import binary_dilation, binary_erosion
    edge = binary_dilation(mt, iterations=2) & ~binary_erosion(mt, iterations=1); b, a = np.mgrid[0:mt.shape[0], 0:mt.shape[1]]
    ghost = np.where(edge & (np.mod(a+b*.6, 15) < 9), 3, 0)
    return base, top, topc, ghost, W_, H_
CR = crates()
def fig_trident(w, h, small):                         # ordered, arrived, billed: the red three never came
    base, red, cream, ghost, cw, ch = CR; o = ''; k = 24 if small else 22; z = .60 if small else 1.02
    for i, (n, l, tops) in enumerate((('12','ORDERED',cream),('9','ARRIVED',ghost),('12','BILLED',red))):
        cx = w*(i+.5)/3 if small else w*(.18+.32*i); x, y = cx-cw*z/2, 40 if small else 0
        o += f'<g transform="translate({x:.0f} {y}) scale({z})">'+image(base,0,0,cw,ch)+image(tops,0,0,cw,ch,'class="due"' if i == 2 else '')+'</g>'
        ny = h-(70 if small else 34); nw = width(n, 66, DIDONE)*.7; lw = width(l, k); full = nw+14+lw
        if small: o += title(n, cx-nw/2, ny, 78, RED if i == 1 else CREAM, nw)+f'<path fill="{CREAM}" d="{path(l, cx-lw/2, ny+38, k)}"/>'
        else: o += title(n, cx-full/2, ny, 66, RED if i == 1 else CREAM, nw)+lines([l], cx-full/2+nw+14, ny, k, fill=CREAM)
    return o, '.due{animation:due 4s ease-in-out infinite}@keyframes due{0%,30%,100%{transform:none}55%,75%{transform:translateY(-22px)}}'
def fig_engine(w, h, small):                          # typical error shrinking across three models
    art, css = turbofan(); rows = DATA['engine']['rmse']; o = ''; k = 24 if small else 20; rng = np.random.default_rng(6)
    x0 = 40 if small else 480; full = w-x0-(130 if small else 150); y0 = 205 if small else 50; st = 84 if small else 96; bh = 32 if small else 38
    o += f'<g transform="translate({w/2-160 if small else 24} {-8 if small else 0}) scale({.5 if small else .70})">{art}</g>' if not small else f'<g transform="translate({w-322} -26) scale(.53)">{art}</g>'
    for i, (l, v) in enumerate(rows):
        bw = full*v/rows[0][1]; y = y0+i*st; n = np.random.default_rng(i); a = rank(n, int(bh*S), int(bw*S), 1.3); xx_ = np.linspace(0, 1, a.shape[1])[None]
        c = 3 if i == 2 else 1; o += lines([l], x0, y, k, fill=RED if i == 2 else GREY)+image(np.where(a > .10+.35*xx_, c, 0), x0, y+12, bw, bh)
        o += title(f'{v:.0f}', x0+bw+14, y+12+bh-1, 54 if small else 58, RED if i == 2 else CREAM)
    note = ['TYPICAL ERROR (RMSE) IN FLIGHT CYCLES,','100 SIMULATED TEST ENGINES']
    o += lines(note, x0, 45, 19, 27, GREY) if small and 0 else lines([' '.join(note)] if not small else note, x0, 347 if not small else h-46, 16 if not small else 20, 27, GREY)
    return o, css

# ---------------- plates: small project name, the claim, then the proof ----------------
PLATES = [('atrium','ATRIUM V2',['EVERY CHECK PASSED.','IT WAS STILL 7% WRONG.'],fig_atrium,400,420),
          ('worldcup','WORLD CUP PREDICTOR',['BEATS THE BASELINE','17 SEASONS OUT OF 17.'],fig_worldcup,400,440),
          ('trident','TRIDENT ORACLE, EXAMPLE ORDER',['BILLED FOR 12.','ONLY 9 ARRIVED.'],fig_trident,330,330),
          ('engine','ENGINE DIGITAL TWIN',['PREDICTION ERROR,','CUT FROM 45 TO 16.'],fig_engine,384,520)]
def plate(i):
    key, name, head, fig, fh, mh = PLATES[i]; label = f"{name.split(',')[0].title()}: {' '.join(head).capitalize()}"
    for small in (0, 1):
        W, top, size, m, fh_ = (640, 262, 96, 36, mh) if small else (1200, 256, 104, 64, fh); H = top+fh_
        r = min(1, (W-2*m)/max(width(t, size, DIDONE)*.66 for t in head))      # both lines share one squeeze
        b = paper(W, H, [(0, top, W, H)], seed=40+i+10*small)+lines([name], m, 48 if small else 46, 24 if small else 20)
        b += ''.join(title(t, m-3, (138 if small else 138)+j*(94 if small else 92), size, (INK, RED)[j], width(t, size, DIDONE)*.66*r) for j, t in enumerate(head))
        f, css = fig(W, fh_, small); svg(f'{"mobile/" if small else ""}proof-{key}.svg', W, H, label, b+f'<g transform="translate(0 {top})">{f}</g>', css)
def phone_hero():                                     # same strand as the hero, stacked for narrow screens
    a = np.array(Image.open(HERE/'strand.png')); idx = np.zeros(a.shape[:2], np.uint8)
    for i in (1, 2, 3): idx[(a[...,3] > 0) & (a[...,:3] == PAL[i*3:i*3+3]).all(-1)] = i
    W, H, tw, th = 640, 940, 720, 1240; s = png(idx)
    b = paper(W, H, [(230,396,640,640),(90,640,520,940)], [(545,625,96)], [], seed=77)+grid(230,396,640,640)+grid(90,640,520,940)
    use = ''.join(f'<use href="#s" y="{k*th}"/>' for k in (-2,-1,0,1))
    b = f'<defs><image id="s" width="{tw}" height="{th}" href="{s}"/><clipPath id="c"><rect y="396" width="640" height="560"/></clipPath></defs>'+b
    b += f'<g clip-path="url(#c)"><g transform="translate(335 660) rotate(24) scale(.66) translate({-tw/2} {-th/2})"><g class="turn">{use}</g></g></g>'
    b += lines(['FULL-STACK ENGINEER','LLM + RAG SYSTEMS'], 32, 44, 24, 33)+title('RACHIT', 28, 232, 175, INK, 582)+title('MITTAL', 28, 372, 175, RED, 582)
    svg('mobile/dna-hero.svg', W, H, 'Rachit Mittal, full-stack engineer building LLM and RAG systems', b, f'.turn{{animation:turn 26s linear infinite}}@keyframes turn{{to{{transform:translateY({th}px)}}}}')

if __name__ == '__main__':
    for i in range(4): plate(i)
    phone_hero()
