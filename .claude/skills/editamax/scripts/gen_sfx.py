"""Gera a biblioteca de efeitos sonoros do EditaMax (som próprio, sem licença de terceiros).

uso: python3 gen_sfx.py <pasta_saida>

Tudo é sintetizado a partir de ruído e ondas com semente fixa: o resultado é sempre o mesmo arquivo.
Saída em .mp3 (44,1 kHz, mono): whoosh, whoosh-short, impact-bass-1, riser, pop, click, click-soft,
typing, sparkle, glitch-3.
"""
import os, subprocess, sys, tempfile, wave
import numpy as np

SR = 44100
OUT = sys.argv[1] if len(sys.argv) > 1 else "sfx"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261123)


def t_axis(d):
    return np.arange(int(d * SR)) / SR


def band_sweep(noise, f_of_t, q=1.6, frame=1024, hop=256):
    """Filtro passa-faixa que anda no tempo (STFT com janela gaussiana em torno de f(t))."""
    win = np.hanning(frame)
    out = np.zeros(len(noise) + frame)
    norm = np.zeros(len(noise) + frame)
    freqs = np.fft.rfftfreq(frame, 1 / SR)
    for start in range(0, len(noise) - frame, hop):
        seg = noise[start:start + frame] * win
        fc = f_of_t((start + frame / 2) / SR)
        bw = fc / q
        gain = np.exp(-0.5 * ((freqs - fc) / bw) ** 2)
        y = np.fft.irfft(np.fft.rfft(seg) * gain, frame) * win
        out[start:start + frame] += y
        norm[start:start + frame] += win ** 2
    norm[norm < 1e-6] = 1
    return (out / norm)[:len(noise)]


def lowpass(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 4), len(x))


def highpass(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (1 - 1 / np.sqrt(1 + (f / fc) ** 4)), len(x))


def env_ar(t, attack, release, peak_at):
    e = np.where(t < peak_at, (t / max(peak_at, 1e-6)) ** attack, np.exp(-(t - peak_at) / release))
    return np.clip(e, 0, 1)


def save(name, x, peak_db=-3.0):
    x = np.asarray(x, np.float64)
    x = x - np.mean(x)
    fade = int(0.004 * SR)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    x = np.tanh(x / (np.max(np.abs(x)) + 1e-9) * 1.2) / np.tanh(1.2)  # saturação suave
    x *= 10 ** (peak_db / 20)
    tmp = tempfile.mktemp(suffix=".wav")
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-codec:a", "libmp3lame", "-q:a", "2", f"{OUT}/{name}.mp3"], check=True)
    os.unlink(tmp)


# whoosh: ruído com faixa que sobe e desce, envelope assimétrico (chega rápido, some devagar)
def whoosh(d, f0, f1, f2, peak):
    t = t_axis(d)
    n = rng.standard_normal(len(t))
    f = lambda tt: f0 * (f1 / f0) ** min(tt / peak, 1) if tt < peak else f1 * (f2 / f1) ** min((tt - peak) / (d - peak), 1)
    x = band_sweep(n, f, q=1.3)
    x += 0.35 * band_sweep(rng.standard_normal(len(t)), lambda tt: f(tt) * 2.1, q=2.5)
    return x * env_ar(t, 2.2, (d - peak) / 3.2, peak)


save("whoosh", whoosh(0.62, 260, 2400, 700, 0.20))
save("whoosh-short", whoosh(0.36, 400, 3200, 1100, 0.11), -4)

# impacto grave: sub que despenca 95→38 Hz + soco médio + estalo de ataque
t = t_axis(1.4)
ph = 2 * np.pi * np.cumsum(38 + 57 * np.exp(-t / 0.07)) / SR
sub = np.sin(ph) * np.exp(-t / 0.42)
thump = np.sin(2 * np.pi * np.cumsum(170 * np.exp(-t / 0.05) + 60) / SR) * np.exp(-t / 0.06)
crack = lowpass(rng.standard_normal(len(t)), 3500) * np.exp(-t / 0.012)
tail = lowpass(rng.standard_normal(len(t)), 600) * np.exp(-t / 0.35) * 0.12
save("impact-bass-1", sub * 1.0 + thump * 0.55 + crack * 0.35 + tail, -2)

