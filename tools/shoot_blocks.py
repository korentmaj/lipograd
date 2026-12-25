"""Pictures of the real Scratch blocks, taken in the TurboWarp editor. python tools/shoot_blocks.py <output folder>"""
import time, sys, pathlib
from playwright.sync_api import sync_playwright
U = 'https://raw.githubusercontent.com/korentmaj/lipograd/main/Lipograd.sb3'
HERE = pathlib.Path(__file__).resolve().parent.parent; OUT = pathlib.Path(sys.argv[1])
WANT = {'Engine3D': ['frame3d', 'bill', 'vert', 'hip', 'face'], 'Game': ['update', 'ramps', 'booms', 'fire']}
JS = '''([name, z]) => { const S = window.ScratchBlocks || Blockly, ws = S.getMainWorkspace();
  const b = ws.getTopBlocks(true).find(b => { const p = b.type === 'procedures_definition' && b.getInputTargetBlock('custom_block'); return p && p.getProcCode().split(' ')[0] === name });
  if (!b) return null; const g = b.getSvgRoot(); [g, ...g.querySelectorAll('g')].forEach(e => { if (e.style.display === 'none') e.style.display = ''; if (e.getAttribute('display') === 'none') e.removeAttribute('display') }); const r = g.getBBox();
  document.getElementById('shot')?.remove(); const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.id = 'shot'; s.setAttribute('class', 'blocklySvg');
  const w = (r.width + 40) * z, h = (r.height + 40) * z; s.setAttribute('viewBox', `${r.x - 20} ${r.y - 20} ${r.width + 40} ${r.height + 40}`);
  s.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px;z-index:99999;background:#f9f9f9`; const c = g.cloneNode(true); c.removeAttribute('transform'); s.appendChild(c);
  const host = document.createElement('div'); host.id = 'host'; document.getElementById('host')?.remove(); host.className = document.querySelector('.injectionDiv').className; host.style.cssText = `position:absolute;left:0;top:0;width:${w}px;height:${h}px;z-index:99999;overflow:visible`; host.appendChild(s); document.body.appendChild(host);
  return [w, h] }'''
SCROLL = '''n => { const S = window.ScratchBlocks || Blockly, ws = S.getMainWorkspace(); const b = ws.getTopBlocks(true).find(b => { const p = b.type === 'procedures_definition' && b.getInputTargetBlock('custom_block'); return p && p.getProcCode().split(' ')[0] === n }); const q = b.getRelativeToSurfaceXY(); ws.setScale(.6); const m = ws.getMetrics(); ws.scrollbar.set(q.x * .6 - m.contentLeft - 20, q.y * .6 - m.contentTop - 20) }'''
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, channel='chrome', args=['--mute-audio', '--ignore-gpu-blocklist'])
    g = b.new_context(viewport=dict(width=1600, height=1000), device_scale_factor=1.25, locale='en-US').new_page()
    g.route(U, lambda r: r.fulfill(body=(HERE / 'Lipograd.sb3').read_bytes(), headers={'access-control-allow-origin': '*'}))
    g.goto('https://turbowarp.org/editor?project_url=' + U); g.wait_for_function('window.vm && vm.runtime.targets.length>5', timeout=40000); time.sleep(3)
    for sprite, names in WANT.items():
        g.evaluate("n => vm.setEditingTarget(vm.runtime.targets.find(t => t.getName() === n).id)", sprite); time.sleep(3)
        for n in names:
            g.evaluate("document.getElementById('host')?.remove()"); g.set_viewport_size(dict(width=1600, height=1000)); g.evaluate(SCROLL, n); time.sleep(.8)
            wh = g.evaluate(JS, [n, .7]); print(sprite, n, wh)
            if wh: g.set_viewport_size(dict(width=max(1600, int(wh[0]) + 1), height=min(4000, max(1000, int(wh[1]) + 1)))); g.screenshot(path=str(OUT / f'{n}.png'), clip=dict(x=0, y=0, width=wh[0], height=min(4000, wh[1])))
        g.evaluate("document.getElementById('host')?.remove()"); g.set_viewport_size(dict(width=1600, height=1000)); time.sleep(.5)
        print(g.evaluate('''() => { const S = window.ScratchBlocks || Blockly, ws = S.getMainWorkspace(), o = ws.getTopBlocks(true).map(b => [b.getRelativeToSurfaceXY().y, b.getHeightWidth().height]); let bad = 0; for (let i = 1; i < o.length; i++) if (o[i][0] < o[i-1][0] + o[i-1][1]) bad++; return 'scripts ' + o.length + ', overlapping ' + bad }'''))
        g.evaluate(SCROLL, {'Engine3D': 'vert', 'Game': 'ramps'}[sprite]); time.sleep(1)
        g.screenshot(path=str(OUT / f'editor_{sprite}.png'))
    b.close()
