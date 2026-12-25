"""Headless test in a real Scratch engine. npm i @turbowarp/scaffolding; pip install playwright
python test_run.py <folder with node_modules> <output folder> [scenario ...]"""
import sys, http.server, threading, functools, pathlib, time, json
from playwright.sync_api import sync_playwright
NPM, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); HERE = pathlib.Path(__file__).resolve().parent.parent
PAGE = '''<body style="margin:0;background:#000"><div id=a style="width:960px;height:720px"></div><script src="/s.js"></script><script>
const errs=[];window.onerror=(m)=>errs.push(m);
async function go(comp){const s=new Scaffolding.Scaffolding();s.width=480;s.height=360;s.resizeMode='preserve-ratio';s.setup();s.appendTo(document.getElementById('a'));window.vm=s.vm;
vm.setCompilerOptions({enabled:comp});vm.on('COMPILE_ERROR',(t,e)=>errs.push('compile '+e));
await s.loadProject(await (await fetch('/g.sb3')).arrayBuffer());window.sc=s;s.start();
window.st=vm.runtime.getTargetForStage();
window.V=n=>{const v=Object.values(st.variables).find(v=>v.name===n);return v&&v.value};
window.S=(n,x)=>{Object.values(st.variables).find(v=>v.name===n).value=x};
window.K=(k,d)=>vm.postIOData('keyboard',{key:k,isDown:d});
window.fr=0;vm.runtime.on('RUNTIME_STEP_START',()=>{});const o=vm.runtime._step.bind(vm.runtime);window.ms=0;vm.runtime._step=()=>{const t=performance.now();o();ms+=performance.now()-t;fr++};
}</script>'''
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        b = {'/s.js': NPM / 'node_modules/@turbowarp/scaffolding/dist/scaffolding-min.js', '/g.sb3': HERE / 'Lipograd.sb3'}.get(s.path)
        b = b.read_bytes() if b else PAGE.encode(); s.send_response(200); s.send_header('Content-Type', 'text/javascript' if s.path == '/s.js' else 'text/html'); s.end_headers(); s.wfile.write(b)
class S(http.server.ThreadingHTTPServer): request_queue_size = 64  # 8 browsers connect at once
def server():
    v = S(('127.0.0.1', 0), H); threading.Thread(target=v.serve_forever, daemon=True).start(); return v.server_port