# riser: ruído com faixa subindo 250→7000 Hz e crescendo, tom subindo junto; pico em 3.4 s, corte seco
d, peak = 3.55, 3.4
t = t_axis(d)
n = rng.standard_normal(len(t))
f = lambda tt: 250 * (7000 / 250) ** min(tt / peak, 1)
x = band_sweep(n, f, q=2.2)
tone = np.sin(2 * np.pi * np.cumsum(180 * (4.5 ** np.minimum(t / peak, 1))) / SR) * 0.18
amp = np.where(t < peak, (t / peak) ** 2.6, np.exp(-(t - peak) / 0.03))
save("riser", (x + tone) * amp, -4)

# pop: bolha (seno com queda de afinação rápida)
t = t_axis(0.16)
ph = 2 * np.pi * np.cumsum(320 + 900 * np.exp(-t / 0.018)) / SR
pop = np.sin(ph) * np.exp(-t / 0.035) + 0.25 * highpass(rng.standard_normal(len(t)), 2000) * np.exp(-t / 0.003)
save("pop", pop, -5)


# cliques
def click(d=0.06, fc=2600, bright=1.0):
    t = t_axis(d)
    burst = highpass(rng.standard_normal(len(t)), fc) * np.exp(-t / 0.0025) * bright
    body = np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.008) * 0.4
    return burst + body


save("click", click(), -6)
save("click-soft", lowpass(click(fc=1500, bright=0.6), 2500), -12)

# digitação: rajada de teclas com ritmo humano (semente fixa)
d = 1.5
x = np.zeros(int(d * SR))
pos = 0.02
while pos < d - 0.08:
    k = click(0.05, fc=rng.uniform(1800, 3200), bright=rng.uniform(0.6, 1.0)) * rng.uniform(0.55, 1.0)
    i = int(pos * SR)
    x[i:i + len(k)] += k[:len(x) - i]
    pos += rng.uniform(0.065, 0.14) + (0.18 if rng.random() < 0.12 else 0)
save("typing", lowpass(x, 6000), -8)

# brilho: pings agudos espalhados com cauda
d = 1.3
t = t_axis(d)
x = np.zeros(len(t))
for k in range(14):
    t0 = rng.uniform(0, 0.55) + k * 0.015
    fq = rng.uniform(2400, 5600)
    m = t >= t0
    tt = t[m] - t0
    x[m] += np.sin(2 * np.pi * fq * tt) * np.exp(-tt / rng.uniform(0.12, 0.35)) * rng.uniform(0.3, 1.0)
x += highpass(rng.standard_normal(len(t)), 6000) * np.exp(-t / 0.4) * 0.08
save("sparkle", x * np.exp(-t / 0.8), -9)

# glitch sutil: ruído picotado e "bit-crushed" com saltos de afinação
d = 0.5
t = t_axis(d)
x = np.zeros(len(t))
seg = int(0.025 * SR)
for i in range(0, len(t), seg):
    if rng.random() < 0.7:
        s = np.sign(np.sin(2 * np.pi * rng.uniform(120, 900) * t[:seg]))
        nz = rng.standard_normal(seg) * rng.uniform(0.2, 0.8)
        x[i:i + seg] = (s * 0.5 + nz)[:len(t) - i] * rng.uniform(0.3, 1)
x = np.round(x * 6) / 6  # bit-crush
save("glitch-3", lowpass(x, 5000) * np.exp(-t / 0.25), -10)

print("efeitos gerados em", OUT, ":", ", ".join(sorted(f[:-4] for f in os.listdir(OUT) if f.endswith(".mp3"))))
