"""3D models of cars and people, rendered to pictures from many angles. All art is original."""
import numpy as np, io, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SS, PPU = 3, 5            # supersampling, pixels per world unit
PITCH = math.radians(17)
LIGHT = np.array([-.45, -.35, .82]); LIGHT = LIGHT / np.linalg.norm(LIGHT)
def png(im):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); return b.getvalue()
def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def mix(a, b, k): return tuple(int(x + (y - x) * k) for x, y in zip(a, b))

class Mesh:                # x forward, y left, z up
    def __init__(s): s.parts = []
    def prism(s, prof, y0, y1, col, inset=0, cols=None):
        """counter-clockwise (x, z) profile, extruded along y; inset narrows the top points"""
        zmax = max(p[1] for p in prof); f = []
        def P(p, side):
            k = inset if p[1] >= zmax - .01 else 0
            return (p[0], (y1 - k) if side else (y0 + k), p[1])
        n = len(prof)
        f.append(([P(p, 0) for p in prof], col)); f.append(([P(p, 1) for p in prof][::-1], col))
        for i in range(n):
            a, b = prof[i], prof[(i + 1) % n]
            f.append(([P(b, 0), P(a, 0), P(a, 1), P(b, 1)], (cols or {}).get(i, col)))
        s.parts.append(f)
    def box(s, x0, x1, y0, y1, z0, z1, col): s.prism([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, col)
    def quad(s, pts, col): s.parts[-1].append((pts, col))
    def render(s, ang, W, H, base, order=None, shadow=None, Z=1):
        """ang: heading relative to the view; 0 = seen from behind, clockwise"""
        a = math.radians(ang); im = Image.new('RGBA', (W * SS, H * SS)); d = ImageDraw.Draw(im); k = PPU * SS * Z
        ca, sa = math.cos(a), math.sin(a); cp, sp = math.cos(PITCH), math.sin(PITCH)
        def T(p):          # returns (right, up, depth)
            x, y, z = p; dep = x * ca + y * sa; r = x * sa - y * ca
            return r, z * cp + dep * sp, dep * cp - z * sp
        if shadow:
            sh = Image.new('L', im.size); L, B = shadow
            pts = [T((L * math.copysign(abs(math.cos(q)) ** .5, math.cos(q)), B * math.copysign(abs(math.sin(q)) ** .5, math.sin(q)), 0)) for q in np.linspace(0, 6.283, 40)]
            ImageDraw.Draw(sh).polygon([(W * SS / 2 + p[0] * k, base * SS - p[1] * k) for p in pts], fill=120)
            sh = sh.filter(ImageFilter.GaussianBlur(5)); im.paste((25, 18, 45, 255), (0, 0), sh); im.putalpha(sh)
            d = ImageDraw.Draw(im)
        parts = s.parts
        def dep(p): return np.mean([T(v)[2] for f in p for v in f[0]])
        parts = sorted(parts, key=lambda p: -dep(p)) if order is None else [parts[i] for i in order(T)]
        for p in parts:
            for pts, col in p:
                q = [T(v) for v in pts]; A = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
                if A <= 0: continue
                n = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[1])).astype(float); n /= np.linalg.norm(n) + 1e-9
                # the light follows the view, so the model is always readable
                nr = np.array([n[0] * sa - n[1] * ca, n[0] * ca + n[1] * sa, n[2]])
                l = .62 + .48 * max(0, float(nr @ LIGHT)); c = tuple(min(255, int(v * l)) for v in hexc(col))
                d.polygon([(W * SS / 2 + v[0] * k, base * SS - v[1] * k) for v in q], fill=c + (255,))
        return im.resize((W, H), Image.LANCZOS)

