"""Trilha de treino (128 BPM, lá menor) composta por código e amarrada à edição.

uso: python3 gen_music.py <edl.json> <saida.wav>
"""
import json, sys, wave
import numpy as np

edl = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
SR = 44100
BPM = 128
B = 60 / BPM
BAR = 4 * B
sh = edl["shots"]
TOTAL = edl["total"]
D = sh[5]["start"]            # drop = começo da montagem
BRK = sh[10]["start"]         # respiro = fala final
END = edl.get("endcard", sh[11]["start"])  # cartão final
HIT8 = sh[1]["start"]         # entrada dos acordes (palco)
G0 = D % BAR                  # fase da grade: um compasso começa no drop
N = int((TOTAL + 0.6) * SR)
rng = np.random.default_rng(128)
L = np.zeros(N); R = np.zeros(N)      # melódico (bombeia com o bumbo)
DL = np.zeros(N); DR = np.zeros(N)    # bateria e efeitos (sem bombear)
DRUMS = set()


def add(x, t, gl=1.0, gr=None):
    gr = gl if gr is None else gr
    bl, br = (DL, DR) if id(x) in DRUMS or getattr(add, "drum", False) else (L, R)
    i = int(round(t * SR))
    if i >= N or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]; i = 0
    n = min(len(x), N - i)
    bl[i:i + n] += x[:n] * gl
    br[i:i + n] += x[:n] * gr


def tt(d):
    return np.arange(int(d * SR)) / SR


def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))


def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (f / fc) ** 2 / np.sqrt(1 + (f / fc) ** 4), len(x))


def kick():
    t = tt(0.42)
    ph = 2 * np.pi * np.cumsum(48 + 110 * np.exp(-t / 0.035)) / SR
    return np.sin(ph) * np.exp(-t / 0.22) * 1.0 + lp(rng.standard_normal(len(t)), 4000) * np.exp(-t / 0.004) * 0.25


def clap():
    t = tt(0.3)
    n = hp(rng.standard_normal(len(t)), 900)
    env = sum(np.exp(-np.clip(t - d, 0, None) / 0.012) * (t >= d) for d in (0, 0.011, 0.022)) + 0.6 * np.exp(-t / 0.09)
    return lp(n, 7000) * env * 0.5


def hat(open_=False):
    t = tt(0.25 if open_ else 0.05)
    return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t / (0.08 if open_ else 0.012)) * (0.22 if open_ else 0.16)


def snare():
    t = tt(0.18)
    return (hp(rng.standard_normal(len(t)), 1200) * np.exp(-t / 0.05) * 0.4 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.04) * 0.3)


def saw(f, d, detune=(0.0,), cutoff=2500, env=None):
    t = tt(d)
    x = np.zeros(len(t))
    for dt in detune:
        ff = f * (1 + dt)
        x += 2 * ((t * ff + rng.random()) % 1) - 1
    x /= len(detune)
    x = lp(x, cutoff)
    if env is not None:
        x *= env(t)
    return x


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


# lá menor → fá → dó → sol (um acorde por compasso)
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
ROOTS = [33, 29, 36, 31]
kick_s, clap_s, ch_s, oh_s, sn_s = kick(), clap(), hat(), hat(True), snare()


def drum(x, *a, **k):
    add.drum = True
    add(x, *a, **k)
    add.drum = False


def bar_index(t):
    return int(np.floor((t - G0) / BAR))


def section(t):
    if t >= END:
        return "end"
    if t >= BRK:
        return "break"
    if t >= D:
        return "drop"
    if t >= D - 2 * BAR:
        return "build"
    if t >= HIT8:
        return "main"
    return "intro"


