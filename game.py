"""LIPOGRAD: an original 3D open world that runs inside Scratch. Run: python game.py -> Lipograd.sb3"""
import io, sys, math
import numpy as np
from PIL import Image, ImageDraw
import art, sound
from sb3c import Project, Target

HOR, F, NC, NP, NB = 34, 290, 18, 10, 14     # cars: 1-6 traffic, 7-10 police, 11-18 car meet
# ---------- city: 5 x 5 blocks of 300 units, roads on the grid lines ----------
# 1 tower 2 brick 3 houses 4 park 5 warehouse 6 car meet 7 police 8 hospital 9 garage 10 car shop 11 tower B 12 flats 13 pyramid 14 big wheel 15 stunt lot
ROWS = ["3 12 4 11 1", "5 14 13 1 11", "2 10 6 9 12", "8 7 15 5 4", "15 3 4 3 2"]     # north on top
MAP = [4] * 100
for r, row in enumerate(ROWS):
    for c, v in enumerate(row.split()): MAP[(5 - r) * 10 + c + 1] = int(v)
rg = np.random.default_rng(5)
HM = [round(float(x), 2) for x in rg.uniform(.8, 1.3, 100)]
#       type: 1    2    3    4    5   6    7    8    9    10   11   12   13   14   15
INA = [62, 62, 68, 150, 62, 150, 76, 70, 150, 74, 74, 62, 62, 150, 150]          # solid part of a block, mirrored
INB = [150, 150, 126, 150, 150, 150, 150, 150, 150, 150, 150, 122, 150, 150, 150]
BH = [380, 190, 40, 0, 66, 0, 105, 160, 0, 70, 290, 130, 6, 0, 0]
BAY = [16, 24, 29, 24, 44, 24, 21, 20, 24, 19, 19, 20, 24, 24, 24]
WALL = ['#5d7fa6', '#b5604f', '#f0dcb8', '#000000', '#8d8a99', '#000000', '#4f6db3', '#ece7dc', '#000000', '#f2b25c', '#d9a05f', '#cf8a78', '#e0b04a', '#000000', '#000000']
GLAS = ['#ffd08a', '#4a3350', '#5b6c8f', '#000000', '#6d6a7c', '#000000', '#ffe2a0', '#6fb3b8', '#000000', '#7a3f3a', '#5d3f63', '#ffd591', '#a87a35', '#000000', '#000000']
GRND = ['#9d96a6', '#958d9b', '#7f9a5c', '#6f9454', '#7d7886', '#b9a79a', '#8f8aa0', '#a9a5a8', '#8a5fa0', '#c4a98a', '#a39aa4', '#93a06a', '#d8bd84', '#6f9454', '#8a7f8c']
def ci(c): return c[0] * 65536 + c[1] * 256 + c[2]
def shade(h, k): return tuple(min(255, int(v * k)) for v in art.hexc(h))
fogc = art.hexc(art.FOG)
BC, GC = [], []
for t in range(15):
    for f in range(4):
        k = [0, .22, .45, .68][f]
        for h, s in ((WALL[t], 1.08), (WALL[t], .66), (GLAS[t], 1), (GLAS[t], .68), (WALL[t], .5)): BC.append(ci(art.mix(shade(h, s), fogc, k)))
        GC.append(ci(art.mix(art.hexc(GRND[t]), fogc, k * .8)))
SW = [ci(art.mix(art.hexc('#b3a8ad'), fogc, k)) for k in (0, .18, .36, .55)]
ROOF = [ci(art.mix(art.hexc(c), fogc, k)) for k in (0, .22, .45, .68) for c in ('#c9553f', '#8a3540')] + [ci(art.mix(art.hexc(c), fogc, k)) for k in (0, .22, .45, .68) for c in ('#f2c14e', '#b07a35')]
# ---------- things to find ----------
def cell(cx, cy, x, y): return cx * 300 + x, cy * 300 + y
STARS = [cell(1, 5, 150, 150), cell(5, 5, 150, 30), cell(3, 5, 150, 160), cell(2, 4, 90, 200), cell(1, 4, 55, 245),
         cell(5, 3, 150, 150), cell(2, 1, 150, 150), cell(1, 1, 220, 90), cell(5, 2, 200, 200), cell(4, 1, 150, 150)]
RAMPS = [(*cell(3, 2, 150, 120), 1), (*cell(1, 1, 150, 150), 2), (*cell(3, 5, 150, 90), 3), (*cell(5, 2, 130, 150), 4), (*cell(2, 4, 230, 150), 1)]   # x, y, heading 1 N 2 E 3 S 4 W
PADS = [(1222, 700), (622, 1000), (1000, 578), (1100, 1522), (1522, 1200), (1178, 1700), (900 - 22, 1250)]
# car meet: x, y, heading, kind
MEET = [(985, 980, 90, 8), (985, 1030, 90, 9), (985, 1080, 90, 13), (1115, 980, 270, 6), (1115, 1030, 270, 12), (1115, 1080, 270, 14), (1015, 1128, 180, 10), (1085, 1128, 180, 11)]
PR, PRA, PRB = [], [0] * 100, [0] * 100          # breakable props per block: name, x, y, scale
for i in range(100):
    PRA[i] = len(PR) + 1
    cx, cy = i % 10, i // 10
    if 0 < cx < 6 and 0 < cy < 6:
        t = MAP[i]; add_ = lambda n, x, y, k: PR.append((n, cx * 300 + x, cy * 300 + y, k))
        add_('lamp', 52, 52, 1); add_('lamp', 248, 248, 1)
        if t in (4, 14):
            for n, x, y, k in (('tree1', 90, 215, 1), ('tree2', 200, 215, 1.15), ('tree1', 75, 85, .9), ('tree2', 215, 75, 1.05)): add_(n, x, y, k)
        elif t in (1, 2, 3, 11, 12, 13): add_('tree1', 53, 180, .62); add_('tree2', 247, 130, .6)
        if t in (5, 9, 15):
            for x, y in ((52, 120), (52, 134), (248, 190)) if t == 5 else ((80, 230), (94, 230), (87, 218), (225, 80)): add_('barrel', x, y, 1)
    PRB[i] = len(PR) + 1 - PRA[i]
NAMES = ['LIPA 4', 'LIPA 4', 'CITY CAB', 'BULKY VAN', 'PIP', 'VIOLA RS', 'PATROL CAR', 'ZEPHYR X', 'BRUTE 70', 'MUDZILLA', 'OLD BOOMER', 'GLIDER', 'SANDFLY', 'FIRECRACKER']
WEAP = ['PISTOL', 'RAPID', 'SHOTGUN', 'ROCKETS', 'SHOCKWAVE']
G = dict(HOR=HOR, F=F, NC=NC, NP=NP, NB=NB, NPR=len(PR))
gv = dict(gs=0, frame=0, px=0, py=0, pvx=0, pvy=0, pdir=0, pmode=0, pcar=0, php=100, heat=0, stars=0, money=0, seen=0, bust=0, cool=0, inv=0,
          camx=0, camy=0, camA=0, camH=40, sA=0, cA=1, ang=0, ox=0, oy=0, cl=0, tx=0, ty=0, ovt=0, big='', radio=1, msg='', msgt=0, weapon=1, stars10=0, copoff=0, camz=0, air=0, tip=0,
          Q=4, engine=0, sirenv=0, nc=1, win=0, tdir=0, last=0, moving=0, aim=0, snd='', flash=0, helpt=0, G_PI=0)
L0 = lambda n, v=0: [v] * n
gl = dict(MAP=MAP, HM=HM, INA=INA, INB=INB, BH=BH, BAY=BAY, BC=BC, GC=GC, SW=SW, ROOF=ROOF,
          FX=[0, 1, 0, -1], FY=[1, 0, -1, 0],
          CX=L0(NC), CY=L0(NC), CD=L0(NC), CVX=L0(NC), CVY=L0(NC), CF=L0(NC), CK=L0(NC, 1), CS=L0(NC), CH=L0(NC, 100), CNX=L0(NC), CNY=L0(NC),
          CND=L0(NC), CPH=L0(NC), CST=L0(NC), CB=L0(NC),
          CZ=L0(NC), CVZ=L0(NC),
          KACC=[.215, .235, .22, .17, .25, .29, .275, .35, .30, .25, .17, .31, .28, .32], KN=[f'c{i + 1}_' for i in range(14)],
          KD=[1, 1, 1, .9, 1, 1, .8, 1, .8, .3, .1, 1, .9, 1],
          MX=[m[0] for m in MEET], MY=[m[1] for m in MEET], MD=[m[2] for m in MEET], MK=[m[3] for m in MEET],
          HM0=HM[:], BHP=L0(100, 150), BDN=L0(100), PRA=PRA, PRB=PRB, PRN=[p[0] for p in PR], PRX=[p[1] for p in PR], PRY=[p[2] for p in PR], PRS=[p[3] for p in PR], PRT=L0(len(PR)),
          GX=[p[0] for p in STARS], GY=[p[1] for p in STARS], GT=L0(10), RX=[p[0] for p in RAMPS], RY=[p[1] for p in RAMPS], RD=[p[2] for p in RAMPS],
          BPX=[p[0] for p in PADS], BPY=[p[1] for p in PADS], QX=[], QY=[], WCD=[8, 3, 22, 26, 32, 30], WDM=[10, 6, 9, 0],
          PX=L0(NP), PY=L0(NP), PCX=L0(NP), PCY=L0(NP), PK=L0(NP), PW=L0(NP, 1), PS=L0(NP, -1), PT=L0(NP), PL=[i % 4 + 1 for i in range(NP)], PD=L0(NP),
          BX=L0(NB), BY=L0(NB), BVX=L0(NB), BVY=L0(NB), BT=L0(NB), BO=L0(NB), BK=L0(NB),
          FXX=L0(16), FXY=L0(16), FXK=['s'] * 16, FXT=L0(16), FXI=[1],
          SKX=[], SKY=[])