CARW, CARH, CARB = 290, 250, 170      # car picture size and the row of the ground point
def tank():
    m = Mesh(); G, D, K = '#6f8a4a', '#566d3a', '#2b2a30'
    for y in (-1, 1):
        lo, hi = sorted((y * 8, y * 14)); m.prism([(-20, 1), (-15, 0), (17, 0), (24, 5), (22, 9), (-23, 9), (-24, 5)], lo, hi, K)
        for x in (-15, -5, 5, 15):
            q = [(x + 3 * math.cos(t), y * 14.1, 4.5 + 3 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]; m.quad(q if y < 0 else q[::-1], '#8d8a99')
    m.prism([(-23, 6), (23, 6), (25, 9), (18, 13), (-23, 13)], -11, 11, G, inset=1)
    m.prism([(-12, 13), (9, 13), (6, 21), (-10, 21)], -8, 8, D, inset=2)
    m.box(7, 34, -1.6, 1.6, 15.5, 18.7, '#3d4a2c'); m.box(33, 38, -2.2, 2.2, 15, 19.2, K)
    def order(T):
        d = T((0, 1, 0))[2] - T((0, 0, 0))[2]; f = T((1, 0, 0))[2] - T((0, 0, 0))[2]
        t = [1, 2, 0] if d > 0 else [0, 2, 1]
        return t + ([5, 4, 3] if f > .05 else [3, 4, 5])
    return lambda ang, z=1: m.render(ang, CARW * z, CARH * z, CARB * z, order, (26, 15), z)

def car(col, kind='sedan'):
    """hyper, muscle, monster, hover, buggy and rod are the show cars"""
    if kind == 'tank': return tank()
    m = Mesh(); L, B, GL = 22, 10, '#33415f'
    R, up, tw = {'monster': (8.5, 9, 1.5), 'buggy': (6, 3, 1), 'rod': (5, 1, .5), 'hyper': (4.4, 0, .3)}.get(kind, (4.3, 0, 0))
    for x in (13, -13):
        for y in (-1, 1):
            r = R + (1.6 if kind == 'rod' and x < 0 else 0)
            if kind == 'hover':
                prof = [(x - 6, 1), (x + 6, 1), (x + 7, 3), (x - 7, 3)]; m.prism(prof, min(y * 4, y * 9), max(y * 4, y * 9), '#7dfcff'); continue
            prof = [(x + r * math.cos(q), r + r * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 13)[:-1]]
            m.prism(prof, min(y * (7.2 - tw), y * (10.6 + tw * 2)), max(y * (7.2 - tw), y * (10.6 + tw * 2)), '#1c1b22')
            hub = [(x + r * .5 * math.cos(q), y * (10.7 + tw * 2), r + r * .5 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 9)[:-1]]
            m.quad(hub if y < 0 else hub[::-1], '#ffd23f' if kind in ('hyper', 'rod', 'monster') else '#c9c6cf')
    top = {'van': 11, 'sport': 8, 'hatch': 10, 'hyper': 7.5, 'hover': 9, 'buggy': 8, 'rod': 9}.get(kind, 9.5)
    if kind == 'van': body = [(-L, 3), (L, 3), (L + 1, 7), (L - 2, 11), (-L, 11)]
    elif kind == 'sport': body = [(-L, 4), (-L + 1, 2.5), (L - 1, 2.5), (L + 2, 4.5), (L - 6, 8), (-L, 9)]
    elif kind == 'hyper': body = [(-L - 1, 5), (-L + 2, 1.8), (L, 1.8), (L + 4, 3), (6, 7.5), (-L - 1, 9)]
    elif kind == 'hover': body = [(-L, 6), (-L + 4, 3.5), (L - 4, 3.5), (L + 5, 5.5), (6, 9), (-L, 10)]
    elif kind == 'buggy': body = [(-L + 2, 5), (-L + 5, 3), (L - 5, 3), (L - 1, 6), (8, 8), (-L + 2, 8)]
    elif kind == 'rod': body = [(-L, 4), (-L + 1, 3), (L - 3, 3), (L - 2, 7.5), (4, 9), (-L, 9)]
    else: body = [(-L, 4.5), (-L + 1, 3), (L - 1, 3), (L + 1, 5), (L - .5, 8.5), (4, top), (-L, top)]
    lift = lambda p: [(x, z + up) for x, z in p]
    body = lift(body); m.prism(body, -B, B, col, inset=.8)
    P = m.parts[4]; zt = top - .6
    cab = {'van': [(-L, 11), (L - 2, 11), (L - 9, 20), (-L, 20)], 'sport': [(-15, zt), (9, zt - .6), (0, 13), (-9, 13)],
           'hyper': [(-14, zt), (8, zt - 1), (-1, 11.6), (-8, 11.6)], 'hover': [(-12, zt), (8, zt - .5), (0, 14), (-7, 14)],
           'hatch': [(-20, zt), (10, zt), (3, 17), (-16, 17)], 'muscle': [(-16, zt), (5, zt), (-2, 15), (-11, 15)],
           'rod': [(-17, zt), (0, zt), (-3, 16), (-16, 16)], 'monster': [(-6, zt), (9, zt), (4, 17), (-5, 17)]}.get(kind, [(-15, zt), (10, zt), (3, 16), (-10, 16)])
    cab = lift(cab); cols = {2: col, 0: col}
    if kind == 'van': cols[3] = col; cols[1] = GL
    if kind == 'buggy':
        for x0, x1 in ((-13, -11.5), (2, 3.5)):
            for y in (-7, 6): m.box(x0, x1, y, y + 1.4, 10, 19, '#3a3550')
        m.box(-14, 4, -7.5, 7.5, 19, 20.4, col); m.box(-9, -5, -5, 5, 10, 15, '#3a3550')
    else: m.prism(cab, -B + 1, B - 1, col if kind == 'van' else GL, inset=1.8, cols=cols)
    xr, zr = body[0][0], body[-1][1]; xf = max(p[0] for p in body); zf = [p[1] for p in body if p[0] == xf][0]
    for y in (-1, 1):
        a, b = sorted((y * 5.5, y * 9)); P.append(([(xr - .2, b, zr - 3), (xr - .2, a, zr - 3), (xr - .2, a, zr - 1), (xr - .2, b, zr - 1)], '#ff3b3b'))
        P.append(([(xf + .1, a, zf), (xf + .1, b, zf), (xf - 1.3, b, zf + 2.2), (xf - 1.3, a, zf + 2.2)], '#fff3b8'))
    P.append(([(xr - .2, 3, zr - 4.9), (xr - .2, -3, zr - 4.9), (xr - .2, -3, zr - 2.9), (xr - .2, 3, zr - 2.9)], '#f2efe6'))
    def stripe(c, i, ys):          # paint on the hood: top edge between two body points
        (xa, za), (xb, zb) = body[i], body[i + 1]
        for y in ys: P.append(([(xb, y, zb + .1), (xa, y, za + .1), (xa, y + 2, za + .1), (xb, y + 2, zb + .1)], c))
    def side(pts, c):
        for y in (-1, 1): q = [(x, y * (B + .06), z + up) for x, z in pts]; P.append((q if y < 0 else q[::-1], c))
    if kind == 'cop':
        m.box(-6, -1, -6, 0, 16, 18.6, '#ff3355'); m.box(-6, -1, 0, 6, 16, 18.6, '#3d7bff'); side([(-14, 5), (12, 5), (12, 7.5), (-14, 7.5)], '#ffd23f')
    if kind == 'taxi': m.box(-6, -1, -3.5, 3.5, 16, 19, '#fff7d6')
    if kind == 'sport': m.box(-L, -L + 4, -9, 9, 11.5, 12.6, '#231a33'); stripe('#fff7d6', 3, (-3.4, 1.4))
    if kind == 'hyper': m.box(-L - 2, -L + 3, -10, 10, 13, 14, '#1c1b22'); stripe('#1c1b22', 3, (-1,)); side([(-14, 3), (2, 3), (-4, 6), (-14, 6.6)], '#1c1b22')
    if kind == 'muscle': stripe('#1c1b22', 4, (-4.4, 2.4)); m.box(9, 15, -2.5, 2.5, 9, 11.4, '#1c1b22')
    if kind == 'monster': side([(-20, 5), (2, 4.6), (-3, 6), (14, 6.4), (-6, 7.2), (-2, 8.2), (-20, 8.6)][:3] + [(-20, 8.6)], '#ffd23f'); m.box(-5, 3, -6, 6, 17 + up, 19 + up, '#fff1c2')
    if kind == 'hover': side([(-18, 6), (14, 5.4), (14, 6.6), (-18, 7.6)], '#7dfcff'); m.box(-L - 1, -L + 2, -7, 7, 10, 15, '#fff7e6')
    if kind == 'rod':
        for x0, h in ((18, 5.2), (10, 8.6), (3, 5)): side([(x0, 3.4), (x0, 7.2), (x0 - h * 1.5, 5.4)], '#ffd23f')
        m.box(7, 14, -3.4, 3.4, 9, 13.5, '#c9c6cf'); m.box(8, 13, -2.4, 2.4, 13.5, 15.5, '#3a3550')
    def order(T):
        near = [i for i in range(4) if T((0, -1 if i % 2 == 0 else 1, 0))[2] - T((0, 0, 0))[2] < -.02]
        rest = list(range(5, len(m.parts)))
        if kind in ('buggy', 'rod', 'muscle', 'hyper', 'monster', 'hover'):
            c = lambda i: np.mean([T(v)[2] for f in m.parts[i] for v in f[0]])
            rest = sorted(rest, key=lambda i: -c(i)) if kind != 'buggy' else sorted([i for i in rest if i != 9], key=lambda i: -c(i)) + [9]
        return [i for i in range(4) if i not in near] + [4] + near + rest
    return lambda ang, z=1: m.render(ang, CARW * z, CARH * z, CARB * z, order, (24, 12), z)

def ramp():
    m = Mesh(); m.prism([(-26, 0), (26, 0), (26, 15)], -22, 22, '#ff8a3d')
    for x in (-16, -2, 12):
        z = lambda q: (q + 26) / 52 * 15 + .1
        for y in (-1, 1): q = [(x, 0, z(x)), (x - 8, y * 16, z(x - 8)), (x - 3, y * 16, z(x - 3)), (x + 5, 0, z(x + 5))]; m.quad(q if y < 0 else q[::-1], '#fff7e6')
    return lambda ang: m.render(ang, CARW, CARH, CARB, None, (26, 22))
def wheel(ang):
    """big wheel, seen at an angle; drawn small and scaled up in the game"""
    c = abs(math.cos(math.radians(ang))); c = max(c, .06)
    def f(d, s, im):
        X = lambda a, r: (160 + math.cos(a) * r * c) * s; Y = lambda a, r: (150 + math.sin(a) * r) * s
        for q in (-1, 1): d.line([160 * s, 150 * s, (160 + q * (60 * c + 14)) * s, 312 * s], fill='#fff7e6', width=7 * s)
        for r, w in ((128, 6), (112, 3)): d.line([(X(a, r), Y(a, r)) for a in np.linspace(0, 6.2832, 60)], fill='#ff4f6d', width=w * s)
        for i in range(12):
            a = i * math.pi / 6; d.line([160 * s, 150 * s, X(a, 128), Y(a, 128)], fill='#ffd59a', width=2 * s)
        for i in range(12):
            a = i * math.pi / 6; x, y = X(a, 128), Y(a, 128); w = (7 + 6 * c) * s
            d.rounded_rectangle([x - w, y, x + w, y + 20 * s], 5 * s, fill=['#3f7fd6', '#ffd23f', '#2fa678', '#8b3fd1'][i % 4])
        d.ellipse([150 * s, 140 * s, 170 * s, 160 * s], fill='#ffd23f')
    return aa(320, 316, f, 2)
def rubble():
    r = np.random.default_rng(9)
    def f(d, s, im):
        for i in range(70):
            y = r.uniform(30, 100) ; x = 280 + r.normal(0, 95); q = r.uniform(8, 26); c = ['#8d8492', '#6d6474', '#b3a8ad', '#54495f', '#a86a5c'][i % 5]
            d.polygon([((x + q * math.cos(t) * r.uniform(.6, 1.2)) * s, (y + q * .55 * math.sin(t) * r.uniform(.6, 1.2)) * s) for t in np.linspace(0, 6.28, 6)[:-1]], fill=c)
    return aa(560, 125, f, 2)
def barrel():
    def f(d, s, im):
        d.ellipse([4 * s, 84 * s, 66 * s, 104 * s], fill=(25, 18, 45, 110)); d.rectangle([10 * s, 14 * s, 60 * s, 92 * s], fill='#e2412f'); d.ellipse([10 * s, 84 * s, 60 * s, 100 * s], fill='#e2412f')
        d.rectangle([10 * s, 40 * s, 60 * s, 62 * s], fill='#ffd23f'); d.rectangle([48 * s, 14 * s, 60 * s, 92 * s], fill=(25, 18, 45, 255)); d.ellipse([10 * s, 6 * s, 60 * s, 22 * s], fill='#ff8a6b')
        d.rectangle([48 * s, 14 * s, 60 * s, 40 * s], fill='#a92b25'); d.rectangle([48 * s, 40 * s, 60 * s, 62 * s], fill='#d9a02a'); d.rectangle([48 * s, 62 * s, 60 * s, 92 * s], fill='#a92b25')
    return aa(70, 106, f)
def gold():
    return aa(110, 110, lambda d, s, im: (d.ellipse([5 * s, 5 * s, 105 * s, 105 * s], fill=(255, 226, 120, 70)), star(d, 55 * s, 58 * s, 46 * s, '#a86a12'), star(d, 55 * s, 57 * s, 38 * s, '#ffd23f'), star(d, 55 * s, 56 * s, 18 * s, '#fff7c8')))

def person(sh, pants, skin, hair, hat=None, gun=False):
    def r(ang, fr):
        m = Mesh(); s = {0: 0, 1: 2.6, 2: -2.6}[fr]
        for y, k in ((1.7, s), (-1.7, -s)):
            m.prism([(k - 1.3, 0), (k + 2, 0), (k + 1.6, 1.4), (1.2, 8), (-1.2, 8), (k - 1.3, 1.4)], y - 1.3, y + 1.3, pants)
        m.prism([(-1.7, 7.6), (1.7, 7.6), (2, 14.4), (-1.8, 14.4)], -3, 3, sh, inset=.4)
        for y, k in ((3.7, -s), (-3.7, s)):
            if gun and y < 0: m.box(0, 6, y - .9, y + .9, 12, 13.8, sh); m.box(6, 9.5, y - .5, y + .5, 12.4, 14.4, '#2b2b38')
            else: m.prism([(k * .8 - 1, 7.4), (k * .8 + 1, 7.4), (1, 14), (-1, 14)], y - .8, y + .8, sh)
        m.box(-1.9, 1.9, -1.8, 1.8, 14.8, 18.6, skin)
        m.box(-2.3, .6, -2.1, 2.1, 16.4, 19.4, hair)
        if hat: m.box(-2.4, 2.4, -2.3, 2.3, 18.4, 20.4, hat); m.box(2, 4.4, -1.9, 1.9, 18.4, 19.1, hat)
        return m.render(ang, 90, 130, 112, shadow=(3.4, 3.6))
    return r

def downed(sh, pants, skin):
    m = Mesh(); m.box(-11, -3, -3, 3, 0, 2.4, pants); m.box(-3, 5, -3.2, 3.2, 0, 3.4, sh); m.box(5.5, 9.3, -1.9, 1.9, 0, 3.6, skin)
    im = m.render(70, 130, 80, 56, shadow=(12, 4)); d = ImageDraw.Draw(im)
    for x, y in ((92, 14), (108, 8), (118, 22)): star(d, x, y, 6, '#ffd23f')
    return im
def star(d, x, y, r, c, **k):
    d.polygon([(x + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5), y - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)], fill=c, **k)

