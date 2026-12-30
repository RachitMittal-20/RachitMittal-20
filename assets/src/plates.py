"""plates.py - prints the project plates, link tabs, field notes and phone hero for the profile README.
Run: python assets/src/plates.py            (everything)
     python assets/src/plates.py trident    (one plate)"""
import sys
from kit import *
SW, SH = 640, 520                                     # every specimen is drawn on this canvas, in SVG units
yy, xx = np.mgrid[0:int(SH*S), 0:int(SW*S)].astype(np.float32)/S; X, Y = xx-SW/2, yy-SH/2
im = lambda idx, cls='', st='': image(idx, 0, 0, SW, SH, f'class="{cls}" style="{st}"')
hand = lambda n, a, b: (np.mod(a, n) < b)             # repeating marks

# ---------------- specimens: each returns (svg layers, css) ----------------
def invoice():                                        # three documents that slide together and line up
    R, sc = camera(-32, 38), 92; css = ''; body = ''
    for k, (name, y) in enumerate((('a', -1.05), ('b', 0), ('c', 1.05))):
        f = lambda p: box(p, (0, y, 0), (1.45, .035, 1.9), .02)
        t, m, P, N = render(f, SW, SH, sc, R); u, v = P[...,0], P[...,2]; top = m & (N[...,1] > .7)
        row = np.floor((v+1.9)/.19); rows = (np.mod(v+1.9, .19) < .075) & (row > 5) & (row < 17)
        text = rows & (((u > -1.15) & (u < -1.15+.55+.5*np.abs(np.sin(row*2.3+k)))) | ((u > .35) & (u < .62)) | ((u > .85) & (u < 1.15)))
        head = (v > -1.65) & (v < -1.38) & (u > -1.15) & (u < -.1+.25*k)
        rule = ((np.abs(v+1.12) < .014) | (np.abs(v-1.42) < .014)) & (np.abs(u) < 1.15)
        t = np.where(top, .80+.1*np.sin(u*2+k), t*.8); t = np.where(top & (text | head | rule), .02, t)
        bad = top & (np.abs(row-11) < .5) & (np.abs(u) < 1.22)   # the line that does not match
        red = np.where(bad & ~text, 1., 0) if k == 2 else np.zeros_like(t)
        body += im(ink(t, m, red, 11+k, .7), 'doc '+name)
    dx, dy = project((0, .62, 0), R, sc)
    css = f'''.doc{{animation:9s cubic-bezier(.6,0,.3,1) infinite}}.a{{animation-name:da}}.c{{animation-name:dc}}
@keyframes da{{0%,12%,88%,100%{{transform:none}}38%,62%{{transform:translate({dx:.0f}px,{dy:.0f}px)}}}}
@keyframes dc{{0%,12%,88%,100%{{transform:none}}38%,62%{{transform:translate({-dx:.0f}px,{-dy:.0f}px)}}}}'''
    return body, css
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
def football():                                       # truncated icosahedron; the pattern turns under fixed light
    r = np.hypot(X, Y)/186; m = r < 1; z = np.sqrt(np.clip(1-r**2, 0, 1)); n = np.stack([X/186, -Y/186, z], -1)
    g = (1+5**.5)/2; ico = np.array([(0,s,u*g) for s in (1,-1) for u in (1,-1)]); ico = np.concatenate([ico, np.roll(ico,1,1), np.roll(ico,2,1)])/np.hypot(1, g)
    hexa = np.array([ico[i]+ico[j]+ico[k] for i in range(12) for j in range(i) for k in range(j) if min(ico[i]@ico[j], ico[j]@ico[k], ico[i]@ico[k]) > .4]); hexa /= np.linalg.norm(hexa, axis=1, keepdims=True)
    A = (camera(20, 24)).astype(float); f = np.concatenate([ico*1.0265, hexa])@A.T
    d = n@f.T; o = np.sort(d, -1); best = d.argmax(-1); seam = (o[...,-1]-o[...,-2]) < .012
    pent = best < 12; front = int(np.argmax(f[:12, 2])); t = np.where(pent, .05, .97); t = np.where(seam, 0, t)
    ball = ink(np.where(best == front, .97*(~seam), t), m, np.where(best == front, 1., 0), 21, 0)
    lam = np.clip(n@(np.array([-.5,.62,.6])/1.0), 0, 1); grain = rank(np.random.default_rng(4), *r.shape, 1.6)
    shade = np.where(m & (grain > .10+1.05*lam**.8), 2, 0); glint = np.where(m & (grain < .40) & ~(best == front) & pent & (lam > .72), 1, 0)
    halo = ink(np.full_like(r, .6), (r > 1.0) & (r < 1.02), None, 8, 1.6)
    arc = 'M-20 470C140 60 470 10 700 190'
    return (f'<path d="{arc}" fill="none" stroke="{RED}" stroke-width="3" stroke-dasharray="3 13" stroke-linecap="round" class="arc"/>'
            + im(ball, 'ball')+im(shade)+im(glint)+im(halo)), '''.ball{transform-origin:320px 260px;animation:ball 24s linear infinite}@keyframes ball{to{transform:rotate(360deg)}}
.arc{animation:arc 3s linear infinite}@keyframes arc{to{stroke-dashoffset:-64}}'''
def plan():                                           # walls stand up out of the drawing while a cut line sweeps
    R, sc, hh = camera(-38, 42), 74, .42
    walls = [(-2.4,-1.9,2.4,-1.9),(2.4,-1.9,2.4,-.9),(2.4,-.2,2.4,1.9),(2.4,1.9,-.4,1.9),(-1.2,1.9,-2.4,1.9),(-2.4,1.9,-2.4,-1.9),(-.3,-1.9,-.3,-1.0),(-.3,-.3,-.3,.35),(-2.4,.35,-1.5,.35),(-.8,.35,.7,.35),(1.4,.35,2.4,.35),(.9,.35,.9,1.0)]
    def f(p):
        d = box(p, (0,-.06,0), (2.75,.05,2.25), .02)
        for x0,z0,x1,z1 in walls: d = np.minimum(d, box(p, ((x0+x1)/2,hh,(z0+z1)/2), (abs(x1-x0)/2+.075,hh,abs(z1-z0)/2+.075)))
        return d
    t, m, P, N = render(f, SW, SH, sc, R, light=(-.65,.75,.35), centre=(0,.2,0)); u, y, v = P[...,0], P[...,1], P[...,2]
    floor = m & (y < .02) & (N[...,1] > .7); lines_ = floor & ((np.mod(u, .5) < .03) | (np.mod(v, .5) < .03)); t = np.where(lines_, t*.25, t)
    t = np.where((y > 2*hh-.02) & (N[...,1] > .7), 1.05, t); room = floor & (u > -.22) & (u < 2.32) & (v > -1.82) & (v < .27)
    a, b = project((-2.9,.95,0), R, sc), project((2.9,.95,0), R, sc); s0, s1 = project((0,0,-2.4), R, sc), project((0,0,2.4), R, sc)
    cut = f'<g transform="translate(320 275)"><path class="cut" d="M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}" stroke="{RED}" stroke-width="3"/></g>'
    return im(ink(t, m, np.where(room, .95, 0), 31, .7))+cut, f'.cut{{animation:cut 7s ease-in-out infinite alternate}}@keyframes cut{{from{{transform:translate({s0[0]:.0f}px,{s0[1]:.0f}px)}}to{{transform:translate({s1[0]:.0f}px,{s1[1]:.0f}px)}}}}'