MAIN = r'''
def on_flag():
    gs = 0
    broadcast('title')
    reset()
    last = timer()
    while True:
        n = round((timer() - last) * 30)
        last = timer()
        if n < 1:
            n = 1
        if n > 3:
            n = 3
        if gs == 0:
            if key('space'):
                gs = 1
                cool = 20
                broadcast('start')
        else:
            for _ in range(n):
                update()
        broadcast('draw')
        wait(0)

def play(n):
    sound(n)

def reset():
    money = 0
    heat = 0
    php = 100
    win = 0
    big = ''
    for i in range(NC):
        CS[i] = 0
    for i in range(NP):
        PS[i] = 0 - 1
    for i in range(10):
        BT[i] = 0
    for i in range(16):
        FXT[i] = 0
    SKX.clear()
    SKY.clear()
    weapon = 1
    copoff = 0
    toMeet()
    pmode = 0
    pvx = 0
    pvy = 0
    for i in range(8):
        placeShow(i + 10)
    for i in range(100):
        HM[i] = HM0[i]
        BHP[i] = 150
        BDN[i] = 0
    for i in range(NPR):
        PRT[i] = 0
    for i in range(10):
        GT[i] = 0
    stars10 = 0
    tip = 0
    msg = ''
    QX.clear()
    QY.clear()
    camera()

def toMeet():
    px = 1050
    py = 968
    pdir = 0
    camA = 0
    pvx = 0
    pvy = 0

def placeShow(i):
    putCar(i, MX[i - 10], MY[i - 10], MD[i - 10], 3, MK[i - 10])

def say(m, t):
    msg = m
    msgt = t

def putCar(i, x, y, d, st, k):
    CX[i] = x
    CY[i] = y
    CD[i] = d
    CVX[i] = 0
    CVY[i] = 0
    CF[i] = 0
    CS[i] = st
    CK[i] = k
    CH[i] = 100
    CST[i] = 0
    CB[i] = 0
    CZ[i] = 0
    CVZ[i] = 0
    if st == 1:
        CPH[i] = 2

def dirTo(dx, dy):
    if dy == 0:
        ang = atan(dx / 0.001)
    else:
        ang = atan(dx / dy)
    if dy < 0:
        ang += 180

def clamp(v, a, b):
    cl = v
    if v < a:
        cl = a
    if v > b:
        cl = b

def pushout(x, y, r):
    ox = 0
    oy = 0
    t = MAP[floor(y / 300) * 10 + floor(x / 300) + 1]
    lx = x % 300
    ly = y % 300
    mx = 1
    my = 1
    if lx > 150:
        lx = 300 - lx
        mx = 0 - 1
    if ly > 150:
        ly = 300 - ly
        my = 0 - 1
    a = INA[t] - r
    b = INB[t] + r
    if INB[t] > 149:
        b = 200
    if BDN[floor(y / 300) * 10 + floor(x / 300) + 1] == 0 and a + r < 150 and lx > a and lx < b and ly > a and ly < b:
        m = lx - a
        k = 1
        if ly - a < m:
            m = ly - a
            k = 2
        if b < 150:
            if b - lx < m:
                m = b - lx
                k = 3
            if b - ly < m:
                m = b - ly
                k = 4
        if k == 1:
            ox = 0 - m * mx
        elif k == 2:
            oy = 0 - m * my
        elif k == 3:
            ox = m * mx
        else:
            oy = m * my
    if x < 240 + r:
        ox = 240 + r - x
    if x > 1860 - r:
        ox = 1860 - r - x
    if y < 240 + r:
        oy = 240 + r - y
    if y > 1860 - r:
        oy = 1860 - r - y

def fx(k, x, y):
    FXI[1] = FXI[1] % 16 + 1
    FXK[FXI[1]] = k
    FXX[FXI[1]] = x
    FXY[FXI[1]] = y
    FXT[FXI[1]] = 1

def crime(h):
    if copoff == 0:
        heat += h
    if heat > 119:
        heat = 119
    seen = 0

def hurtPlayer(a):
    if gs == 1 and inv < 1:
        php -= a
        flash = 5
        if php <= 0:
            php = 0
            gameOver('dead')

def gameOver(k):
    if gs == 1:
        gs = 3
        ovt = 110
        big = k
        play('fail')

def bump(i, x, y):
    pushout(x, y, 10)
    if not (ox == 0 and oy == 0):
        CX[i] += ox
        CY[i] += oy
        m = sqrt(ox * ox + oy * oy)
        nx = ox / m
        ny = oy / m
        dot = CVX[i] * nx + CVY[i] * ny
        if dot < 0:
            CVX[i] -= dot * nx * 1.35
            CVY[i] -= dot * ny * 1.35
            if dot < 0 - 2.6:
                CH[i] += dot * 2.4 * KD[CK[i]]
                fx('k', x, y)
                if CS[i] == 2:
                    play('crash')
                    hurtPlayer(0 - dot * KD[CK[i]])

def moveCar(i, steer, thr, hb, rate):
    if CZ[i] > 0 or CVZ[i] > 0:
        CX[i] += CVX[i]
        CY[i] += CVY[i]
        CZ[i] += CVZ[i]
        CVZ[i] -= 0.34
        CD[i] = (CD[i] + steer * 1.6) % 360
        if CS[i] == 5:
            CD[i] = (CD[i] + 7) % 360
        if CS[i] == 2:
            air += 1
        if CZ[i] <= 0:
            CZ[i] = 0
            CVZ[i] = 0
            fx('s', CX[i], CY[i])
            if CS[i] == 2:
                if air > 24:
                    money += air * 5
                    say('stunt', 45)
                    play('coin')
                air = 0
        bump(i, CX[i], CY[i])
    else:
        rollCar(i, steer, thr, hb, rate)
        if CS[i] == 2:
            ramps(i)

def ramps(i):
    for r in range(len(RX)):
        dx = CX[i] - RX[r]
        dy = CY[i] - RY[r]
        if abs(dx) < 28 and abs(dy) < 28:
            v = CVX[i] * FX[RD[r]] + CVY[i] * FY[RD[r]]
            if v > 2.6:
                CVZ[i] = 1.2 + v * 0.42
                CZ[i] = 9
                play('launch')
    for r in range(len(BPX)):
        if abs(CX[i] - BPX[r]) < 20 and abs(CY[i] - BPY[r]) < 20 and abs(CF[i]) < 11 and CF[i] > 0.5:
            CVX[i] = sin(CD[i]) * 14
            CVY[i] = cos(CD[i]) * 14
            play('launch')

def rollCar(i, steer, thr, hb, rate):
    f = sin(CD[i])
    g = cos(CD[i])
    fwd = CVX[i] * f + CVY[i] * g
    lat = CVX[i] * g - CVY[i] * f
    fwd = (fwd + thr * KACC[CK[i]]) * 0.97
    grip = 0.80
    if CK[i] == 12:
        grip = 0.93
    if hb > 0:
        fwd = fwd * 0.965
        grip = 0.95
    if CS[i] == 5:
        fwd = fwd * 0.9
    clamp(fwd / 2.2, 0 - 1, 1)
    if hb > 0:
        cl = cl * 1.3
    CVX[i] = fwd * f + lat * grip * g
    CVY[i] = fwd * g - lat * grip * f
    CD[i] = (CD[i] + steer * cl * rate) % 360
    CF[i] = fwd
    CX[i] += CVX[i]
    CY[i] += CVY[i]
    if CS[i] == 2 and abs(lat) > 1.7:
        SKX.append(CX[i] - f * 13 + g * 7)
        SKY.append(CY[i] - g * 13 - f * 7)
        SKX.append(CX[i] - f * 13 - g * 7)
        SKY.append(CY[i] - g * 13 + f * 7)
        if len(SKX) > 60:
            SKX.clear()
            SKY.clear()
    bump(i, CX[i] + f * 13, CY[i] + g * 13)
    bump(i, CX[i] - f * 13, CY[i] - g * 13)

def aiCar(i):
    x = CX[i]
    y = CY[i]
    dx = px - x
    dy = py - y
    dist = sqrt(dx * dx + dy * dy)
    chase = 0
    if CS[i] == 4 and stars > 0 and dist < 190:
        chase = 1
    if chase == 1:
        CPH[i] = 2
        gx = px + pvx * 5
        gy = py + pvy * 5
        want = 6.6
        if abs(pvx) + abs(pvy) < 3.4:
            want = (dist - 34) / 13
            if want < 0:
                want = 0
    else:
        if CPH[i] == 2:
            CPH[i] = 1
            if abs(x - 300 * round(x / 300)) < abs(y - 300 * round(y / 300)):
                CNX[i] = round(x / 300)
                if cos(CD[i]) > 0:
                    CND[i] = 1
                    CNY[i] = floor(y / 300)
                else:
                    CND[i] = 3
                    CNY[i] = ceil(y / 300)
            else:
                CNY[i] = round(y / 300)
                if sin(CD[i]) > 0:
                    CND[i] = 2
                    CNX[i] = floor(x / 300)
                else:
                    CND[i] = 4
                    CNX[i] = ceil(x / 300)
        f = FX[CND[i]]
        g = FY[CND[i]]
        want = 3.2
        if CS[i] == 4 and stars > 0:
            want = 6.8
        if CPH[i] == 0:
            gx = CNX[i] * 300 + f * 46 + g * 22
            gy = CNY[i] * 300 + g * 46 - f * 22
            want = want * 0.6
        else:
            gx = (CNX[i] + f) * 300 - f * 46 + g * 22
            gy = (CNY[i] + g) * 300 - g * 46 - f * 22
            if (gx - x) * f + (gy - y) * g < 60:
                want = want * 0.62
        if (gx - x) * f + (gy - y) * g < 7:
            if CPH[i] == 0:
                CPH[i] = 1
            else:
                CNX[i] += f
                CNY[i] += g
                nextDir(i)
                CPH[i] = 0
    if (frame + i) % 3 == 0:
        blocked(i)
    if CB[i] > 0 and chase == 0:
        want = 0
        CST[i] += 1
        if CST[i] == 40:
            if dist < 260:
                play('horn')
        if CST[i] > 90:
            CB[i] = 0 - 50
            CST[i] = 0
    if CB[i] < 0:
        CB[i] += 1
    dirTo(gx - x, gy - y)
    d = (ang - CD[i] + 180) % 360 - 180
    clamp(d / 14, 0 - 1, 1)
    steer = cl
    clamp((want - CF[i]) * 0.9, 0 - 1, 1)
    thr = cl
    if thr > 0.5 and abs(CF[i]) < 0.6:
        CST[i] += 1
        if CST[i] > 30:
            CST[i] = 0 - 26
    elif CB[i] <= 0 and CST[i] > 0:
        CST[i] -= 1
    if CST[i] < 0:
        CST[i] += 1
        moveCar(i, steer, 0 - 0.7, 0, 6)
    else:
        moveCar(i, steer, thr, 0, 7)

def nextDir(i):
    best = 99999999
    pick = 0
    for k in range(4):
        nx = CNX[i] + FX[k]
        ny = CNY[i] + FY[k]
        if nx > 0 and nx < 7 and ny > 0 and ny < 7 and abs(k - CND[i]) != 2:
            if CS[i] == 4 and stars > 0:
                v = abs(nx * 300 - px) + abs(ny * 300 - py) + rnd(0, 80)
            else:
                v = rnd(0, 1000)
            if v < best:
                best = v
                pick = k
    CND[i] = pick

def blocked(i):
    if CB[i] >= 0:
        CB[i] = 0
        x = CX[i] + sin(CD[i]) * 42
        y = CY[i] + cos(CD[i]) * 42
        if pmode == 0 and abs(px - x) < 22 and abs(py - y) < 22:
            CB[i] = 1
        for j in range(NC):
            if CS[j] > 0 and j != i:
                if abs(CX[j] - x) < 23 and abs(CY[j] - y) < 23 and CZ[j] < 12:
                    CB[i] = 1
        if CB[i] == 0 and CST[i] > 0:
            CST[i] = 0

def spawnCar(i):
    nx = round(px / 300) + rnd(0 - 3, 3)
    ny = round(py / 300) + rnd(0 - 3, 3)
    k = rnd(1, 4)
    if nx > 0 and nx < 7 and ny > 0 and ny < 7 and nx + FX[k] > 0 and nx + FX[k] < 7 and ny + FY[k] > 0 and ny + FY[k] < 7:
        u = rnd(50, 240)
        x = nx * 300 + FX[k] * u + FY[k] * 22
        y = ny * 300 + FY[k] * u - FX[k] * 22
        far(x, y)
        if i > 6 and stars > 0 and abs(x - px) + abs(y - py) > 480:
            ang = 1
        if ang > 0:
            for j in range(NC):
                if CS[j] > 0 and abs(CX[j] - x) + abs(CY[j] - y) < 80:
                    ang = 0
        if ang > 0:
            if i > 6:
                putCar(i, x, y, k * 90 - 90, 4, 7)
            else:
                putCar(i, x, y, k * 90 - 90, 1, rnd(1, 5))
            CNX[i] = nx
            CNY[i] = ny
            CND[i] = k
            CPH[i] = 1

def far(x, y):
    dx = x - camx
    dy = y - camy
    z = dx * sA + dy * cA
    d = sqrt(dx * dx + dy * dy)
    ang = 0
    if d < 750:
        if z < 0 - 60 and d > 260:
            ang = 1
        if d > 640:
            ang = 1

def explode(i):
    CS[i] = 5
    CH[i] = 0
    CB[i] = 0
    if pmode == 1 and pcar == i:
        leaveCar()
        hurtPlayer(35)
        inv = 14
    CVZ[i] = 5
    QX.append(CX[i])
    QY.append(CY[i])

def booms():
    k = 0
    while len(QX) > 0 and k < 3:
        k += 1
        x = QX[1]
        y = QY[1]
        QX.pop(1)
        QY.pop(1)
        boom(x, y)

def boom(x, y):
    fx('x', x, y)
    fx('s', x + 14, y + 8)
    fx('s', x - 12, y - 9)
    play('boom')
    for j in range(NP):
        if PS[j] == 0 or PS[j] == 1:
            if abs(PX[j] - x) + abs(PY[j] - y) < 85:
                PS[j] = 2
                PT[j] = 170
    for j in range(NC):
        if CS[j] > 0:
            dx = CX[j] - x
            dy = CY[j] - y
            d = sqrt(dx * dx + dy * dy)
            if d < 90 and d > 0.5:
                if CS[j] < 5:
                    CH[j] -= 62 * KD[CK[j]]
                if CK[j] != 11:
                    CVX[j] += dx / d * 4
                    CVY[j] += dy / d * 4
                    CVZ[j] = 4.4 - d / 40
    if pmode == 0 and abs(px - x) + abs(py - y) < 62:
        hurtPlayer(38)
    propHit(x, y, 75, 0)
    pushout(x, y, 26)
    if (ox != 0 or oy != 0) and x > 262 and x < 1838 and y > 262 and y < 1838:
        hurtB(floor(y / 300) * 10 + floor(x / 300) + 1, 52)

def hurtB(c, a):
    BHP[c] -= a
    if BHP[c] <= 0 and BDN[c] == 0:
        BDN[c] = 1
        money += 500
        crime(25)
        say('down', 60)
        play('boom')

def buildings():
    for i in range(5):
        for j in range(5):
            c = i * 10 + j + 1
            if BDN[c] > 0:
                BDN[c] += 1
                x = j * 300 + 150
                y = i * 300 + 150
                if BDN[c] < 1500:
                    if HM[c] > 0.05:
                        HM[c] = HM[c] - HM0[c] * 0.022
                        if frame % 2 == 0:
                            fx('s', x + rnd(0 - 90, 90), y + rnd(0 - 90, 90))
                        if frame % 9 == 0:
                            fx('x', x + rnd(0 - 70, 70), y + rnd(0 - 70, 70))
                    else:
                        HM[c] = 0.05
                elif abs(px - x) + abs(py - y) > 330:
                    HM[c] = HM[c] + HM0[c] * 0.02
                    if HM[c] >= HM0[c]:
                        HM[c] = HM0[c]
                        BDN[c] = 0
                        BHP[c] = 150
    k = frame % NPR + 1
    if PRT[k] > 0:
        PRT[k] += 1
        if PRT[k] > 9 and abs(PRX[k] - px) + abs(PRY[k] - py) > 260:
            PRT[k] = 0

def propHit(x, y, r, v):
    hit = 0
    c = floor(y / 300) * 10 + floor(x / 300) + 1
    j = PRA[c]
    for _ in range(PRB[c]):
        if PRT[j] == 0:
            if abs(PRX[j] - x) < r and abs(PRY[j] - y) < r:
                PRT[j] = 1
                hit = 1
                fx('k', PRX[j], PRY[j])
                if PRN[j] == 'barrel':
                    QX.append(PRX[j])
                    QY.append(PRY[j])
        j += 1

def goldStars():
    best = 999999
    tx = 0
    for i in range(10):
        if GT[i] == 0:
            d = abs(GX[i] - px) + abs(GY[i] - py)
            if d < 34:
                GT[i] = 1
                stars10 += 1
                money += 250
                say('gold', 50)
                play('win')
                if stars10 == 10:
                    big = 'win'
                    ovt = 200
            elif d < best:
                best = d
                tx = GX[i]
                ty = GY[i]
    dirTo(tx - camx, ty - camy)
    tdir = ang - camA

def cars():
    nc = stars
    if nc < 1:
        nc = 1
    if nc > 4:
        nc = 4
    sirenv = 0
    for i in range(NC):
        if CS[i] == 0:
            if i < 7 or (i < 11 and i - 6 <= nc and copoff == 0):
                spawnCar(i)
        else:
            if CS[i] == 1 or CS[i] == 4:
                aiCar(i)
            elif CS[i] != 2:
                moveCar(i, 0, 0, 1, 0)
            d = abs(CX[i] - px) + abs(CY[i] - py)
            if CS[i] == 5 or CS[i] == 3:
                CB[i] += 1
                k = 0
                if CS[i] == 5 and CB[i] > 420:
                    k = 1
                if CS[i] == 3 and CB[i] > 900 and d > 420:
                    k = 1
                if k == 1:
                    if i > 10:
                        placeShow(i)
                    else:
                        CS[i] = 0
            if CS[i] == 4 and copoff == 1 and d > 300:
                CS[i] = 0
            if d > 950 and CS[i] == 4 and stars > 0:
                CS[i] = 0
            if CS[i] == 4 and stars > 0:
                if d < 430:
                    seen = 0
                if 100 - d / 9 > sirenv:
                    sirenv = 100 - d / 9
                if stars > 2 and d < 260 and rnd(1, 34) == 1 and gs == 1:
                    dirTo(px - CX[i], py - CY[i])
                    shoot(CX[i], CY[i], ang + rnd(0 - 9, 9), 1, 1)
            if CH[i] < 35 and CS[i] > 0 and CS[i] != 5:
                if (frame + i) % 7 == 0:
                    fx('s', CX[i] + sin(CD[i]) * 14, CY[i] + cos(CD[i]) * 14)
                if CH[i] < 20:
                    CH[i] -= 0.14
                if CH[i] <= 0:
                    explode(i)

def collide():
    for i in range(NC):
        if CS[i] > 0:
            j = i + 1
            while j <= NC:
                if CS[j] > 0:
                    dx = CX[j] - CX[i]
                    if abs(dx) < 31:
                        dy = CY[j] - CY[i]
                        if abs(dy) < 31:
                            hitCars(i, j, dx, dy)
                j += 1

def hitCars(i, j, dx, dy):
    d = sqrt(dx * dx + dy * dy) + 0.01
    if d < 31 and abs(CZ[i] - CZ[j]) < 13:
        nx = dx / d
        ny = dy / d
        o = (31 - d) / 2
        CX[i] -= nx * o
        CY[i] -= ny * o
        CX[j] += nx * o
        CY[j] += ny * o
        v = (CVX[i] - CVX[j]) * nx + (CVY[i] - CVY[j]) * ny
        if v > 0:
            CVX[i] -= v * nx * 0.62
            CVY[i] -= v * ny * 0.62
            CVX[j] += v * nx * 0.62
            CVY[j] += v * ny * 0.62
            if v > 2.2:
                CH[i] -= v * 1.7 * KD[CK[i]]
                CH[j] -= v * 1.7 * KD[CK[j]]
                if CS[i] == 2 and (CK[i] == 10 or CK[i] == 11):
                    CH[j] -= 40
                if CS[j] == 2 and (CK[j] == 10 or CK[j] == 11):
                    CH[i] -= 40
                fx('k', CX[i] + nx * 15, CY[i] + ny * 15)
                if CS[i] == 2 or CS[j] == 2:
                    play('crash')
                    hurtPlayer(v * 0.7 * KD[CK[pcar]])
                    if CS[i] == 4 or CS[j] == 4:
                        crime(4)

def controls():
    up1 = 0
    side = 0
    if key('up arrow') or key('w'):
        up1 += 1
    if key('down arrow') or key('s'):
        up1 -= 1
    if key('right arrow') or key('d'):
        side += 1
    if key('left arrow') or key('a'):
        side -= 1
    if gs != 1:
        up1 = 0
        side = 0
    if pmode == 1:
        hb = 0
        if key('space') and gs == 1:
            if CK[pcar] == 12:
                if CZ[pcar] == 0:
                    CVZ[pcar] = 4.6
                    play('launch')
            else:
                hb = 1
        if up1 < 0 and CF[pcar] < 0.5:
            up1 = 0 - 0.55
        if up1 < 0 and CF[pcar] > 0.5:
            up1 = 0 - 1.3
        moveCar(pcar, side, up1, hb, 4.1)
        px = CX[pcar]
        py = CY[pcar]
        pvx = CVX[pcar]
        pvy = CVY[pcar]
        pdir = CD[pcar]
        propHit(px + sin(pdir) * 16, py + cos(pdir) * 16, 15, 1)
        engine = abs(CF[pcar])
        if key('f') and cool < 1 and gs == 1:
            fire()
    else:
        engine = 0 - 1
        pdir = (pdir + side * 4.6) % 360
        sp = up1 * 2.7
        if up1 < 0:
            sp = 0 - 1.5
        moving = abs(up1)
        pvx = sin(pdir) * sp
        pvy = cos(pdir) * sp
        px += pvx
        py += pvy
        pushout(px, py, 7)
        px += ox
        py += oy
        for i in range(NC):
            if CS[i] > 0:
                dx = px - CX[i]
                dy = py - CY[i]
                if abs(dx) < 24 and abs(dy) < 24:
                    a = dx * sin(CD[i]) + dy * cos(CD[i])
                    b = dx * cos(CD[i]) - dy * sin(CD[i])
                    if abs(a) < 25 and abs(b) < 14:
                        if b < 0:
                            b = 0 - 14 - b
                        else:
                            b = 14 - b
                        px += b * cos(CD[i])
                        py -= b * sin(CD[i])
                        if abs(CF[i]) > 2.6:
                            hurtPlayer(abs(CF[i]) * 4)
                            if inv < 1:
                                play('hit')
                                inv = 25
        if (key('space') or key('f')) and cool < 1 and gs == 1:
            fire()
    if key('1'):
        weapon = 1
    if key('2'):
        weapon = 2
    if key('3'):
        weapon = 3
    if key('4'):
        weapon = 4
    if key('5'):
        weapon = 5
    if key('p'):
        if ppr == 0:
            copoff = 1 - copoff
            heat = 0
            if copoff == 1:
                say('cops0', 60)
            else:
                say('cops1', 60)
        ppr = 1
    else:
        ppr = 0
    if key('t') and gs == 1:
        if pmode == 1:
            leaveCar()
        toMeet()
    if key('e'):
        if epr == 0 and gs == 1:
            useDoor()
        epr = 1
    else:
        epr = 0
    if key('r'):
        if rpr == 0:
            radio = (radio + 1) % 3
            broadcast('radio')
        rpr = 1
    else:
        rpr = 0
    if key('q'):
        if qpr == 0:
            Q = Q + 2
            if Q > 8:
                Q = 2
        qpr = 1
    else:
        qpr = 0

def useDoor():
    if pmode == 1:
        if abs(CF[pcar]) < 3.4:
            leaveCar()
            play('door')
    else:
        best = 46
        k = 0
        for i in range(NC):
            if CS[i] > 0 and CS[i] < 5:
                d = sqrt((CX[i] - px) * (CX[i] - px) + (CY[i] - py) * (CY[i] - py))
                if d < best:
                    best = d
                    k = i
        if k > 0:
            play('door')
            if CS[k] == 1 or CS[k] == 4:
                eject(k)
                if CS[k] == 4:
                    crime(34)
                else:
                    crime(12)
            CS[k] = 2
            pcar = k
            pmode = 1
            say(join('cn', CK[k]), 60)

def leaveCar():
    pmode = 0
    if CS[pcar] == 2:
        CS[pcar] = 3
        CB[pcar] = 0
    px = CX[pcar] - cos(CD[pcar]) * 20
    py = CY[pcar] + sin(CD[pcar]) * 20
    pushout(px, py, 7)
    px += ox
    py += oy
    pdir = CD[pcar]
    pvx = 0
    pvy = 0

def eject(k):
    b = 0
    j = 1
    for i in range(NP):
        d = abs(PX[i] - px) + abs(PY[i] - py)
        if PS[i] < 0:
            d = 99999
        if d > b:
            b = d
            j = i
    PCX[j] = floor(px / 300)
    PCY[j] = floor(py / 300)
    PX[j] = CX[k] + cos(CD[k]) * 20
    PY[j] = CY[k] - sin(CD[k]) * 20
    PK[j] = rnd(1, 4)
    PS[j] = 1
    PT[j] = 300

def fire():
    w = weapon
    if pmode == 1:
        if CK[pcar] == 11:
            w = 6
    cool = WCD[w]
    a = pdir
    best = 9
    for i in range(NP):
        if PS[i] == 0 or PS[i] == 1:
            if abs(PX[i] - px) + abs(PY[i] - py) < 300:
                dirTo(PX[i] - px, PY[i] - py)
                d = abs((ang - pdir + 180) % 360 - 180)
                if d < best:
                    best = d
                    a = ang
                PS[i] = 1
                PT[i] = 200
    for i in range(NC):
        if CS[i] > 0 and CS[i] < 5 and i != pcar:
            if abs(CX[i] - px) + abs(CY[i] - py) < 420:
                dirTo(CX[i] - px, CY[i] - py)
                d = abs((ang - pdir + 180) % 360 - 180)
                if d < best:
                    best = d
                    a = ang
    aim = 14
    if w < 3:
        shoot(px, py, a + rnd(0 - 1, 1) * (w - 1) * 2, 0, w)
    elif w == 3:
        for i in range(5):
            shoot(px, py, a + (i - 3) * 5, 0, 3)
    elif w == 5:
        shock()
    else:
        shoot(px, py, a, 0, 4)
    crime(1)

def shock():
    play('wave')
    for i in range(5):
        fx('k', px + sin(pdir + i * 14 - 42) * 60, py + cos(pdir + i * 14 - 42) * 60)
    for i in range(NC):
        if CS[i] > 0 and not (pmode == 1 and pcar == i):
            dx = CX[i] - px
            dy = CY[i] - py
            d = sqrt(dx * dx + dy * dy) + 0.1
            if d < 190 and (dx * sin(pdir) + dy * cos(pdir)) / d > 0.45:
                CVX[i] = dx / d * 9
                CVY[i] = dy / d * 9
                CVZ[i] = 6
                if CS[i] < 5:
                    CH[i] -= 12
                if CS[i] == 4:
                    crime(10)
    for i in range(NP):
        if PS[i] == 0 or PS[i] == 1:
            if abs(PX[i] - px) + abs(PY[i] - py) < 170:
                dirTo(PX[i] - px, PY[i] - py)
                if abs((ang - pdir + 180) % 360 - 180) < 60:
                    knock(i)
    propHit(px + sin(pdir) * 55, py + cos(pdir) * 55, 55, 0)

def shoot(x, y, d, o, w):
    k = 0
    for i in range(NB):
        if BT[i] < 1:
            k = i
    if k > 0:
        BX[k] = x + sin(d) * 16
        BY[k] = y + cos(d) * 16
        if o == 0 and pmode == 1:
            BX[k] = x + sin(d) * 34
            BY[k] = y + cos(d) * 34
        BVX[k] = sin(d) * 13
        BVY[k] = cos(d) * 13
        BT[k] = 28
        if w == 3:
            BT[k] = 13
        BO[k] = o
        BK[k] = w
        if w == 4:
            play('launch')
        else:
            play('shot')

def bullets():
    for i in range(NB):
        if BT[i] > 0:
            BT[i] -= 1
            BX[i] += BVX[i]
            BY[i] += BVY[i]
            x = BX[i]
            y = BY[i]
            stop = 0
            pushout(x, y, 0)
            if ox != 0 or oy != 0:
                stop = 1
                if BK[i] < 4 and BO[i] == 0 and x > 250 and x < 1850 and y > 250 and y < 1850:
                    hurtB(floor(y / 300) * 10 + floor(x / 300) + 1, 1)
            if stop == 0 and BO[i] == 0:
                propHit(x, y, 9, 0)
                if hit == 1:
                    stop = 1
            for j in range(NC):
                if stop == 0 and CS[j] > 0 and abs(CX[j] - x) < 17 and abs(CY[j] - y) < 17 and CZ[j] < 20:
                    if (BO[i] == 0 and not (pmode == 1 and pcar == j)) or (BO[i] == 1 and CS[j] == 2):
                        stop = 1
                        if CS[j] < 5 and BK[i] < 4:
                            CH[j] -= WDM[BK[i]] * KD[CK[j]]
                            if CS[j] == 4 and BO[i] == 0:
                                crime(8)
                            if CS[j] == 2:
                                hurtPlayer(2 * KD[CK[j]])
            if BO[i] == 1:
                if pmode == 0 and stop == 0 and abs(px - x) < 11 and abs(py - y) < 11:
                    stop = 1
                    hurtPlayer(6)
                    play('hit')
            else:
                for j in range(NP):
                    if stop == 0 and (PS[j] == 0 or PS[j] == 1) and abs(PX[j] - x) < 11 and abs(PY[j] - y) < 11:
                        stop = 1
                        knock(j)
            if BK[i] == 4:
                if BT[i] < 1:
                    stop = 1
                if stop == 1:
                    QX.append(x - BVX[i] * 0.6)
                    QY.append(y - BVY[i] * 0.6)
                elif frame % 3 == 0:
                    fx('s', x, y)
            elif stop == 1:
                fx('k', x - BVX[i] / 2, y - BVY[i] / 2)
            if stop == 1:
                BT[i] = 0

def knock(j):
    PS[j] = 2
    PT[j] = 170
    play('hit')
    fx('k', PX[j], PY[j])
    crime(12)

def peds():
    for i in range(NP):
        if PS[i] < 0:
            cx = floor(px / 300) + rnd(0 - 2, 2)
            cy = floor(py / 300) + rnd(0 - 2, 2)
            if cx > 0 and cx < 6 and cy > 0 and cy < 6:
                u = rnd(53, 247)
                k = rnd(1, 4)
                x = cx * 300 + u
                y = cy * 300 + 53
                if k > 2:
                    y = cy * 300 + 247
                far(x, y)
                if ang > 0 or frame < 5:
                    PCX[i] = cx
                    PCY[i] = cy
                    PX[i] = x
                    PY[i] = y
                    PK[i] = k
                    PW[i] = rnd(0, 1) * 2 - 1
                    PS[i] = 0
        elif PS[i] == 2:
            PT[i] -= 1
            if PT[i] < 1:
                PS[i] = 1
                PT[i] = 220
        else:
            x = 53
            y = 53
            if PK[i] == 2 or PK[i] == 3:
                x = 247
            if PK[i] > 2:
                y = 247
            dx = PCX[i] * 300 + x - PX[i]
            dy = PCY[i] * 300 + y - PY[i]
            d = sqrt(dx * dx + dy * dy) + 0.01
            v = 1.1
            if PS[i] == 1:
                v = 2.5
                PT[i] -= 1
                if PT[i] < 1:
                    PS[i] = 0
            if d < 4:
                PK[i] = (PK[i] - 1 + PW[i]) % 4 + 1
            else:
                PX[i] += dx / d * v
                PY[i] += dy / d * v
                if frame % 4 == 0:
                    dirTo(dx, dy)
                    PD[i] = ang
            if pmode == 1 and abs(PX[i] - px) < 24 and abs(PY[i] - py) < 24:
                if abs(CF[pcar]) > 2.2:
                    PX[i] += pvx * 3
                    PY[i] += pvy * 3
                    pushout(PX[i], PY[i], 6)
                    PX[i] += ox
                    PY[i] += oy
                    knock(i)
        if PS[i] >= 0 and abs(PX[i] - px) + abs(PY[i] - py) > 1100:
            PS[i] = 0 - 1

def police():
    if copoff == 1:
        heat = 0
    stars = floor(heat / 20)
    if stars > 5:
        stars = 5
    seen += 1
    if stars == 0:
        if heat > 0:
            heat -= 0.02
            if heat < 0:
                heat = 0
    elif seen > 270:
        seen = 90
        heat -= 20
        if heat < 0:
            heat = 0
    k = 0
    if stars > 0 and gs == 1:
        v = abs(pvx) + abs(pvy)
        for i in range(NC):
            if CS[i] == 4 and abs(CF[i]) < 2.5:
                d = abs(CX[i] - px) + abs(CY[i] - py)
                if pmode == 0 and d < 62:
                    k = 1
                if pmode == 1 and d < 72 and v < 1.4:
                    k = 1
    if k == 1:
        bust += 1
        if bust > 60:
            bust = 0
            gameOver('busted')
    elif bust > 0:
        bust -= 1

def camera():
    d = (pdir - camA + 180) % 360 - 180
    if pmode == 1 and CF[pcar] < 0 - 1:
        d = d * 0.3
    camA = (camA + d * 0.13) % 360
    sA = sin(camA)
    cA = cos(camA)
    want = 72
    camH += (33 - camH) * 0.1
    if pmode == 1:
        want = 104 + abs(CF[pcar]) * 3
        k = 44
        if CK[pcar] == 10 or CK[pcar] == 11:
            want += 22
            k = 54
        camH += (k + CZ[pcar] * 0.75 - camH) * 0.2
    k = 10
    ang = 0
    while k < want and ang == 0:
        k += 8
        pushout(px - sA * k, py - cA * k, 5)
        if ox != 0 or oy != 0:
            ang = 1
            k -= 8
    if k > want:
        k = want
    if k < cdist:
        cdist = k
    else:
        cdist += (k - cdist) * 0.12
    camx = px - sA * cdist
    camy = py - cA * cdist

def tips():
    if msgt > 0:
        msgt -= 1
        if msgt == 0:
            msg = ''
    elif tip < 6:
        tip += 1
        say(join('tip', tip), 125)

def garage():
    if pmode == 1 and abs(CF[pcar]) < 1.5 and MAP[floor(py / 300) * 10 + floor(px / 300) + 1] == 9:
        if abs(px % 300 - 150) < 45 and abs(py % 300 - 150) < 45:
            if (heat >= 20 or CH[pcar] < 90):
                say('fixed', 50)
                heat = 0
                CH[pcar] = 100
                if CK[pcar] < 6:
                    CK[pcar] = CK[pcar] % 5 + 1
                play('spray')
                fx('s', px, py)

def update():
    frame += 1
    if cool > 0:
        cool -= 1
    if inv > 0:
        inv -= 1
    if aim > 0:
        aim -= 1
    if flash > 0:
        flash -= 1
    controls()
    cars()
    collide()
    if pmode == 1:
        px = CX[pcar]
        py = CY[pcar]
    peds()
    bullets()
    booms()
    buildings()
    for i in range(16):
        if FXT[i] > 0:
            FXT[i] += 0.4
            if FXK[i] == 'k':
                FXT[i] += 0.4
            if FXT[i] >= 6:
                FXT[i] = 0
    police()
    if gs == 1:
        goldStars()
        tips()
        garage()
        if php < 70 and frame % 20 == 0:
            php += 1
    if ovt > 0:
        ovt -= 1
        if ovt == 0:
            if gs == 3:
                respawn()
            big = ''
    camera()

def respawn():
    if pmode == 1:
        leaveCar()
    if big == 'dead':
        px = 450
        py = 640
    else:
        px = 750
        py = 640
    pdir = 180
    camA = 180
    php = 100
    heat = 0
    stars = 0
    bust = 0
    for i in range(NC):
        if CS[i] == 4:
            CS[i] = 0
    gs = 1
'''