def aa(w, h, fn, s=4):
    im = Image.new('RGBA', (w * s, h * s)); fn(ImageDraw.Draw(im), s, im); return im.resize((w, h), Image.LANCZOS)
def tree(seed):
    r = np.random.default_rng(seed)
    def f(d, s, im):
        d.ellipse([60 * s, 268 * s, 140 * s, 292 * s], fill=(25, 18, 45, 90)); d.rectangle([93 * s, 170 * s, 107 * s, 282 * s], fill='#5b3a3d')
        bl = [(100 + r.uniform(-45, 45), 100 + r.uniform(-50, 55), r.uniform(30, 46)) for _ in range(9)] + [(100, 100, 56)]
        for c, dx, dy, k in (('#2f5d50', 0, 0, 1), ('#47805a', -7, -9, .82), ('#7fa85f', -13, -18, .5)):
            for x, y, q in bl: d.ellipse([(x + dx - q * k) * s, (y + dy - q * k) * s, (x + dx + q * k) * s, (y + dy + q * k) * s], fill=c)
    return aa(200, 300, f)
def lamp():
    def f(d, s, im):
        d.rectangle([48 * s, 30 * s, 52 * s, 238 * s], fill='#3a3550'); d.rectangle([44 * s, 226 * s, 56 * s, 240 * s], fill='#3a3550')
        d.ellipse([22 * s, 2 * s, 78 * s, 58 * s], fill=(255, 226, 150, 60)); d.ellipse([38 * s, 18 * s, 62 * s, 42 * s], fill='#fff1c2')
    return aa(100, 244, f)

