"""Every sound is synthesised here; the music is original."""
import numpy as np, io, wave
SR = 22050
rng = np.random.default_rng(7)
def t(d): return np.arange(int(SR * d)) / SR
def noise(d): return rng.uniform(-1, 1, int(SR * d))
def lp(x, k):
    n = max(1, int(k)); return np.convolve(x, np.ones(n) / n, 'same')
def pack(x, g=.8):
    x = x / (np.abs(x).max() + 1e-9) * g; b = io.BytesIO()
    with wave.open(b, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    return b.getvalue(), SR, len(x)
def saw(f, d): return 2 * ((f * t(d)) % 1) - 1
def sq(f, d, p=.5): return np.where((f * t(d)) % 1 < p, 1., -1.)
def env(d, k): return np.exp(-t(d) * k)
def seq(*a): return np.concatenate(a)
def note(m): return 440 * 2 ** ((m - 69) / 12)

def music(style):
    bpm = 104 if style == 1 else 138
    st = 60 / bpm / (4 if style == 1 else 2)
    steps = 16 if style == 1 else 6      # 4/4 synth or 3/4 accordion
    chords = [(45, 0), (41, 1), (48, 1), (43, 1), (45, 0), (50, 0), (41, 1), (40, 1)] if style == 1 else \
             [(48, 1), (43, 1), (43, 1), (48, 1), (53, 1), (48, 1), (43, 1), (48, 1)] * 2
    N = int(SR * st) ; tot = np.zeros(N * steps * len(chords) + SR)
    def put(i, x, g):
        a = i * N; tot[a:a + len(x)] += x[:len(tot) - a] * g
    kick = np.sin(2 * np.pi * (50 * t(.22) + 9 * (1 - np.exp(-t(.22) * 30)))) * env(.22, 14)
    hat = (noise(.05) - lp(noise(.05), 6)) * env(.05, 70); sn = noise(.16) * env(.16, 22)
    r = np.random.default_rng(style * 11)
    for c, (root, maj) in enumerate(chords):
        tri = [0, 4 if maj else 3, 7]; b = c * steps
        if style == 1:
            pad = sum(lp(saw(note(root + 12 + i) * d, st * 16), 9) for i in tri for d in (1, 1.006)); put(b, pad * np.minimum(1, t(st * 16) * 6), .05)
            for i in range(16):
                put(b + i, lp(saw(note(root - 12 + (12 if i % 4 == 2 else 0)), st * .9), 7) * env(st * .9, 9), .42)
                if i % 4 == 0: put(b + i, kick, .8)
                if i % 8 == 4: put(b + i, sn, .32)
                if i % 2: put(b + i, hat, .22)
                if (i * 5 + c) % 8 < 4: put(b + i, sq(note(root + 24 + tri[(i * 2 + c) % 3] + (12 if i % 6 == 3 else 0)), .16, .3) * env(.16, 16), .1)
        else:
            put(b, lp(sq(note(root - 12 if c % 2 else root - 5), st * 1.8), 8) * env(st * 1.8, 6), .5)
            for i in (2, 4):
                put(b + i, sum(lp(saw(note(root + 12 + k) * d, st), 4) for k in tri for d in (1, 1.012)) * env(st, 9), .1); put(b + i, hat, .25)
            scale = [0, 2, 4, 5, 7, 9, 11]
            for i in range(6):
                if i in (0, 2, 4) or r.random() < .55:
                    k = root + 24 + (tri[r.integers(3)] if i % 2 == 0 else tri[r.integers(3)] + r.choice([-1, 2]))
                    k = min((s + o for o in (60, 72, 84) for s in scale), key=lambda q: abs(q - k))
                    vib = 1 + .006 * np.sin(2 * np.pi * 6 * t(st * 1.2)); f = note(k)
                    put(b + i, (lp(2 * ((f * np.cumsum(vib) / SR) % 1) - 1, 3) + lp(saw(f * 1.01, st * 1.2), 3)) * np.minimum(1, t(st * 1.2) * 60) * env(st * 1.2, 4), .13)
    L = N * steps * len(chords); tot[:SR] += tot[L:L + SR]
    return tot[:L]

def all_sounds():
    sir = np.sin(2 * np.pi * np.cumsum(np.where((t(1.2) % .6) < .3, 640, 860)) / SR); sir = sir + .3 * np.sign(sir)
    n = int(SR / 55) * 22; tt = np.arange(n) / SR; f0 = 22 / (n / SR)
    eng = sum(np.sin(2 * np.pi * f0 * k * tt + k * k) / k ** .8 for k in (1, 2, 3, 4, 6, 8))
    D = dict(shot=noise(.18) * env(.18, 28) + np.sin(2 * np.pi * 90 * t(.18)) * env(.18, 25),
             crash=lp(noise(.45), 3) * env(.45, 11) + sq(173, .45) * env(.45, 22) * .3,
             boom=lp(noise(1.3), 14) * env(1.3, 3.5) * 3 + np.sin(2 * np.pi * 45 * t(1.3)) * env(1.3, 4),
             launch=(noise(.5) - lp(noise(.5), 9)) * env(.5, 7) + np.sin(2 * np.pi * np.cumsum(200 - 240 * t(.5)) / SR) * env(.5, 6),
             wave=np.sin(2 * np.pi * np.cumsum(520 * np.exp(-t(.6) * 5) + 40) / SR) * env(.6, 5),
             coin=seq(sq(note(83), .08, .3), sq(note(88), .3, .3) * env(.3, 9)),
             win=seq(*[(sq(note(m), .13, .3) + saw(note(m - 12), .13)) for m in (67, 71, 74, 79)], (sq(note(83), .6, .3) + saw(note(67), .6)) * env(.6, 5)),
             fail=seq(*[lp(saw(note(m), .24), 5) for m in (55, 53, 50)], lp(saw(note(44), .8), 6) * env(.8, 4)),
             door=lp(noise(.12), 5) * env(.12, 40) + np.sin(2 * np.pi * 120 * t(.12)) * env(.12, 35),
             horn=lp(sq(392, .35) + sq(494, .35), 4), hit=lp(noise(.15), 8) * env(.15, 25) * 2 + np.sin(2 * np.pi * 140 * t(.15)) * env(.15, 22),
             spray=(noise(.9) - lp(noise(.9), 5)) * np.minimum(1, t(.9) * 12) * env(.9, 2.5))
    out = {k: pack(v, .7) for k, v in D.items()}
    out['siren'] = pack(sir, .35); out['engine'] = pack(eng, .5)
    out['music1'] = pack(music(1), .55); out['music2'] = pack(music(2), .5)
    return out