REND = r'''
def on_draw():
    if gs > 0:
        frame3d()

def on_title():
    hide()
    erase()

def frame3d():
    erase()
    costume('hills')
    size(100)
    costume('big')
    k = 0 - 240 - (camA % 90) / 90 * 480
    goto(k, HOR + 36)
    costume('hills')
    stamp()
    costume('big')
    goto(k + 480, HOR + 36)
    costume('hills')
    stamp()
    costume('big')
    ccx = floor(camx / 300)
    ccy = floor(camy / 300)
    slx = 2 * floor((camx + 62) / 300)
    if (camx + 62) % 300 > 124:
        slx += 1
    sly = 2 * floor((camy + 62) / 300)
    if (camy + 62) % 300 > 124:
        sly += 1
    SK.clear()
    ON.clear()
    OX.clear()
    OY.clear()
    OZ.clear()
    OS.clear()
    CL.clear()
    pencolor(6379902)
    sea(0 - 2500, 0 - 2500, 238, 4500)
    sea(1862, 0 - 2500, 4500, 4500)
    sea(238, 0 - 2500, 1862, 238)
    sea(238, 1862, 1862, 4500)
    ground()
    roads()
    pads()
    skids()
    objects()
    for n in range(len(SK)):
        id = SK[len(SK) + 1 - n] % 1000
        if ON[id] == '':
            building(OX[id], OY[id], OZ[id], OS[id])
        else:
            bill(ON[id], OX[id], OY[id], OZ[id], OS[id])

def sea(x0, y0, x1, y1):
    quad(x0, y0, x1, y1)

def quad(x0, y0, x1, y1):
    VX.clear()
    VY.clear()
    vert(x0, y0)
    vert(x1, y0)
    vert(x1, y1)
    vert(x0, y1)
    if VZ[1] > 6 or VZ[2] > 6 or VZ[3] > 6 or VZ[4] > 6:
        clipedge(1, 2)
        clipedge(2, 3)
        clipedge(3, 4)
        clipedge(4, 1)
        fillpoly()

def vert(x, y):
    a = x - camx
    b = y - camy
    vi = vi % 4 + 1
    VZ[vi] = a * sA + b * cA
    VS[vi] = a * cA - b * sA

def clipedge(i, j):
    if VZ[i] >= 6:
        VX.append(VS[i] * F / VZ[i])
        VY.append(HOR - camH * F / VZ[i])
    if (VZ[i] < 6 and VZ[j] > 6) or (VZ[i] > 6 and VZ[j] < 6):
        k = (6 - VZ[i]) / (VZ[j] - VZ[i])
        VX.append((VS[i] + (VS[j] - VS[i]) * k) * F / 6)
        VY.append(HOR - camH * F / 6)

def fillpoly():
    n = len(VX)
    lo = 9999
    hi = 0 - 9999
    for i in range(n):
        if VY[i] < lo:
            lo = VY[i]
        if VY[i] > hi:
            hi = VY[i]
    if lo < 0 - 180:
        lo = 0 - 180
    r0 = ceil((lo + 180) / 2)
    r1 = floor((hi + 180) / 2)
    if r1 >= r0:
        r = r0
        for _ in range(r1 - r0 + 1):
            RL[r + 1] = 9999
            RR[r + 1] = 0 - 9999
            r += 1
        for i in range(n):
            j = i % n + 1
            if VY[i] < VY[j]:
                edge(VX[i], VY[i], VX[j], VY[j])
            else:
                edge(VX[j], VY[j], VX[i], VY[i])
        pensize(3)
        r = r0
        for _ in range(r1 - r0 + 1):
            a = RL[r + 1]
            b = RR[r + 1]
            if a < 0 - 241:
                a = 0 - 241
            if b > 241:
                b = 241
            if b > a:
                goto(a, r * 2 - 180)
                down()
                goto(b, r * 2 - 180)
                up()
            r += 1

def edge(x0, y0, x1, y1):
    if y1 > y0:
        k = (x1 - x0) / (y1 - y0) * 2
        r = ceil((y0 + 180) / 2)
        if r < 0:
            r = 0
        x = x0 + (r * 2 - 180 - y0) * k / 2
        e = floor((y1 + 180) / 2)
        for _ in range(e - r + 1):
            if x < RL[r + 1]:
                RL[r + 1] = x
            if x > RR[r + 1]:
                RR[r + 1] = x
            x += k
            r += 1

def ground():
    for m in range(121):
        cx = ccx - 6 + (m - 1) % 11 + 1
        cy = ccy - 6 + floor((m - 1) / 11) + 1
        if cx > 0 and cx < 6 and cy > 0 and cy < 6:
            a = cx * 300 + 150 - camx
            b = cy * 300 + 150 - camy
            z = a * sA + b * cA
            s = a * cA - b * sA
            if z > 0 - 150 and z < 1700 and abs(s) < z * 0.86 + 270:
                CL.append(cy * 10 + cx)
                fog = floor(z / 400)
                if fog < 0:
                    fog = 0
                if fog > 3:
                    fog = 3
                x = cx * 300
                y = cy * 300
                t = MAP[cy * 10 + cx + 1]
                pencolor(SW[fog + 1])
                quad(x + 45, y + 45, x + 255, y + 255)
                if z < 900 and INB[t] < 150 or INA[t] > 73:
                    pencolor(GC[t * 4 - 3 + fog])
                    quad(x + 62, y + 62, x + 238, y + 238)
                if t == 6 and z < 700:
                    pencolor(16765503)
                    quad(x + 147, y + 66, x + 153, y + 200)
                if t == 9 and z < 900:
                    pencolor(16765503)
                    quad(x + 105, y + 105, x + 195, y + 195)
                    pencolor(5918833)
                    quad(x + 112, y + 112, x + 188, y + 188)

def seg(x0, y0, x1, y1, w):
    a = x0 - camx
    b = y0 - camy
    z0 = a * sA + b * cA
    s0 = a * cA - b * sA
    a = x1 - camx
    b = y1 - camy
    z1 = a * sA + b * cA
    s1 = a * cA - b * sA
    if z0 > 14 or z1 > 14:
        if z0 < 14:
            k = (14 - z0) / (z1 - z0)
            s0 = s0 + (s1 - s0) * k
            z0 = 14
        if z1 < 14:
            k = (14 - z1) / (z0 - z1)
            s1 = s1 + (s0 - s1) * k
            z1 = 14
        if abs(s0) < z0 + 60 or abs(s1) < z1 + 60:
            k = w * F * 2 / (z0 + z1)
            if k > 12:
                k = 12
            pensize(k)
            goto(s0 * F / z0, HOR - camH * F / z0)
            down()
            goto(s1 * F / z1, HOR - camH * F / z1)
            up()

def roads():
    pencolor(14998702)
    bx = round(camx / 50) * 50
    by = round(camy / 50) * 50
    for k in range(5):
        x = (round(camx / 300) - 3 + k) * 300
        if x > 0 and x < 2100:
            for j in range(23):
                y = by + (j - 12) * 50
                if y % 300 > 60 and y % 300 < 240 and y > 300 and y < 1800:
                    if (x - camx) * sA + (y - camy) * cA > 0 - 20 and abs((x - camx) * cA - (y - camy) * sA) < 420:
                        seg(x, y - 12, x, y + 12, 1.6)
        y = (round(camy / 300) - 3 + k) * 300
        if y > 0 and y < 2100:
            for j in range(23):
                x = bx + (j - 12) * 50
                if x % 300 > 60 and x % 300 < 240 and x > 300 and x < 1800:
                    if (x - camx) * sA + (y - camy) * cA > 0 - 20 and abs((x - camx) * cA - (y - camy) * sA) < 420:
                        seg(x - 12, y, x + 12, y, 1.6)
    x0 = round((camx + sA * 150) / 300) * 300
    y0 = round((camy + cA * 150) / 300) * 300
    for k in range(6):
        u = k * 14 - 49
        if y0 > 300:
            quad(x0 + u - 3, y0 - 64, x0 + u + 3, y0 - 50)
        if y0 < 1800:
            quad(x0 + u - 3, y0 + 50, x0 + u + 3, y0 + 64)
        if x0 > 300:
            quad(x0 - 64, y0 + u - 3, x0 - 50, y0 + u + 3)
        if x0 < 1800:
            quad(x0 + 50, y0 + u - 3, x0 + 64, y0 + u + 3)

def pads():
    pencolor(8256767)
    for i in range(len(BPX)):
        if (BPX[i] - camx) * sA + (BPY[i] - camy) * cA > 0:
            if abs(BPX[i] - camx) + abs(BPY[i] - camy) < 600:
                k = 15
                if floor(frame / 5) % 2 == 0:
                    k = 11
                quad(BPX[i] - k, BPY[i] - k, BPX[i] + k, BPY[i] + k)

def skids():
    pencolor(2894652)
    for i in range(len(SKX) - 2):
        if abs(SKX[i] - SKX[i + 2]) + abs(SKY[i] - SKY[i + 2]) < 16:
            if abs(SKX[i] - camx) + abs(SKY[i] - camy) < 500:
                seg(SKX[i], SKY[i], SKX[i + 2], SKY[i + 2], 3)

def add(n, x, y, h, s, bias):
    a = x - camx
    b = y - camy
    z = a * sA + b * cA
    if n == '' or (z > 12 and z < 1400 and abs(a * cA - b * sA) < z * 0.9 + 60):
        ON.append(n)
        OX.append(x)
        OY.append(y)
        OZ.append(h)
        OS.append(s)
        k = 2 * floor((x + 62) / 300)
        if (x + 62) % 300 > 124:
            k += 1
        d = 2 * floor((y + 62) / 300)
        if (y + 62) % 300 > 124:
            d += 1
        d = abs(k - slx) + abs(d - sly)
        k = (d * 5000 + floor(sqrt(a * a + b * b)) + bias) * 1000 + len(ON)
        lo = 1
        hi = len(SK) + 1
        while lo < hi:
            m = floor((lo + hi) / 2)
            if SK[m] < k:
                lo = m + 1
            else:
                hi = m
        SK.insert(lo, k)

def objects():
    for i in range(len(CL)):
        c = CL[i]
        t = MAP[c + 1]
        x = c % 10 * 300 + 150
        y = floor(c / 10) * 300 + 150
        d = sqrt((x - camx) * (x - camx) + (y - camy) * (y - camy))
        fog = floor(d / 430)
        if fog > 3:
            fog = 3
        if BH[t] > 0 and HM[c + 1] > 0.06:
            if INB[t] < 150:
                k = 150 - (INA[t] + INB[t]) / 2
                add('', x - k, y - k, c, fog, 0)
                add('', x + k, y - k, c, fog, 0)
                add('', x - k, y + k, c, fog, 0)
                add('', x + k, y + k, c, fog, 0)
            else:
                add('', x, y, c, fog, 0)
        if d < 900:
            j = PRA[c + 1]
            for _ in range(PRB[c + 1]):
                if PRT[j] == 0:
                    add(PRN[j], PRX[j], PRY[j], 0, PRS[j], 0)
                j += 1
        if BDN[c + 1] > 0 and HM[c + 1] < 0.06:
            add('rubble', x, y, 0, 1, 0)
        if t == 14:
            dirv(x, y)
            add(join('fw', round(an / 15) % 12), x, y, 0, 3.2, 0)
        if t > 6 and t < 10 and BDN[c + 1] == 0:
            k = BH[t] * HM[c + 1]
            add(join('sg', t), x, y, k, 1.6, 0 - 150)
        if t == 10 and BDN[c + 1] == 0:
            add(join('c8_', floor(frame / 5) % 24), x, y, BH[t] * HM[c + 1], 2.6, 0 - 150)
    for i in range(len(RX)):
        dirv(RX[i], RY[i])
        add(join('rp', round((RD[i] * 90 - 90 - an) / 15) % 24), RX[i], RY[i], 0, 1, 20)
    for i in range(10):
        if GT[i] == 0:
            add('gold', GX[i], GY[i], 16 + sin(frame * 6) * 3, 1, 0)
    for i in range(NC):
        if CS[i] > 0 and ((CX[i] - camx) * sA + (CY[i] - camy) * cA > 48 or CS[i] == 2):
            dirv(CX[i], CY[i])
            k = round((CD[i] - an) / 15) % 24
            if CS[i] == 5:
                add(join('w', k), CX[i], CY[i], CZ[i], 1, 0)
            else:
                add(join(KN[CK[i]], k), CX[i], CY[i], CZ[i], 1, 0)
    for i in range(NP):
        if PS[i] == 2:
            add(join('z', PL[i]), PX[i], PY[i], 0, 1, 0)
        elif PS[i] >= 0:
            dirv(PX[i], PY[i])
            k = round((PD[i] - an) / 30) % 12
            m = 5
            if PS[i] == 1:
                m = 3
            add(join(join('p', PL[i]), k + 12 * (floor((frame + i * 3) / m) % 2 + 1)), PX[i], PY[i], 0, 1, 0)
    if pmode == 0:
        if gs == 3 and big == 'dead':
            add('z0', px, py, 0, 1, 0)
        else:
            dirv(px, py)
            k = round((pdir - an) / 30) % 12
            if moving > 0:
                k += 12 * (floor(frame / 4) % 2 + 1)
            if aim > 0:
                add(join('h', k), px, py, 0, 1, 0)
            else:
                add(join('p0', k), px, py, 0, 1, 0)
    for i in range(16):
        if FXT[i] > 0:
            m = 1
            if FXK[i] == 'x':
                m = 2.2
            add(join(FXK[i], floor(FXT[i])), FXX[i], FXY[i], 9 + FXT[i] * 3, m, 0 - 20)
    for i in range(NB):
        if BT[i] > 0:
            if BK[i] == 4:
                add('rkt', BX[i], BY[i], 11, 1, 0)
            else:
                add('bul', BX[i], BY[i], 11, 1, 0)

def dirv(x, y):
    a = x - camx
    b = y - camy
    if b == 0:
        b = 0.001
    an = atan(a / b)
    if b < 0:
        an += 180

def bill(n, x, y, h, s):
    a = x - camx
    b = y - camy
    z = a * sA + b * cA
    k = F / z
    a = (a * cA - b * sA) * k
    b = HOR + (h - camH) * k
    if b > 0 - 420:
        costume(n)
        size(k * s * 40)
        costume('big')
        goto(a, b)
        costume(n)
        stamp()
        costume('big')
        size(100)

def building(x, y, c, fg):
    t = MAP[c + 1]
    h = BH[t] * HM[c + 1]
    if INB[t] < 150:
        r = (INB[t] - INA[t]) / 2
        h = h * (0.85 + (floor(x / 7) + floor(y / 7)) % 4 * 0.12)
    else:
        r = 150 - INA[t]
    bc = (t - 1) * 20 + fg * 5 + 1
    bay = BAY[t]
    fl = 30
    if t == 5:
        fl = 60
    if camx < x - r:
        face(x - r, y + r, x - r, y - r, h, 0, r * 2)
    if camx > x + r:
        face(x + r, y - r, x + r, y + r, h, 1, r * 2)
    if camy < y - r:
        face(x - r, y - r, x + r, y - r, h, 1, r * 2)
    if camy > y + r:
        face(x + r, y + r, x - r, y + r, h, 0, r * 2)
    rh = 34
    rb = 0
    if t == 13:
        rh = 170 * HM[c + 1]
        rb = 8
    if BDN[c + 1] > 0:
        rh = rh * HM[c + 1] / HM0[c + 1]
    if t == 3 or t == 13:
        if camx < x - r:
            hip(x - r, y + r, x - r, y - r, h, x, y, 1)
        if camx > x + r:
            hip(x + r, y - r, x + r, y + r, h, x, y, 2)
        if camy < y - r:
            hip(x - r, y - r, x + r, y - r, h, x, y, 2)
        if camy > y + r:
            hip(x + r, y + r, x - r, y + r, h, x, y, 1)

def hip(ax, ay, bx, by, h, x, y, s):
    a = x - camx
    b = y - camy
    z = a * sA + b * cA
    if z > 20:
        hx = (a * cA - b * sA) * F / z
        hy = HOR + (h + rh - camH) * F / z
        a = ax - camx
        b = ay - camy
        z1 = a * sA + b * cA
        s1 = a * cA - b * sA
        a = bx - camx
        b = by - camy
        z2 = a * sA + b * cA
        s2 = a * cA - b * sA
        if z1 > 12 or z2 > 12:
            if z1 < 12:
                s1 = s1 + (s2 - s1) * (12 - z1) / (z2 - z1)
                z1 = 12
            if z2 < 12:
                s2 = s2 + (s1 - s2) * (12 - z2) / (z1 - z2)
                z2 = 12
            s1 = s1 * F / z1
            s2 = s2 * F / z2
            z1 = HOR + (h - camH) * F / z1
            z2 = HOR + (h - camH) * F / z2
            if (s1 < 260 or s2 < 260) and (s1 > 0 - 260 or s2 > 0 - 260):
                n = ceil((abs(s2 - s1) + abs(z2 - z1)) / 5) + 1
                k = 6
                if n > 200:
                    k = (abs(s2 - s1) + abs(z2 - z1)) / 200 + 2
                    n = 200
                    if k > 45:
                        k = 45
                pencolor(ROOF[rb + fg * 2 + s])
                pensize(k)
                a = (s2 - s1) / n
                b = (z2 - z1) / n
                for _ in range(n + 1):
                    goto(s1, z1)
                    down()
                    goto(hx, hy)
                    up()
                    s1 += a
                    z1 += b

def face(ax, ay, bx, by, h, sh, len0):
    a = ax - camx
    b = ay - camy
    z1 = a * sA + b * cA
    s1 = a * cA - b * sA
    a = bx - camx
    b = by - camy
    z2 = a * sA + b * cA
    s2 = a * cA - b * sA
    if z1 > 6 or z2 > 6:
        u1 = 0
        u2 = 1
        if z1 < 6:
            u1 = (6 - z1) / (z2 - z1)
            s1 = s1 + (s2 - s1) * u1
            z1 = 6
        if z2 < 6:
            k = (6 - z2) / (z1 - z2)
            s2 = s2 + (s1 - s2) * k
            u2 = 1 - k
            z2 = 6
        x1 = s1 * F / z1
        x2 = s2 * F / z2
        q1 = F / z1
        q2 = F / z2
        if x1 > x2:
            k = x1
            x1 = x2
            x2 = k
            k = q1
            q1 = q2
            q2 = k
            k = u1
            u1 = u2
            u2 = k
        if x2 > 0 - 240 and x1 < 240 and x2 - x1 > 0.7:
            dq = (q2 - q1) / (x2 - x1)
            dw = (u2 * q2 - u1 * q1) / (x2 - x1)
            x = x1
            if x < 0 - 242:
                x = 0 - 242
            xe = x2
            if xe > 242:
                xe = 242
            q = q1 + (x - x1) * dq
            w = u1 * q1 + (x - x1) * dw
            qa = q
            xa = x
            st = Q
            n = floor((xe - x) / st) + 1
            pensize(st + 1.5)
            c1 = BC[bc + sh]
            c2 = BC[bc + 2 + sh]
            len1 = len0 / bay
            top = h - camH
            glassy = 0
            if q1 + q2 > 0.8 and len1 * 7 < (x2 - x1) * 3:
                glassy = 1
            if xe - x < st + 2:
                pensize(xe - x + 0.5)
                n = 1
            x += st / 2
            if n > 1:
                n -= 1
            pencolor(c1)
            on = 0
            for _ in range(n):
                if glassy == 1:
                    if (w / q * len1) % 1 > 0.42:
                        if on == 0:
                            pencolor(c2)
                            on = 1
                    elif on == 1:
                        pencolor(c1)
                        on = 0
                a = HOR - camH * q
                if a < 0 - 185:
                    a = 0 - 185
                b = HOR + top * q
                if b > 185:
                    b = 185
                goto(x, a)
                down()
                goto(x, b)
                up()
                x += st
                q += dq * st
                w += dw * st
            if xe - xa > 8:
                qe = qa + (xe - xa) * dq
                if glassy == 1:
                    pencolor(c1)
                    hh = 0
                    for _ in range(floor(h / fl) + 1):
                        if hh + 11 < h:
                            bands(hh, 11)
                        hh += fl
                pencolor(BC[bc + 4])
                bands(h - 5, 5)

def bands(hh, w):
    if HOR + (hh - camH) * qa < 185 or HOR + (hh - camH) * qe < 185:
        if HOR + (hh + w - camH) * qa > 0 - 185 or HOR + (hh + w - camH) * qe > 0 - 185:
            d = w * qa
            if qe > qa:
                d = w * qe
            n = ceil(d / 4)
            if n > 24:
                n = 24
            pensize(d / n + 0.8)
            g = w / n
            y = hh + g / 2 - camH
            for _ in range(n):
                goto(xa + 1, HOR + y * qa)
                down()
                goto(xe - 1, HOR + y * qe)
                up()
                y += g
'''