FB = 'C:/Windows/Fonts/segoeuib.ttf'; FX = 'C:/Windows/Fonts/ariblk.ttf'
def font(f, s): return ImageFont.truetype(f, s)
def text(txt, size, col='#fff7e6', stroke=5, sc='#21183a', f=FB, box=None):
    ft = font(f, size); lines = txt.split('\n'); d = ImageDraw.Draw(Image.new('L', (1, 1)))
    w = int(max(d.textlength(l, ft) for l in lines)) + 2 * stroke + 24; lh = int(size * 1.28); h = lh * len(lines) + 2 * stroke + 8
    im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im)
    if box: d.rounded_rectangle([0, 0, w - 1, h - 1], 14, fill=box)
    for i, l in enumerate(lines): d.text((w / 2, stroke + 4 + lh * i + lh / 2), l, col, ft, 'mm', stroke_width=stroke if not box else 0, stroke_fill=sc)
    return im
def sign(ch, col):
    def f(d, s, im):
        d.rectangle([56 * s, 90 * s, 64 * s, 130 * s], fill='#3a3550'); d.rounded_rectangle([8 * s, 4 * s, 112 * s, 100 * s], 14 * s, fill='#fff7e6'); d.rounded_rectangle([14 * s, 10 * s, 106 * s, 94 * s], 10 * s, fill=col)
        d.text((60 * s, 51 * s), ch, '#fff7e6', font(FX, 58 * s), 'mm')
    return aa(120, 130, f, 3)