pump = np.ones(N)  # sidechain do bumbo
first_bar = bar_index(0) - 1
last_bar = bar_index(TOTAL) + 1
for bi in range(first_bar, last_bar + 1):
    b0 = G0 + bi * BAR
    chord = CHORDS[bi % 4]; root = ROOTS[bi % 4]
    for q in range(4):
        tq = b0 + q * B
        if tq < -0.01 or tq > TOTAL:
            continue
        sec = section(tq)
        if sec in ("intro", "main", "drop") or (sec == "build" and tq < D - B):
            drum(kick_s, tq, 0.9)
            i = int(tq * SR); w = int(0.22 * SR)
            if 0 <= i < N:
                e = 1 - 0.55 * np.exp(-np.arange(min(w, N - i)) / SR / 0.07)
                pump[i:i + len(e)] = np.minimum(pump[i:i + len(e)], e)
        if sec in ("main", "drop") and q in (1, 3):
            drum(clap_s, tq, 0.55, 0.6)
        if sec in ("intro", "main", "drop"):
            for s16 in range(4):
                drum(ch_s * (1.0 if s16 % 2 else 0.6), tq + s16 * B / 4, 0.5 if s16 % 2 else 0.35, 0.35 if s16 % 2 else 0.5)
            drum(oh_s, tq + B / 2, 0.45)
        # baixo em colcheias no contratempo
        if sec in ("intro", "main", "drop"):
            cut = 500 if sec == "intro" else (900 if sec == "main" else 1400)
            bs = saw(mtof(root), B / 2 * 0.9, (0.0, 0.004), cutoff=cut, env=lambda t: np.exp(-t / 0.12))
            add(bs * 0.55, tq + B / 2)
        if sec == "build":
            pass
    sec_b = section(b0 + 0.01)
    # acordes
    if sec_b in ("main", "drop"):
        for st in (0.5, 1.5, 2.5, 3.5):  # stabs no contratempo
            for m in chord:
                x = saw(mtof(m + 12), B * 0.45, (-0.006, 0.0, 0.007), cutoff=2800 if sec_b == "drop" else 1600,
                        env=lambda t: np.exp(-t / 0.13))
                add(x * (0.13 if sec_b == "drop" else 0.09), b0 + st * B, 0.9, 1.0)
    if sec_b == "drop":  # arpejo de pluck em semicolcheias
        notes = chord + [chord[0] + 12]
        for k in range(16):
            m = notes[k % 4] + 24
            x = saw(mtof(m), B / 4 * 0.9, (0.0,), cutoff=4500, env=lambda t: np.exp(-t / 0.05))
            add(x * 0.07, b0 + k * B / 4, 0.7 if k % 2 else 1.0, 1.0 if k % 2 else 0.7)
    if sec_b == "break" or (b0 < BRK < b0 + BAR):  # pads longos
        for m in chord:
            x = saw(mtof(m), BAR + 0.3, (-0.008, -0.003, 0.0, 0.004, 0.009), cutoff=1300,
                    env=lambda t: np.minimum(t / 0.4, 1) * np.minimum(np.maximum((BAR + 0.3 - t) / 0.3, 0), 1))
            add(x * 0.11, max(b0, BRK - 0.05), 0.85, 1.0)
        sub = np.sin(2 * np.pi * mtof(root + 12) * tt(BAR)) * np.minimum(tt(BAR) / 0.2, 1) * 0.25
        add(sub, max(b0, BRK - 0.05))
        if b0 >= BRK:
            for k in range(8):  # arpejo suave
                m = (chord + [chord[0] + 12])[k % 4] + 12
                x = saw(mtof(m), B / 2 * 0.9, (0.0,), cutoff=2500, env=lambda t: np.exp(-t / 0.18))
                add(x * 0.06, b0 + k * B / 2, 0.8, 1.0)

# virada de caixa + riser na subida
for k in range(8):
    drum(sn_s * (0.5 + 0.04 * k), D - 2 * BAR + k * B / 2, 0.8)
for k in range(16):
    drum(sn_s * (0.8 + 0.03 * k), D - BAR + k * B / 4, 0.85)
d = 2 * BAR
t = tt(d)
riser = hp(rng.standard_normal(len(t)), 300) * (t / d) ** 2.5
riser = lp(riser, 9000) * 0.35
drum(riser, D - d, 0.9, 1.0)
# impacto + prato no drop e no cartão final
for t0, g in ((HIT8, 0.5), (D, 1.0), (END, 1.0)):
    tt_ = tt(2.2)
    crash = hp(rng.standard_normal(len(tt_)), 4000) * np.exp(-tt_ / 0.7) * 0.35 * g
    boom = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-tt_ / 0.08)) / SR) * np.exp(-tt_ / 0.6) * 0.9 * g
    drum(crash, t0, 0.9, 1.0); drum(boom, t0)
# acorde final segurado
for m in CHORDS[0]:
    x = saw(mtof(m), TOTAL - END + 0.5, (-0.006, 0.0, 0.006), cutoff=2200,
            env=lambda t: np.exp(-t / 1.6))
    add(x * 0.16, END, 0.9, 1.0)
for m in (CHORDS[0][0] - 12,):
    add(saw(mtof(m), TOTAL - END + 0.5, (0.0, 0.004), cutoff=600, env=lambda t: np.exp(-t / 1.4)) * 0.4, END)

# sidechain nos elementos melódicos já aplicado no mix como um todo (bombeia junto do bumbo)
L *= pump ** 0.6; R *= pump ** 0.6
# pequena saturação e fade final
mix = np.stack([L + DL, R + DR], 1)
mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.6) / np.tanh(1.6)
fade = int(0.8 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix *= 0.89
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print(f"trilha {TOTAL:.2f}s · drop {D:.2f}s · respiro {BRK:.2f}s · final {END:.2f}s → {OUT}")