def run(name, fn, comp=True):
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, channel='chrome', args=['--mute-audio', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'])
        g = b.new_page(viewport=dict(width=960, height=720)); g.on('console', lambda m: print('  [console]', m.text[:300]) if m.type == 'error' else None)
        g.goto(f'http://127.0.0.1:{PORT}/'); g.evaluate(f'go({str(comp).lower()})'); time.sleep(1.2)
        shot = lambda n: g.screenshot(path=str(OUT / f'{name}_{n}.png'))
        J = lambda c: g.evaluate(c)
        def fps(s=3):
            J('fr=0;ms=0'); time.sleep(s); r = J('[fr,ms/fr]'); return f'{r[0] / s:.1f} fps, {r[1]:.1f} ms per frame'
        try: fn(J, shot, fps)
        finally: print(name, 'errors:', J('errs')); b.close()
def start(J): J("K(' ',true)"); time.sleep(.3); J("K(' ',false)"); time.sleep(.5)
STATE = "['gs','px','py','pmode','php','heat','stars','money','stars10','weapon','camA'].map(k=>k+'='+(+V(k)).toFixed(1)).join(' ')"
def tap(J, k, t=.15): J(f"K('{k}',true)"); time.sleep(t); J(f"K('{k}',false)")
def put(J, x, y, d): J(f"S('px',{x});S('py',{y});S('pdir',{d});S('camA',{d})")
def drive(J, car, x, y, d): J(f"V('CX')[{car - 1}]={x};V('CY')[{car - 1}]={y};V('CD')[{car - 1}]={d};V('CS')[{car - 1}]=2;V('CVX')[{car - 1}]=0;V('CVY')[{car - 1}]=0;V('CZ')[{car - 1}]=0;V('CVZ')[{car - 1}]=0;S('pcar',{car});S('pmode',1);S('camA',{d});S('pdir',{d})")
def s_meet(J, shot, fps):
    """start at the car meet; enter every show car"""
    shot('0title'); start(J); time.sleep(.6); shot('1meet'); print(fps(2)); got = []
    for i in range(11, 19):
        J("S('pmode',0)"); J(f"S('px',V('CX')[{i - 1}]+31*Math.sin(V('CD')[{i - 1}]*Math.PI/180));S('py',V('CY')[{i - 1}]+31*Math.cos(V('CD')[{i - 1}]*Math.PI/180))"); time.sleep(.1); tap(J, 'e')
        got.append(J("+V('pmode')&&+V('pcar')")); time.sleep(.25)
        if i in (11, 17, 18): shot(f'car{i}')
        J(f"V('CS')[{i - 1}]=3")
    print('entered', got); assert got == list(range(11, 19))
def s_guns(J, shot, fps):
    """every weapon: car, prop and building must take damage"""
    start(J); J("S('copoff',1)"); res = {}
    for w in range(1, 6):
        put(J, 1050, 1190, 90); J("V('CX')[17]=1130;V('CY')[17]=1190;V('CS')[17]=3;V('CK')[17]=9;V('CH')[17]=100;V('CZ')[17]=0;V('CVZ')[17]=0;V('CVX')[17]=0;V('CVY')[17]=0;S('php',100)")
        tap(J, str(w)); J("K(' ',true)"); time.sleep(.45); shot(f'gun{w}'); time.sleep(.6); J("K(' ',false)"); res[w] = round(100 - J("+V('CH')[17]"))
    print('car damage by weapon', res); assert min(res.values()) > 0
    put(J, 452, 545, 0); tap(J, '1'); n = J("V('PRT').filter(x=>x>0).length"); put(J, 552, 470, 0); J("K(' ',true)"); time.sleep(1); J("K(' ',false)"); print('props broken', n, '->', J("V('PRT').filter(x=>x>0).length"))
    put(J, 1350, 1190, 0); J("S('php',100)"); tap(J, '4'); time.sleep(.5); shot('tower0'); J("K(' ',true)"); time.sleep(3.6); J("K(' ',false)"); shot('tower1'); time.sleep(1.2); shot('tower2'); time.sleep(1); shot('tower3')
    assert J("V('BDN')[44]") > 0, 'the tower in front must fall'
    print(J("V('BDN').map((v,i)=>v?i+':'+v+' h='+V('HM')[i]:'').filter(x=>x).join()"), 'buildings down', J("V('BDN').filter(x=>x>0).length"), J(STATE)); assert J("V('BDN').filter(x=>x>0).length") >= 1
def s_stunt(J, shot, fps):
    """ramp jump, boost pad, hover hop, monster truck crush"""
    start(J); J("S('copoff',1)"); drive(J, 11, 1050, 560, 0); J("K('ArrowUp',true)"); z = 0
    for i in range(26):
        time.sleep(.08); v = J("+V('CZ')[10]")
        if v > 22 and z <= 22: shot('jump')
        z = max(z, v)
    J("K('ArrowUp',false)"); print('jump height', round(z, 1), J(STATE)); assert z > 15
    drive(J, 15, 1500, 640, 0); time.sleep(.2); J("K(' ',true)"); time.sleep(.35); shot('hover'); J("K(' ',false)")
    drive(J, 17, 1222, 940, 0); J("V('CX')[17]=1222;V('CY')[17]=1060;V('CS')[17]=3;V('CH')[17]=100;K('ArrowUp',true)"); time.sleep(1); shot('crush'); print('crushed car health', J("+V('CH')[17]"))
def s_sights(J, shot, fps):
    start(J); J("S('copoff',1)")
    for n, x, y, d in (('pyramid', 1050, 1160, 0), ('wheel', 900, 1230, 315), ('shop', 900, 900, 330), ('stunt', 1050, 560, 0), ('barrels', 640, 480, 225), ('sea', 1790, 700, 90)): put(J, x, y, d); time.sleep(.5); shot(n)
def s_stars(J, shot, fps):
    start(J)
    for i in range(10): J(f"S('php',100);S('px',V('GX')[{i}]);S('py',V('GY')[{i}])"); time.sleep(.2)
    shot('win'); print('golden stars', J("+V('stars10')")); assert J("+V('stars10')") == 10
def s_chase(J, shot, fps):
    start(J); drive(J, 11, 1000, 878, 90); J("S('heat',75);K('ArrowUp',true)"); m = []
    for i in range(14):
        time.sleep(.6); tap(J, 'ArrowRight', .3); J("S('php',Math.max(60,V('php')));V('CH')[10]=100"); m.append(int(J("Math.min(...V('CX').map((x,i)=>V('CS')[i]==4?Math.hypot(x-V('px'),V('CY')[i]-V('py')):9999))")))
        if i in (5, 10): shot(str(i))
    print('closest police car', m, J(STATE)); assert min(m) < 120
def s_traffic(J, shot, fps):
    start(J); time.sleep(3); mv = tot = 0
    for _ in range(25):
        p = J("[V('CX').slice(),V('CY').slice()]"); time.sleep(.8); r = J("[V('CX').slice(),V('CY').slice(),V('CS').slice()]")
        for i in range(6):
            if r[2][i] == 1: tot += 1; mv += abs(r[0][i] - p[0][i]) + abs(r[1][i] - p[1][i]) > 8
    print(f'traffic: {mv} of {tot} samples move', J("V('PS').join()")); assert mv > tot * .85 and tot > 80
def s_chaos(J, shot, fps):
    """random keys; no NaN, nobody leaves the city"""
    import random; random.seed(4); start(J); bad = 0
    for i in range(90):
        k = random.choice(['ArrowUp'] * 5 + ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'e', ' ', 'f', '3', '4', '5', '2']); J(f"K('{k}',true)"); time.sleep(.3 if len(k) > 1 or k in ' f' else .1)
        if k != 'ArrowUp': J(f"K('{k}',false)")
        bad += not J("[...V('CX'),...V('CY'),...V('CD'),...V('CZ'),V('px'),V('py'),V('camA'),V('php')].every(v=>isFinite(+v)) && V('px')>200 && V('px')<1900 && V('py')>200 && V('py')<1900")
        if i in (40, 89): shot(str(i))
    print('bad states:', bad, J(STATE), fps(2)); assert bad == 0
def s_vanilla(J, shot, fps):
    """interpreter instead of the TurboWarp compiler"""
    start(J); print('no compiler', fps(4)); J("S('Q',8)"); print('low quality', fps(3)); shot('1')
def s_demo(J, shot, fps):
    """frames for the README animation"""
    start(J); J("S('copoff',1);S('tip',6);S('msgt',1)"); n = [0]
    def rec(k):
        for _ in range(k): shot(f'{n[0]:03d}'); n[0] += 1
    rec(6); drive(J, 11, 1050, 420, 0); J("K('ArrowUp',true)"); rec(26); J("K('ArrowUp',false)")
    J(f"V('CS')[10]=3;S('pmode',0);S('php',100)"); put(J, 1290, 1180, 20); tap(J, '4', .05); J("K(' ',true)"); rec(66); J("K(' ',false)")
SC = {k[2:]: v for k, v in globals().items() if k.startswith('s_')}
if __name__ == '__main__':
    PORT = server(); ts = []
    for n in (sys.argv[3:] or [k for k in SC if k != 'demo']):
        t = threading.Thread(target=run, args=(n, SC[n], n != 'vanilla')); t.start(); ts.append(t)
        if n == 'vanilla': t.join()
    [t.join() for t in ts]