def fx():
    o = {}
    for i in range(1, 6):
        def ex(d, s, im, i=i):
            r = np.random.default_rng(i); k = i / 5
            for c, q in (('#4b3b57', 1), ('#ff6a3d', .82 - k * .3), ('#ffd23f', .62 - k * .45), ('#fff7e6', .4 - k * .4)):
                for j in range(9):
                    a = j * .7 + i; R = (34 + 42 * k) * max(q, 0); x = 100 + math.cos(a) * R * .9; y = 100 + math.sin(a) * R * .8; z = (16 + 16 * k) * max(q, 0) + r.uniform(0, 5) * (q > 0)
                    if q > .05: d.ellipse([(x - z) * s, (y - z) * s, (x + z) * s, (y + z) * s], fill=c)
        im = aa(200, 200, ex); im.putalpha(im.getchannel('A').point(lambda v, i=i: int(v * (1.1 - i * .15)))); o[f'e{i}'] = im
        def sm(d, s, im, i=i):
            q = 8 + i * 5; d.ellipse([(40 - q) * s, (40 - q) * s, (40 + q) * s, (40 + q) * s], fill=(74, 66, 90, 190 - i * 32))
        o[f's{i}'] = aa(80, 80, sm)
        def sp(d, s, im, i=i):
            for j in range(7): a = j * .9; R0, R1 = i * 4, i * 6 + 4; d.line([(40 + math.cos(a) * R0) * s, (40 + math.sin(a) * R0) * s, (40 + math.cos(a) * R1) * s, (40 + math.sin(a) * R1) * s], fill='#ffd23f', width=2 * s)
        o[f'k{i}'] = aa(80, 80, sp)
    o['bul'] = aa(16, 16, lambda d, s, im: (d.ellipse([0, 0, 16 * s, 16 * s], fill=(255, 210, 63, 110)), d.ellipse([4 * s, 4 * s, 12 * s, 12 * s], fill='#fffbe0')))
    o['rkt'] = aa(40, 40, lambda d, s, im: (d.ellipse([0, 0, 40 * s, 40 * s], fill=(255, 106, 61, 110)), d.ellipse([8 * s, 8 * s, 32 * s, 32 * s], fill='#ff8a3d'), d.ellipse([14 * s, 14 * s, 26 * s, 26 * s], fill='#fffbe0')))
    b = np.zeros((420, 160, 4), 'uint8'); yy, xx = np.mgrid[0:420, 0:160]; u = np.abs(xx - 79.5) / 80
    A = np.clip((.35 + u ** 4 * .65) * (yy / 420) ** 1.3 * 215, 0, 255) * (u < .97); b[..., 0], b[..., 1], b[..., 2] = 255, 214, 64
    b[..., 3] = A; im = Image.fromarray(b); d = ImageDraw.Draw(im); d.ellipse([3, 392, 156, 419], outline=(255, 247, 200, 255), width=5); o['mark'] = im
    return o