HUD = r'''
def on_start():
    front()
    make('kind', 0)

def make(a, b):
    kind = 1
    for i in range(6):
        slot = i
        clone()
    kind = 2
    for i in range(5):
        slot = i
        clone()
    kind = 3
    slot = 0
    clone()
    for i in range(8):
        kind = 3 + i
        slot = 0
        clone()
    kind = 0

def on_title():
    hide()
    kind = 0

def on_draw():
    if kind > 0:
        hud()

def hud():
    show()
    if kind == 1:
        k = strlen(money)
        if slot <= k + 1:
            if slot > k:
                costume('usd')
            else:
                costume(join('n', letter(k + 1 - slot, money)))
            if slot > k:
                goto(224 - k * 13, 162)
            else:
                goto(237 - slot * 13, 162)
        else:
            hide()
    if kind == 2:
        goto(229 - slot * 18, 140)
        if slot <= stars:
            if seen > 60 and floor(frame / 6) % 2 == 0:
                costume('st0')
            else:
                costume('st1')
        else:
            costume('st0')
    if kind == 3:
        goto(196, 118)
        costume(join('gs', stars10))
    if kind == 4:
        goto(0 - 182, 163)
        costume(join('hb', ceil(php / 5)))
    if kind == 5:
        goto(0 - 182, 148)
        if pmode == 1 and CH[pcar] > 0:
            costume(join('cb', ceil(CH[pcar] / 5)))
        else:
            hide()
    if kind == 6:
        goto(0 - 188, 0 - 128)
        costume('map')
    if kind == 7:
        dot(tx, ty)
        costume('dt')
        if tx == 0 or floor(frame / 8) % 3 == 0:
            hide()
    if kind == 8:
        dot(px, py)
        costume('dp')
        point(pdir + 90 - 90)
    if kind == 9:
        goto(0, 152)
        costume('arrow')
        point(tdir)
        if tx == 0 or gs != 1:
            hide()
    if kind == 11:
        goto(176, 0 - 160)
        costume(join('wp', weapon))
        if pmode == 1:
            if CK[pcar] == 11:
                costume('wp6')
    if kind == 10:
        goto(0, 0)
        costume('red')
        ghost(100 - flash * 9)
        if flash == 0:
            hide()

def dot(x, y):
    goto(0 - 188 + (x - 1050) / 1620 * 84, 0 - 128 + (y - 1050) / 1620 * 84)
'''

