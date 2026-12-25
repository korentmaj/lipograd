"""A small compiler: a subset of Python -> Scratch 3 blocks (.sb3)."""
import ast, json, hashlib, zipfile

BIN = {ast.Add: 'operator_add', ast.Sub: 'operator_subtract', ast.Mult: 'operator_multiply',
       ast.Div: 'operator_divide', ast.Mod: 'operator_mod'}
MATH = {'sin': 'sin', 'cos': 'cos', 'atan': 'atan', 'abs': 'abs', 'floor': 'floor', 'sqrt': 'sqrt', 'ceil': 'ceiling'}
# name -> (opcode, [inputs])
STMT = {
    'goto': ('motion_gotoxy', ['X', 'Y']), 'point': ('motion_pointindirection', ['DIRECTION']),
    'size': ('looks_setsizeto', ['SIZE']), 'hide': ('looks_hide', []), 'show': ('looks_show', []),
    'wait': ('control_wait', ['DURATION']), 'erase': ('pen_clear', []), 'stamp': ('pen_stamp', []),
    'down': ('pen_penDown', []), 'up': ('pen_penUp', []), 'pensize': ('pen_setPenSizeTo', ['SIZE']),
    'pencolor': ('pen_setPenColorToColor', ['COLOR']), 'volume': ('sound_setvolumeto', ['VOLUME']),
    'resettimer': ('sensing_resettimer', []), 'stopsounds': ('sound_stopallsounds', []),
}

class Project:
    def __init__(s): s.targets, s.assets, s.n, s.bc = [], {}, 0, {}
    def uid(s, p='b'): s.n += 1; return f'{p}{s.n}'
    def asset(s, data, ext):
        h = hashlib.md5(data).hexdigest(); s.assets[f'{h}.{ext}'] = data; return h
    def save(s, path):
        pj = {'targets': s.targets, 'monitors': [], 'extensions': ['pen'],
              'meta': {'semver': '3.0.0', 'vm': '2.3.0', 'agent': 'lipograd'}}
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('project.json', json.dumps(pj, ensure_ascii=False))
            for k, v in s.assets.items(): z.writestr(k, v)