SKY = ['#3b2a6b', '#7a3f86', '#d9657a', '#ffa66b', '#ffd59a']; FOG = '#e39a86'
def grad(cols, k):
    k = min(max(k, 0), .9999) * (len(cols) - 1); i = int(k); return mix(hexc(cols[i]), hexc(cols[i + 1]), k - i)
def backdrop(hor):
    im = Image.new('RGB', (960, 720)); d = ImageDraw.Draw(im); H = 360 - 2 * hor
    for y in range(720):
        c = grad(SKY, y / H) if y < H else mix(hexc(FOG), hexc('#4a4560'), min(1, ((y - H) / 130) ** .6)); d.line([0, y, 960, y], fill=c)
    return im
def hills():
    """90 degree panorama that tiles with itself"""
    W = 960; im = Image.new('RGBA', (W, 150)); d = ImageDraw.Draw(im); r = np.random.default_rng(3)
    for col, amp, base, n in (('#a8587f', 62, 74, 9), ('#7d4a7c', 36, 44, 7)):
        ph = r.uniform(0, 6.28, n); x = np.arange(W)
        y = sum(np.abs(np.sin((k + 1) * np.pi * x / W + ph[k] * 0 + k)) * 0 + np.sin(2 * np.pi * (k + 1) * x / W + ph[k]) / (k + 1) ** .9 for k in range(n))
        y = base + amp * (y - y.min()) / (y.max() - y.min()) * .9; d.polygon([(0, 150)] + [(int(a), 150 - b) for a, b in zip(x, y)] + [(W, 150)], fill=col)
    return im