def vials():                                          # five sample tubes, filled to different levels
    R, sc = camera(-24, 16), 78; xs = [-2.3,-1.15,0,1.15,2.3]; lv = [.35,-.25,.75,.05,-.6]
    def f(p):
        d = np.minimum(box(p, (0,-1.72,0), (3.0,.12,.72), .04), np.maximum(box(p, (0,.10,0), (3.0,.07,.60), .03), -np.min([np.hypot(p[:,0]-x, p[:,2])-.44 for x in xs], 0)))
        for x in (-2.9,2.9): d = np.minimum(d, box(p, (x,-.8,0), (.07,.95,.5), .02))
        for x in xs: d = np.minimum(d, np.minimum(cyl(p, (x,.0,0), .37, 1.55, .3), cyl(p, (x,1.62,0), .43, .24, .05)))
        return d
    t, m, P, N = render(f, SW, SH, sc, R, light=(-.7,.5,.6)); u, y = P[...,0], P[...,1]; red = np.zeros_like(t)
    for x, l in zip(xs, lv):
        g = m & (np.hypot(P[...,0]-x, P[...,2]) < .385) & (y < 1.38) & (y > -1.58); nx = N[...,0]
        t = np.where(g, np.where(y < l, .30+.6*np.clip(-nx+.55,0,1), .16+.75*(np.abs(nx+.55) < .13)+.45*(np.abs(nx) > .93)), t)
        t = np.where(g & (np.abs(y-l) < .03), 1, t); red = np.where(g & (y < l), 1., red)
        t = np.where(g & (y > l+.08) & (nx > .05) & (nx < .5) & (np.mod(y, .24) < .05), .95, t)
    B = ''; rng = np.random.default_rng(2)
    for x, l in zip(xs, lv):
        for j in range(4):
            c = project((x+rng.uniform(-.16,.16), -1.35, .3), R, sc); top = project((0, l+1.25, 0), R, sc)[1]
            B += f'<circle class="bub" style="--t:{top:.0f}px;animation-delay:-{rng.uniform(0,5):.1f}s;animation-duration:{rng.uniform(3.2,5.5):.1f}s" cx="{320+c[0]:.0f}" cy="{260+c[1]:.0f}" r="{rng.uniform(2,4.2):.1f}" fill="{CREAM}"/>'
    return im(ink(t, m, red, 41, .6))+B, '.bub{animation:bub 4s linear infinite}@keyframes bub{0%{opacity:0;transform:none}15%,85%{opacity:1}100%{opacity:0;transform:translateY(var(--t))}}'