class Target:
    def __init__(s, P, name, stage=None, gvars=None, glists=None, locals_=()):
        s.P, s.name, s.stage = P, name, stage
        s.vars, s.lists, s.blocks, s.costumes, s.sounds, s.procs = {}, {}, {}, [], [], {}
        for k, v in (gvars or {}).items(): s.vars[k] = [P.uid('v'), v]
        for k, v in (glists or {}).items(): s.lists[k] = [P.uid('l'), v]
        for k in locals_: s.vars[k] = [P.uid('v'), 0]
        s.y = 0
    def png(s, name, data, cx, cy, res=2):
        s.costumes.append(dict(name=name, bitmapResolution=res, dataFormat='png', assetId=s.P.asset(data, 'png'),
                               rotationCenterX=cx, rotationCenterY=cy))
    def svg(s, name, txt, cx, cy):
        s.costumes.append(dict(name=name, dataFormat='svg', assetId=s.P.asset(txt.encode(), 'svg'),
                               rotationCenterX=cx, rotationCenterY=cy))
    def wav(s, name, data, rate, n):
        s.sounds.append(dict(name=name, dataFormat='wav', format='', rate=rate, sampleCount=n, assetId=s.P.asset(data, 'wav')))
    def finish(s, layer=0, visible=False):
        for c in s.costumes + s.sounds: c['md5ext'] = f"{c['assetId']}.{c['dataFormat']}"
        for b in s.blocks.values(): b['inputs'] = {k: v for k, v in b['inputs'].items() if v is not None}
        t = dict(isStage=s.stage is None, name=s.name, variables={v[0]: [k, v[1]] for k, v in s.vars.items()},
                 lists={v[0]: [k, v[1]] for k, v in s.lists.items()},
                 broadcasts={}, blocks=s.blocks, comments={}, currentCostume=0, costumes=s.costumes, sounds=s.sounds, volume=100,
                 layerOrder=layer)
        if s.stage is None:
            t.update(tempo=60, videoTransparency=50, videoState='off', textToSpeechLanguage=None)
        else:
            t.update(visible=visible, x=0, y=0, size=100, direction=90, draggable=False, rotationStyle='all around')
        s.P.targets.append(t); s.t = t

    # --- compiling ---
    def new(s, op, inputs=None, fields=None, **kw):
        i = s.P.uid(); s.blocks[i] = dict(opcode=op, next=None, parent=None, inputs=inputs or {}, fields=fields or {},
                                         shadow=False, topLevel=False, **kw)
        for v in s.blocks[i]['inputs'].values():
            if v:
                for x in v[1:]:
                    if isinstance(x, str) and x in s.blocks: s.blocks[x]['parent'] = i
        return i
    def shadow(s, op, field, val):
        i = s.new(op, fields={field: [val, None]}); s.blocks[i]['shadow'] = True; return i
    def find(s, n, kind):
        for t in (s, s.stage):
            if t is not None and n in getattr(t, kind): return getattr(t, kind)[n][0]
    def var(s, n):
        if n in s.args: raise Exception(f'arg {n}')
        i = s.find(n, 'vars')
        if i: return n, i
        full = f'{s.proc}.{n}'
        if full not in s.vars: s.vars[full] = [s.P.uid('v'), 0]
        return full, s.vars[full][0]
    def lst(s, n):
        i = s.find(n.id, 'lists')
        if not i: raise Exception(f'{s.name}: list {n.id}')
        return [n.id, i]
    def inp(s, e):
        """value -> block input"""
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.USub) and isinstance(e.operand, ast.Constant):
            return [1, [10, str(-e.operand.value)]]
        if isinstance(e, ast.Constant): return [1, [10, str(e.value)]]
        if isinstance(e, ast.Name) and e.id not in s.args:
            n, i = s.var(e.id); return [3, [12, n, i], [10, '']]
        return [3, s.expr(e), [10, '']]
    def expr(s, e):
        if isinstance(e, ast.Name): return s.new('argument_reporter_string_number', fields={'VALUE': [e.id, None]})
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.USub):
            return s.new('operator_subtract', {'NUM1': [1, [4, '0']], 'NUM2': s.inp(e.operand)})
        if isinstance(e, ast.BinOp): return s.new(BIN[type(e.op)], {'NUM1': s.inp(e.left), 'NUM2': s.inp(e.right)})
        if isinstance(e, ast.Subscript):
            return s.new('data_itemoflist', {'INDEX': s.inp(e.slice)}, {'LIST': s.lst(e.value)})
        if isinstance(e, ast.Call):
            f, a = e.func.id, e.args
            if f in MATH: return s.new('operator_mathop', {'NUM': s.inp(a[0])}, {'OPERATOR': [MATH[f], None]})
            if f == 'round': return s.new('operator_round', {'NUM': s.inp(a[0])})
            if f == 'rnd': return s.new('operator_random', {'FROM': s.inp(a[0]), 'TO': s.inp(a[1])})
            if f == 'join': return s.new('operator_join', {'STRING1': s.inp(a[0]), 'STRING2': s.inp(a[1])})
            if f == 'letter': return s.new('operator_letter_of', {'LETTER': s.inp(a[0]), 'STRING': s.inp(a[1])})
            if f == 'strlen': return s.new('operator_length', {'STRING': s.inp(a[0])})
            if f == 'len': return s.new('data_lengthoflist', {}, {'LIST': s.lst(a[0])})
            if f == 'timer': return s.new('sensing_timer')
        raise Exception(f'{s.name}.{s.proc}: expression {ast.dump(e)}')
    def cond(s, e):
        N = s.new
        if isinstance(e, ast.BoolOp):
            op = 'operator_and' if isinstance(e.op, ast.And) else 'operator_or'
            r = s.cond(e.values[0])
            for v in e.values[1:]: r = N(op, {'OPERAND1': [2, r], 'OPERAND2': [2, s.cond(v)]})
            return r
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not): return N('operator_not', {'OPERAND': [2, s.cond(e.operand)]})
        if isinstance(e, ast.Compare):
            assert len(e.ops) == 1
            t = type(e.ops[0]); L, R = e.left, e.comparators[0]
            m = {ast.Eq: ('operator_equals', 0), ast.NotEq: ('operator_equals', 1), ast.Lt: ('operator_lt', 0), ast.Gt: ('operator_gt', 0),
                 ast.LtE: ('operator_gt', 1), ast.GtE: ('operator_lt', 1)}[t]
            r = N(m[0], {'OPERAND1': s.inp(L), 'OPERAND2': s.inp(R)})
            return N('operator_not', {'OPERAND': [2, r]}) if m[1] else r
        if isinstance(e, ast.Call) and e.func.id == 'key':
            return N('sensing_keypressed', {'KEY_OPTION': [1, s.shadow('sensing_keyoptions', 'KEY_OPTION', e.args[0].value)]})
        return N('operator_not', {'OPERAND': [2, N('operator_equals', {'OPERAND1': s.inp(e), 'OPERAND2': [1, [10, '0']]})]})
    def body(s, stmts, parent=None):
        first = prev = None
        for st in stmts:
            for b in s.stmt(st):
                if prev: s.blocks[prev]['next'] = b; s.blocks[b]['parent'] = prev
                else: first = b
                prev = b
        return first
    def sub(s, stmts):
        b = s.body(stmts); return [2, b] if b else None
    def setv(s, n, val): v = s.var(n); return s.new('data_setvariableto', {'VALUE': val}, {'VARIABLE': list(v)})
    def chg(s, n, val): v = s.var(n); return s.new('data_changevariableby', {'VALUE': val}, {'VARIABLE': list(v)})
    def stmt(s, x):
        N = s.new
        if isinstance(x, ast.Pass): return []
        if isinstance(x, ast.Assign):
            t = x.targets[0]
            if isinstance(t, ast.Name): return [s.setv(t.id, s.inp(x.value))]
            return [N('data_replaceitemoflist', {'INDEX': s.inp(t.slice), 'ITEM': s.inp(x.value)}, {'LIST': s.lst(t.value)})]
        if isinstance(x, ast.AugAssign):
            t = x.target
            if isinstance(t, ast.Name) and isinstance(x.op, ast.Add): return [s.chg(t.id, s.inp(x.value))]
            if isinstance(t, ast.Name) and isinstance(x.op, ast.Sub) and isinstance(x.value, ast.Constant):
                return [s.chg(t.id, [1, [10, str(-x.value.value)]])]
            return s.stmt(ast.Assign([t], ast.BinOp(t, x.op, x.value)))
        if isinstance(x, ast.If):
            c = [2, s.cond(x.test)]
            if x.orelse: return [N('control_if_else', {'CONDITION': c, 'SUBSTACK': s.sub(x.body), 'SUBSTACK2': s.sub(x.orelse)})]
            return [N('control_if', {'CONDITION': c, 'SUBSTACK': s.sub(x.body)})]
        if isinstance(x, ast.While):
            if isinstance(x.test, ast.Constant): return [N('control_forever', {'SUBSTACK': s.sub(x.body)})]
            return [N('control_repeat_until', {'CONDITION': [2, s.cond(ast.UnaryOp(ast.Not(), x.test))], 'SUBSTACK': s.sub(x.body)})]
        if isinstance(x, ast.For):
            n = s.inp(x.iter.args[0])
            if x.target.id == '_': return [N('control_repeat', {'TIMES': n, 'SUBSTACK': s.sub(x.body)})]
            inc = ast.AugAssign(ast.Name(x.target.id), ast.Add(), ast.Constant(1))
            return [s.setv(x.target.id, [1, [10, '0']]), N('control_repeat', {'TIMES': n, 'SUBSTACK': s.sub([inc] + x.body)})]
        if isinstance(x, ast.Return):
            return [N('control_stop', fields={'STOP_OPTION': ['this script', None]},
                      mutation=dict(tagName='mutation', children=[], hasnext='false'))]
        if isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant): return []
        c = x.value
        if isinstance(c.func, ast.Attribute):
            L = {'LIST': s.lst(c.func.value)}; m = c.func.attr
            if m == 'append': return [N('data_addtolist', {'ITEM': s.inp(c.args[0])}, L)]
            if m == 'clear': return [N('data_deletealloflist', {}, L)]
            if m == 'pop': return [N('data_deleteoflist', {'INDEX': s.inp(c.args[0])}, L)]
            if m == 'insert': return [N('data_insertatlist', {'INDEX': s.inp(c.args[0]), 'ITEM': s.inp(c.args[1])}, L)]
        f, a = c.func.id, c.args
        if f in STMT: return [N(STMT[f][0], {k: s.inp(v) for k, v in zip(STMT[f][1], a)})]
        def menu(op, key, sop, sf):
            if isinstance(a[0], ast.Constant): return N(op, {key: [1, s.shadow(sop, sf, a[0].value)]})
            return N(op, {key: [3, s.inp(a[0])[1], s.shadow(sop, sf, '')]})
        if f == 'costume': return [menu('looks_switchcostumeto', 'COSTUME', 'looks_costume', 'COSTUME')]
        if f == 'sound': return [menu('sound_play', 'SOUND_MENU', 'sound_sounds_menu', 'SOUND_MENU')]
        if f == 'soundwait': return [menu('sound_playuntildone', 'SOUND_MENU', 'sound_sounds_menu', 'SOUND_MENU')]
        if f == 'pitch': return [N('sound_seteffectto', {'VALUE': s.inp(a[0])}, {'EFFECT': ['PITCH', None]})]
        if f == 'ghost': return [N('looks_seteffectto', {'VALUE': s.inp(a[0])}, {'EFFECT': ['GHOST', None]})]
        if f == 'front': return [N('looks_gotofrontback', fields={'FRONT_BACK': ['front', None]})]
        if f == 'clone': return [N('control_create_clone_of', {'CLONE_OPTION': [1, s.shadow('control_create_clone_of_menu', 'CLONE_OPTION', '_myself_')]})]
        if f == 'broadcast':
            n = a[0].value; return [N('event_broadcast', {'BROADCAST_INPUT': [1, [11, n, s.P.bc.setdefault(n, f'bc_{n}')]]})]
        if f in s.procs:
            p = s.procs[f]; assert len(a) == len(p['args']), f
            return [N('procedures_call', {i: s.inp(v) for i, v in zip(p['ids'], a)},
                      mutation=dict(tagName='mutation', children=[], proccode=p['code'], argumentids=json.dumps(p['ids']), warp='true'))]
        raise Exception(f'{s.name}.{s.proc}: statement {f}')
    def code(s, src):
        fs = [f for f in ast.parse(src).body if isinstance(f, ast.FunctionDef)]
        for f in fs:
            if not f.name.startswith('on_'):
                ar = [a.arg for a in f.args.args]
                s.procs[f.name] = dict(args=ar, ids=[f'{f.name}_{a}' for a in ar], code=' '.join([f.name] + ['%s'] * len(ar)))
        for f in fs:
            s.proc, s.args = f.name, [a.arg for a in f.args.args]
            if f.name == 'on_flag' or f.name.startswith('on_flag_'): h = s.new('event_whenflagclicked')
            elif f.name == 'on_clone': h = s.new('control_start_as_clone')
            elif f.name.startswith('on_'):
                n = f.name[3:]; h = s.new('event_whenbroadcastreceived', fields={'BROADCAST_OPTION': [n, s.P.bc.setdefault(n, f'bc_{n}')]})
            else:
                p = s.procs[f.name]
                reps = {i: [1, s.new('argument_reporter_string_number', fields={'VALUE': [a, None]})] for i, a in zip(p['ids'], p['args'])}
                for r in reps.values(): s.blocks[r[1]]['shadow'] = True
                pr = s.new('procedures_prototype', reps, mutation=dict(tagName='mutation', children=[], proccode=p['code'],
                    argumentids=json.dumps(p['ids']), argumentnames=json.dumps(p['args']), argumentdefaults=json.dumps([''] * len(p['args'])), warp='true'))
                s.blocks[pr]['shadow'] = True
                h = s.new('procedures_definition', {'custom_block': [1, pr]})
            s.blocks[h].update(topLevel=True, x=0, y=s.y); before = len(s.blocks)
            b = s.body(f.body)
            if b: s.blocks[h]['next'] = b; s.blocks[b]['parent'] = h
            # leave room for the script: stacked blocks are 60-90 px tall, reporters sit inside them
            tall = sum(('SUBSTACK' in x['inputs']) * 60 + 85 for x in list(s.blocks.values())[before:] if x['opcode'].split('_')[0] in ('data', 'control', 'procedures', 'pen', 'looks', 'motion', 'sound', 'event')
                       and x['opcode'] not in ('data_itemoflist', 'data_lengthoflist') and not x['shadow'])
            s.y += 300 + tall