def title():
    im = backdrop(-40); d = ImageDraw.Draw(im); d.ellipse([610, 150, 850, 390], fill='#ffe3a8')
    h = hills(); im.paste(h, (0, 290), h); r = np.random.default_rng(12)
    for col, lo, hi, w0 in (('#6d3d78', 120, 260, 60), ('#472b5e', 70, 330, 80), ('#2a1d45', 40, 230, 100)):
        x = -20
        while x < 980:
            w = int(w0 * r.uniform(.6, 1.3)); hh = int(r.uniform(lo, hi) * (1.15 if x < 420 else .7)); d.rectangle([x, 520 - hh, x + w, 520], fill=col)
            if col != '#6d3d78':
                for wx in range(x + 10, x + w - 12, 18):
                    for wy in range(530 - hh, 505, 22):
                        if r.random() < .33: d.rectangle([wx, wy, wx + 8, wy + 11], fill='#ffc56e')
            x += w + int(r.uniform(0, 20))
    d.rectangle([0, 520, 960, 720], fill='#1d1533')
    for col, kd, an, x, y in (('#e2412f', 'monster', 40, 350, 60), ('#22c7d6', 'hyper', 305, 420, 165)): c = car(col, kd)(an, 2); im.paste(c, (x, y), c)
    for tx, sz, x, y, co in (('LIPOGRAD', 112, 44, 56, '#fff7e6'), ('3D FREE ROAM', 40, 52, 178, '#ffd23f')): d.text((x, y), tx, co, font(FX, sz), stroke_width=7, stroke_fill='#21183a')
    f = font(FB, 25)
    for i, (k, v) in enumerate((('ARROWS / WASD', 'walk and drive'), ('E', 'get in / get out'), ('SPACE', 'shoot / handbrake'), ('F', 'shoot from a car'), ('1 2 3 4 5', 'pick a weapon'), ('P', 'police on / off'), ('T', 'back to the car meet'), ('R  Q', 'radio, picture quality'))):
        x, y = 50 + (i // 4) * 500, 548 + (i % 4) * 32; d.text((x, y), k, '#ffd23f', f); d.text((x + (225 if i < 4 else 130), y), v, '#fff7e6', f)
    d.text((480, 700), 'Press SPACE to start', '#ffa66b', font(FB, 28), 'mm')
    return im
