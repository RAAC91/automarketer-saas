"""Transcreve a fala com o tempo de cada palavra.

uso: python3 transcribe.py <video_ou_audio> <saida.json> [--model large-v3|medium|small] [--lang pt] [--from S --to S]

Saída: lista de palavras [{"i", "w", "s", "e", "p"}] (p = confiança 0..1).
Também imprime o texto com o índice e o tempo de cada palavra, para o plano de edição.
"""
import argparse, json, os, subprocess, tempfile, warnings

warnings.filterwarnings("ignore")
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--model", default=None)
ap.add_argument("--lang", default="pt")
ap.add_argument("--prompt", default=None, help="vocabulário de contexto (nomes, marcas)")
ap.add_argument("--from", dest="t0", type=float, default=None)
ap.add_argument("--to", dest="t1", type=float, default=None)
a = ap.parse_args()

import whisper  # noqa: E402

model = a.model
if model is None:
    try:
        mem = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except (ValueError, OSError, AttributeError):
        mem = 8
    model = "large-v3" if mem >= 12 else "medium"

wav = tempfile.mktemp(suffix=".wav")
cmd = ["ffmpeg", "-v", "error", "-y"]
if a.t0 is not None:
    cmd += ["-ss", str(a.t0)]
if a.t1 is not None:
    cmd += ["-to", str(a.t1)]
subprocess.run(cmd + ["-i", a.src, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
off = a.t0 or 0.0

m = whisper.load_model(model)
r = m.transcribe(wav, language=a.lang, fp16=False, temperature=0, word_timestamps=True,
                 condition_on_previous_text=False, initial_prompt=a.prompt)
import numpy as np  # noqa: E402

pcm = np.fromfile(wav, dtype=np.int16, offset=44).astype(np.float32) / 32768
os.unlink(wav)
words = []
for s in r["segments"]:
    for w in s["words"]:
        words.append({"i": len(words), "w": w["word"].strip(), "s": w["start"], "e": w["end"],
                      "p": round(w.get("probability", 1.0), 2)})

# Alinha ao áudio: o whisper costuma marcar as palavras adiantadas. Mede o desvio nos ataques de fala
# (fim de uma pausa) e corrige todas as palavras pelo desvio mediano.
HOP = 320
db = np.array([20 * np.log10(np.sqrt((pcm[i:i + HOP] ** 2).mean()) + 1e-9) for i in range(0, len(pcm) - HOP, HOP)])
floor = np.percentile(db, 90) - 30
onsets = [k * 0.02 for k in range(3, len(db)) if db[k] >= floor and (db[k - 3:k] < floor).all()]
deltas = []
for k, w in enumerate(words):
    if k == 0 or w["s"] - words[k - 1]["e"] > 0.08:
        near = [o - w["s"] for o in onsets if -0.15 <= o - w["s"] <= 0.45]
        if near:
            deltas.append(min(near, key=abs))
shift = float(np.median(deltas)) if len(deltas) >= 3 else 0.0
shift = max(-0.1, min(0.35, shift))
for w in words:
    w["s"] = round(w["s"] + shift + off, 2)
    w["e"] = round(w["e"] + shift + off, 2)
print(f"alinhamento ao áudio: {shift:+.2f}s (medido em {len(deltas)} ataques de fala)")
json.dump({"model": model, "words": words}, open(a.out, "w"), ensure_ascii=False, indent=1)
line, t_line = [], None
for w in words:
    if t_line is None:
        t_line = w["s"]
    flag = "?" if w["p"] < 0.6 else ""
    line.append(f'{w["i"]}:{w["w"]}{flag}@{w["s"]}')
    if w["w"][-1:] in ".?!" or len(line) >= 10:
        print(" ".join(line)); line, t_line = [], None
if line:
    print(" ".join(line))
print(f"\n[{model}] {len(words)} palavras → {a.out}")