TXT = r'''
def on_title():
    hide()
    kind = 0

def on_flag():
    hide()

def on_start():
    front()
    kind = 1
    clone()
    kind = 2
    clone()
    kind = 0

def on_draw():
    if kind == 1:
        if msg == '' or gs != 1:
            hide()
        else:
            costume(msg)
            goto(54, 0 - 116)
            show()
    if kind == 2:
        if big == '':
            hide()
        else:
            costume(big)
            goto(0, 40)
            front()
            show()
'''
TITLE = r'''
def on_title():
    goto(0, 0)
    front()
    show()

def on_start():
    hide()
'''
MUS = r'''
def on_start():
    broadcast('radio')

def on_radio():
    stopmusic()
    while True:
        if radio == 0:
            volume(0)
            wait(0.2)
        else:
            volume(38)
            soundwait(join('music', radio))

def stopmusic():
    stopsounds()
'''
ENG = r'''
def on_start():
    while True:
        if engine < 0 or gs == 0:
            volume(0)
            wait(0.05)
        else:
            volume(26)
            soundwait('engine')

def on_draw():
    if engine >= 0:
        k = engine
        while k > 3.2:
            k = k * 0.62
        pitch(k * 32 + engine * 9 - 60)
        volume(20 + engine * 2)
'''
SIR = r'''
def on_start():
    while True:
        if sirenv < 1:
            wait(0.1)
        else:
            volume(sirenv * 0.45)
            soundwait('siren')
'''