def core():                                           # a stack of documents; the retrieved chunk slides out
    R, sc = camera(-36, 28), 84; rng = np.random.default_rng(5); off = rng.uniform(-.10,.10,(15,2)); body = ''
    def slab(ks):
        return lambda p: np.min([box(p, (off[k,0],-1.75+k*.25,off[k,1]), (1.65,.088,1.25), .02) for k in ks], 0)
    for ks, cls in ((range(0,8),''), ([8],'chunk'), (range(9,15),'')):
        t, m, P, N = render(slab(ks), SW, SH, sc, R); top = m & (N[...,1] > .7); u, v = P[...,0], P[...,2]
        r = np.floor(v/.2); tx = top & (np.mod(v,.2) < .08) & (np.abs(u) < 1.0+.35*np.sin(r*2.7)) & (np.abs(v) < 1.0)
        t = np.where(tx, .03, np.where(top, .92, t*np.where(np.mod(np.floor(P[...,1]/.25+7),3) == 1, .75, 1.1)))
        body += im(ink(t, m, np.ones_like(t) if cls else None, 51+len(ks), .7), cls)
    dx, dy = project((0,0,1.5), R, sc)
    return body, f'.chunk{{animation:chunk 7s cubic-bezier(.6,0,.2,1) infinite}}@keyframes chunk{{0%,10%,95%,100%{{transform:none}}35%,70%{{transform:translate({dx:.0f}px,{dy:.0f}px)}}}}'