def build(path):
    Pj = Project()
    for k in list(gv): 
        if k == 'G_PI': del gv[k]
    gv.update(G)
    st = Target(Pj, 'Stage', gvars=gv, glists=gl)
    def add(t, name, im, cx=None, cy=None): t.png(name, art.png(im), im.width / 2 if cx is None else cx, im.height / 2 if cy is None else cy)
    add(st, 'sky', art.backdrop(HOR), 480, 360)

    r = Target(Pj, 'Engine3D', st, glists=dict(SK=[], ON=[], OX=[], OY=[], OZ=[], OS=[], CL=[], VX=[], VY=[], VZ=L0(4), VS=L0(4), RL=L0(200), RR=L0(200)),
               locals_=['ccx', 'ccy', 'slx', 'sly', 'vi', 'an', 'bc', 'bay', 'fl', 'fg', 'xa', 'xe', 'qa', 'qe', 'h', 'rh', 'rb'])
    r.svg('big', '<svg xmlns="http://www.w3.org/2000/svg" width="4000" height="4000" viewBox="0 0 4000 4000"><rect width="4000" height="4000" fill="#000"/></svg>', 2000, 2000)
    add(r, 'hills', art.hills(), 0, 75)
    for k, (c, kind) in enumerate((('#e8574a', 'sedan'), ('#3f7fd6', 'sedan'), ('#ffb52e', 'taxi'), ('#e9e4d8', 'van'), ('#2fa678', 'hatch'), ('#8b3fd1', 'sport'), ('#f4f1ea', 'cop'),
                                   ('#22c7d6', 'hyper'), ('#ff7a2f', 'muscle'), ('#e2412f', 'monster'), ('', 'tank'), ('#f4f1ea', 'hover'), ('#f2c230', 'buggy'), ('#c4203a', 'rod'))):
        f = art.car(c, kind)
        for i in range(24): add(r, f'c{k + 1}_{i}', f(i * 15), art.CARW / 2, art.CARB)
    f = art.car('#3b3440', 'sedan'); g = art.ramp()
    for i in range(24): add(r, f'w{i}', f(i * 15), art.CARW / 2, art.CARB); add(r, f'rp{i}', g(i * 15), art.CARW / 2, art.CARB)
    for i in range(12): add(r, f'fw{i}', art.wheel(i * 15), 160, 310)
    add(r, 'barrel', art.barrel(), 35, 92); add(r, 'gold', art.gold()); add(r, 'rubble', art.rubble(), 280, 90)
    looks = [('#1fa3a3', '#2f3358', '#e8b48c', '#5a3423', '#ff8a3d'), ('#d9576b', '#38405e', '#8a5a3c', '#231a1c', None), ('#f2d06b', '#5b4a7d', '#f0c3a0', '#c98a3b', None),
             ('#6c8f4e', '#4a3b36', '#d99f78', '#3a2a2a', '#e9e4d8'), ('#8d6fc9', '#27324a', '#6b4430', '#1c1618', None)]
    for i, l in enumerate(looks):
        f = art.person(*l)
        for fr in range(3):
            for a in range(12): add(r, f'p{i}{a + 12 * fr}', f(a * 30, fr), 45, 112)
        add(r, f'z{i}', art.downed(*l[:3]), 65, 56)
    f = art.person(*looks[0], gun=True)
    for fr in range(3):
        for a in range(12): add(r, f'h{a + 12 * fr}', f(a * 30, fr), 45, 112)
    add(r, 'tree1', art.tree(1), 100, 280); add(r, 'tree2', art.tree(4), 100, 280); add(r, 'lamp', art.lamp(), 50, 238)
    for t, ch, c in ((7, 'P', '#3d62c9'), (8, 'H', '#2f8f6b'), (9, 'G', '#a24fc4')):
        im = art.sign('' if t == 7 else ch, c)
        if t == 7: art.star(ImageDraw.Draw(im), 60, 52, 34, '#ffd23f')
        add(r, f'sg{t}', im, 60, 130)
    for k, im in art.fx().items(): add(r, 'x' + k[1:] if k[0] == 'e' else k, im, None, 405 if k == 'mark' else None)
    r.code(REND)

    m = Target(Pj, 'Game', st, locals_=['epr', 'rpr', 'qpr', 'ppr', 'cdist', 'hit'])
    add(m, 'x', Image.new('RGBA', (4, 4)))
    S = sound.all_sounds()
    for k in ('shot', 'crash', 'boom', 'coin', 'win', 'fail', 'door', 'horn', 'hit', 'spray', 'launch', 'wave'): m.wav(k, *S[k])
    m.code(MAIN)
    ex = []
    for n, src, sn in (('Radio', MUS, ('music1', 'music2')), ('CarSound', ENG, ('engine',)), ('Siren', SIR, ('siren',))):
        t = Target(Pj, n, st); add(t, 'x', Image.new('RGBA', (4, 4)))
        for k in sn: t.wav(k, *S[k])
        t.code(src); ex.append(t)

    h = Target(Pj, 'HUD', st, locals_=['kind', 'slot'])
    for d in '0123456789':
        add(h, 'n' + d, art.text(d, 34, f=art.FX))
    for i in range(11): add(h, f'gs{i}', art.text(f'★ {i} / 10', 28, '#ffd23f', f='C:/Windows/Fonts/seguisym.ttf'))
    for i, n in enumerate(WEAP + ['CANNON']): add(h, f'wp{i + 1}', art.text(f'{i + 1}  {n}' if i < 5 else n, 25, box=(33, 24, 58, 215)))
    add(h, 'usd', art.text('$', 34, '#8fe388', f=art.FX))
    for i in (0, 1): add(h, f'st{i}', art.aa(44, 44, lambda d, s, im, i=i: (art.star(d, 22 * s, 23 * s, 21 * s, '#21183a'), art.star(d, 22 * s, 23 * s, 15 * s, '#ffd23f' if i else '#5b4f78'))))
    for p, c in (('hb', '#ff5d6e'), ('cb', '#6fc3e8')):
        for i in range(21):
            def bar(d, s, im, i=i, c=c):
                d.rounded_rectangle([0, 0, 200 * s, 22 * s], 8 * s, fill='#21183a')
                if i: d.rounded_rectangle([4 * s, 4 * s, (4 + 192 * i / 20) * s, 18 * s], min(5, 4.8 * i) * s, fill=c)
            add(h, f'{p}{i}', art.aa(202, 24, bar, 3))
    mp = Image.new('RGB', (184, 184), '#4a4560'); d = ImageDraw.Draw(mp); K = 168 / 1620
    for c in range(100):
        x, y = c % 10, c // 10
        if 0 < x < 6 and 0 < y < 6:
            t = MAP[c]; a, b = 92 + (x * 300 + 45 - 1050) * K, 92 - (y * 300 + 255 - 1050) * K
            d.rectangle([a, b, a + 210 * K, b + 210 * K], fill={4: '#7fa85f', 14: '#ff6d88', 13: '#f2c14e', 6: '#22c7d6', 15: '#ff8a3d', 7: '#5b86ff', 8: '#3fc08d', 9: '#d06bff'}.get(t, '#a79db3'))
    mk = Image.new('L', mp.size); ImageDraw.Draw(mk).rounded_rectangle([0, 0, 183, 183], 16, fill=235); mp.putalpha(mk)
    ImageDraw.Draw(mp).rounded_rectangle([0, 0, 183, 183], 16, outline='#21183a', width=5); add(h, 'map', mp)
    add(h, 'dt', art.aa(22, 22, lambda d, s, im: (d.ellipse([0, 0, 22 * s, 22 * s], fill='#21183a'), d.ellipse([4 * s, 4 * s, 18 * s, 18 * s], fill='#ffd23f'))))
    tri = lambda q: [(q[0], q[1] - q[2]), (q[0] + q[2] * .75, q[1] + q[2] * .7), (q[0], q[1] + q[2] * .35), (q[0] - q[2] * .75, q[1] + q[2] * .7)]
    def arrow(sz, c): return art.aa(sz, sz, lambda d, s, im: (d.polygon(tri((sz / 2 * s, sz / 2 * s, sz / 2 * s)), fill='#21183a'), d.polygon(tri((sz / 2 * s, sz / 2 * s, sz * .34 * s)), fill=c))).rotate(-90)
    add(h, 'dp', arrow(26, '#fff7e6')); add(h, 'arrow', arrow(56, '#ffd23f'))
    add(h, 'red', Image.new('RGBA', (960, 720), '#ff2f45'))
    h.code(HUD)

    x = Target(Pj, 'Text', st, locals_=['kind'])
    TIPS = ['Welcome to Lipograd. Go anywhere, do anything.', 'Walk to a car and press E to take it.', 'Keys 1 to 5 change your weapon. SPACE shoots.',
            'Everything breaks: cars, trees, barrels, even buildings.', 'Hit the orange ramps at full speed.', 'The yellow arrow points to the next golden star.']
    import textwrap
    for i, s in enumerate(TIPS): add(x, f'tip{i + 1}', art.text('\n'.join(textwrap.wrap(s, 40)), 25, box=(33, 24, 58, 215)))
    for i, s in enumerate(NAMES): add(x, f'cn{i + 1}', art.text(s, 44, '#7dfcff', 7, f=art.FX))
    for k, s in (('stunt', 'STUNT JUMP!'), ('down', 'BUILDING DOWN!  +$500'), ('gold', 'GOLDEN STAR!  +$250')): add(x, k, art.text(s, 34, '#ffd23f', 6, f=art.FX))
    for k, s in (('cops0', 'Police: OFF'), ('cops1', 'Police: ON'), ('fixed', 'Repaired. The police forgot about you.')): add(x, k, art.text(s, 25, box=(33, 24, 58, 215)))
    for k, s, c in (('dead', 'KNOCKED OUT', '#ff5d6e'), ('busted', 'CAUGHT', '#6fa8ff'), ('win', 'ALL 10 STARS!\nLipograd is yours.', '#ffd23f')):
        add(x, k, art.text(s, 76 if len(s) < 14 else 60 if len(s) < 20 else 44, c, 9, f=art.FX))
    x.code(TXT)
    ti = Target(Pj, 'Title', st); add(ti, 'title', art.title(), 480, 360); ti.code(TITLE)
    st.finish()
    for i, t in enumerate([r, m] + ex + [h, x, ti]): t.finish(i + 1, visible=t is ti)
    st.t['broadcasts'] = {i: n for n, i in Pj.bc.items()}
    Pj.save(path); print(path, sum(len(t.blocks) for t in [r, m, h, x, ti] + ex), 'blocks', len(r.costumes), 'pictures')

if __name__ == '__main__': build(sys.argv[1] if len(sys.argv) > 1 else 'Lipograd.sb3')