# ---------------- plates ----------------
PLATES = [
 ('trident','01',['TRIDENT','ORACLE'],'450+','UNIT TESTS',['READS A VENDOR INVOICE, CHECKS IT','AGAINST WHAT WAS ORDERED AND WHAT','ARRIVED, THEN POSTS IT OR FLAGS IT.'],'NEXT.JS / FASTAPI / POSTGRES / GEMINI',invoice),
 ('engine','02',['ENGINE','TWIN'],'685','AUTOMATED TESTS',['PREDICTS THE REMAINING LIFE OF 20','SIMULATED TURBOFANS, LIVE, ON A 3D','ENGINE YOU CAN LOOK INSIDE.'],'C# / .NET / ONNX / REACT / THREE.JS',turbofan),
 ('worldcup','03',['WORLD CUP','PREDICTOR'],'0.890','LOG LOSS VS 0.917 FOR ELO',['A DIXON-COLES MODEL ON 49,519','MATCHES, BACKTESTED OVER 17 SEASONS','WITHOUT SEEING THE FUTURE.'],'PYTHON / FASTAPI / NEXT.JS',football),
 ('atrium','04',['ATRIUM','V2'],'50','PDF TEST FIXTURES',['TURNS A FLOOR PLAN INTO A 3D MODEL','YOU CAN EDIT, MEASURE AND WALK','THROUGH. FILES STAY IN YOUR BROWSER.'],'TYPESCRIPT / THREE.JS / WASM',plan),
 ('strongpath','05',['STRONG','PATH'],'7','STAGE TESTING PIPELINE',['RUNS WORKPLACE HEALTH TESTING FROM','SCHEDULING TO RESULTS, WITH A','PRIVATE PORTAL FOR EACH CLIENT.'],'NEXT.JS / SUPABASE / ROW LEVEL SECURITY',vials),
 ('ragforge','06',['RAG','FORGE'],'6','QUALITY METRICS PER ANSWER',['ANSWERS QUESTIONS FROM PRIVATE','DOCUMENTS, THEN SCORES HOW FAR','EACH ANSWER CAN BE TRUSTED.'],'FASTAPI / LANGCHAIN / CHROMADB',core)]
def plate(i):
    key, no, name, stat, cap, desc, stack, spec = PLATES[i]; art, css = spec(); label = f"{' '.join(name).title()}: {' '.join(desc).capitalize()} {stat} {cap.lower()}."
    flip = i % 2; big = 100
    fit = [min(width(n, big*1.45, DIDONE)*.60, 500) for n in name]
    W, H = 1200, 520; px = 0 if flip else 600; tx = 664 if flip else 40        # specimen side alternates down the page
    pan = [(0,0,560,400),(120,400,470,520)] if flip else [(640,0,1200,400),(730,400,1080,520)]
    dc = [(500,400,66)] if flip else [(700,400,66)]
    b = paper(W, H, pan, dc, [(20,430,84,515) if flip else (1116,430,1180,515)], seed=60+i)+grid(*pan[0])
    b += f'<g transform="translate({-30 if flip else 590} -4)">{art}</g>'
    b += lines([f'FIG. {no}'], tx, 48, 18)+f'<path d="M{tx+96} 42H{tx+470}" stroke="{INK}" stroke-opacity=".5"/>'
    b += title(name[0], tx-3, 168, 145, INK, fit[0])+title(name[1], tx-3, 290, 145, RED, fit[1])
    b += lines(desc, tx, 336, 18, 26)+title(stat, tx-2, 470, 76, INK)
    sw = width(stat, 76, DIDONE)*.66; b += lines([cap], tx+sw+18, 446, 17)+lines([stack], tx+sw+18, 470, 15.5)
    svg(f'plate-{no}-{key}.svg', W, H, label, b, css)
    W, H = 640, 860; b = paper(W, H, [(60,0,640,400),(180,400,520,456)], [(92,392,58)], [], seed=80+i)+grid(60,0,640,400)
    b += f'<g transform="translate(16 -26) scale(.98)">{art}</g>'
    fm = [min(f*1.0, 560) for f in fit]
    b += lines([f'FIG. {no}'], 82, 40, 24, fill=CREAM)+title(name[0], 32, 582, 145, INK, fm[0])+title(name[1], 32, 700, 145, RED, fm[1])
    b += title(stat, 32, 812, 92, INK); sw = width(stat, 92, DIDONE)*.66
    b += lines([cap], 32+sw+18, 780, min(25, (560-sw)/width(cap, 1)))+lines([stack], 32+sw+18, 811, min(21, (560-sw)/width(stack, 1)))
    svg(f'mobile/plate-{no}-{key}.svg', W, H, label, b, css)

def tab(name, text, sub, dark):                       # link tabs under the hero
    W, H = 400, 96; c = CREAM if dark else INK
    b = paper(W, H, [], [], [], dark, 90+len(name)); b += title(text, 22, 64, 58, RED if dark else INK)
    b += lines([sub], W-52, 57, 14, fill=c, right=True)+f'<path d="M{W-38} 60l17 -17m-14 0h14v14" stroke="{RED}" stroke-width="3" fill="none"/>'
    svg(f'link-{name}.svg', W, H, f'{text.title()}: {sub.lower()}', b)

RULES = [('THE DATABASE IS THE SECURITY BOUNDARY.','ROW LEVEL SECURITY OVER HAND-ROLLED CHECKS.'),('FEWER MOVING PARTS.','A POSTGRES QUEUE BEFORE REDIS OR CELERY.'),
         ('MEASURE, THEN OPTIMISE.','EVERY SPEED CLAIM HAS A BEFORE AND AFTER.'),('PURE CORE, TESTED HARD.','NO I/O IN CORE LOGIC, SO EDGE CASES GET TESTED.')]
RECORD = [('2026','DORITECH, SOFTWARE TRAINEE'),('2026','NILE TECHNOLOGIES, FULL-STACK INTERN'),('2ND','BID2CODE HACKATHON'),('TOP 5','BOTVERSE, OF 62 TEAMS')]
TOOLS = ['TYPESCRIPT','PYTHON','NEXT.JS','REACT','FASTAPI','POSTGRES','THREE.JS','LANGCHAIN','DOCKER']
def notes():
    def rules(x, y, k, step):
        o = ''
        for i, (a, c) in enumerate(RULES):
            o += title(str(i+1), x, y+i*step+k*22, k*54, RED)+lines([a], x+k*52, y+i*step, k*18, fill=CREAM)+lines([c], x+k*52, y+i*step+k*25, k*15, fill='#B9AE9F')
        return o
    def record(x, y, k, step, c=INK): return ''.join(title(a, x, y+i*step, k*34, RED)+lines([t], x+k*92, y+i*step-k*2, k*16, fill=c) for i, (a, t) in enumerate(RECORD))
    W, H = 1200, 560; b = paper(W, H, [(560,0,1200,560)], [(560,470,44)], [], seed=70)+grid(560,0,1200,560)
    b += title('FIELD', 37, 150, 145, INK, 300)+title('NOTES', 37, 270, 145, RED, 300)+record(40, 336, 1, 38)
    b += lines(['   '.join(TOOLS[:4]), '   '.join(TOOLS[4:7]), '   '.join(TOOLS[7:])], 40, 492, 15, 23)
    b += lines(['HOW I BUILD'], 628, 48, 18, fill=CREAM)+rules(626, 128, 1.1, 112)
    svg('field-notes.svg', W, H, 'Field notes: how I build, record and tools', b)
    W, H = 640, 1240; b = paper(W, H, [(0,640,640,1240)], [(560,640,54)], [], seed=71)+grid(0,640,640,1240)
    b += title('FIELD', 32, 150, 145, INK, 330)+title('NOTES', 32, 270, 145, RED, 330)+record(34, 344, 1.28, 50)
    b += lines(['  '.join(TOOLS[:4]), '  '.join(TOOLS[4:7]), '  '.join(TOOLS[7:])], 34, 552, 20, 30)
    b += lines(['HOW I BUILD'], 34, 700, 24, fill=CREAM)+rules(34, 775, 1.14, 122)
    svg('mobile/field-notes.svg', W, H, 'Field notes: how I build, record and tools', b)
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
    want = sys.argv[1:]
    for i, p in enumerate(PLATES):
        if not want or p[0] in want: plate(i)
    if not want or 'rest' in want:
        tab('linkedin','LINKEDIN','RACHIT MITTAL',0); tab('email','EMAIL','SAY HELLO',1); tab('repos','ALL WORK','REPOSITORIES',0)
        notes(); phone_hero()
