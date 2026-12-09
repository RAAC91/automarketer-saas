"""Sugere cortes: repetições, começos falsos, palavras truncadas e pausas longas.

uso: python3 find_cuts.py <video> <words.json> <cuts.json> [--max-pause 0.45]

Os cortes caem nas pausas reais do áudio (energia em janelas de 20 ms), nunca no meio de uma palavra.
É uma SUGESTÃO: confira cada uma (o SKILL.md diz como) antes de aplicar.
"""
import argparse, json, re, subprocess, unicodedata
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("words"); ap.add_argument("out")
ap.add_argument("--max-pause", type=float, default=0.45, help="pausas maiores que isso são encurtadas")
ap.add_argument("--keep-pause", type=float, default=0.18, help="quanto de pausa sobra depois de encurtar")
a = ap.parse_args()

words = json.load(open(a.words))["words"]
pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                   capture_output=True, check=True).stdout, np.float32)
HOP = 320  # 20 ms
db = np.array([20 * np.log10(np.sqrt((pcm[i:i + HOP] ** 2).mean()) + 1e-9) for i in range(0, len(pcm) - HOP, HOP)])
dur = len(pcm) / 16000
speech_floor = np.percentile(db, 90) - 30  # abaixo disso é pausa


def quiet(t):
    k = int(t / 0.02)
    return 0 <= k < len(db) and db[k] < speech_floor


def snap(t, direction, limit=0.22):
    """Move t para o ponto de pausa MAIS PRÓXIMO (energia baixa), olhando primeiro na direção dada."""
    k = int(round(t / 0.02))
    thr = speech_floor + 8
    order = []
    for d in range(0, int(limit / 0.02) + 1):
        order += [k + direction * d, k - direction * d] if d else [k]
    best = None
    for kk in order:
        if 0 <= kk < len(db) and db[kk] < thr:
            best = kk
            break
    if best is None:
        k0, k1 = max(k - int(limit / 0.02), 0), min(k + int(limit / 0.02), len(db) - 1)
        best = k0 + int(np.argmin(db[k0:k1 + 1]))
    return round(best * 0.02 + 0.01, 2)


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


cuts = []
n = len(words)
FILLERS = {"ah", "ahn", "eh", "eeh", "hum", "hmm", "uh", "um"}
CONNECT = {"e", "ai", "entao", "mas"}
SHORT = {"que", "voce", "eu", "a", "o", "e", "mas", "se", "ta", "pra", "para", "isso", "ai", "entao", "tipo", "ne", "da", "de", "do"}
i = 0
while i < n:
    w = words[i]
    raw = w["w"]
    # 1) repetição de 1–4 palavras: "ele faz. e faz." / "o o" / "que você... que você"
    found = False
    for L in (4, 3, 2, 1):
        # B = as L palavras seguintes, sem um conector inicial ("e faz" repete "faz")
        j0 = i + L
        if j0 < n and norm(words[j0]["w"]) in CONNECT and L >= 1:
            jb = j0 + 1
        else:
            jb = j0
        if jb + L > n or j0 >= n:
            continue
        A = [norm(x["w"]) for x in words[i:i + L]]
        B = [norm(x["w"]) for x in words[jb:jb + L]]
        # aceita também B igual ao FIM de A ("ele faz. e faz.")
        Bs = [norm(x["w"]) for x in words[jb:jb + max(1, L - 1)]]
        same = A == B or (L >= 2 and A[1:] == Bs and len(Bs) == L - 1)
        if same and B and words[j0]["s"] - words[j0 - 1]["e"] < 1.2:
            Lb = L if A == B else L - 1
            # mantém a SEGUNDA ocorrência quando a primeira foi interrompida; senão a primeira
            interrupted = raw.endswith(("...", "…", "-")) or w["p"] < 0.6
            if interrupted:
                s, e = words[i]["s"], words[i + L]["s"]
                why = "começo falso repetido"
            else:
                s = words[i + L - 1]["e"]
                why = "repetição"
                # termina na pausa antes da próxima palavra: o tempo do fim de palavra do whisper é impreciso
                nxt = words[jb + Lb]["s"] if jb + Lb < n else words[jb + Lb - 1]["e"] + 0.3
                e = nxt - 0.1
            cuts.append({"start": snap(s, +1), "end": snap(e, -1), "why": why,
                         "text": " ".join(x["w"] for x in words[i:jb + Lb])})
            i = jb + Lb
            found = True
            break
    if found:
        continue
    # 2) começo falso: palavra(s) terminando em reticências seguidas de frase recomeçando
    if raw.endswith(("...", "…")) and i + 1 < n and words[i + 1]["w"][:1].isupper():
        j = i
        while j > 0 and words[j - 1]["w"][-1:] not in ".?!,…" and i - j < 2 and norm(words[j - 1]["w"]) in SHORT:
            j -= 1
        cuts.append({"start": snap(words[j]["s"], -1), "end": snap(words[i + 1]["s"], -1), "why": "começo falso",
                     "text": " ".join(x["w"] for x in words[j:i + 1])})
    # 3) palavra truncada ou de baixa confiança grudada ("coloca-las")
    elif raw.startswith("-") or (w["p"] < 0.45 and len(norm(raw)) > 1):
        j = i - 1 if raw.startswith("-") and i > 0 else i  # "coloca -las": a palavra inteira saiu errada
        cuts.append({"start": snap(words[j]["s"], -1), "end": snap(w["e"], +1), "why": "palavra truncada/duvidosa — ouvir",
                     "text": " ".join(x["w"] for x in words[j:i + 1]), "confirm": True})
    # 4) muleta
    elif norm(raw) in FILLERS and w["e"] - w["s"] < 0.6:
        cuts.append({"start": snap(w["s"], -1), "end": snap(w["e"], +1), "why": "muleta", "text": raw, "confirm": True})
    i += 1

# 5) pausas longas: medidas no próprio áudio (os tempos de palavra do whisper adiantam ~0.2 s)
quiet_run = db < speech_floor
k, nk = 0, len(quiet_run)
t_first, t_last = (words[0]["s"], words[-1]["e"]) if words else (0, dur)
while k < nk:
    if not quiet_run[k]:
        k += 1; continue
    j = k
    while j < nk and quiet_run[j]:
        j += 1
    r0, r1 = k * 0.02, j * 0.02
    if r1 - r0 > a.max_pause and r0 > t_first + 0.2 and r1 < t_last - 0.05:
        cuts.append({"start": round(r0 + a.keep_pause / 2 + 0.04, 2), "end": round(r1 - a.keep_pause / 2 - 0.04, 2),
                     "why": "pausa longa", "text": ""})
    k = j
# silêncio no começo e no fim
first_sound = next((k * 0.02 for k in range(nk) if not quiet_run[k]), 0)
if first_sound > 0.5:
    cuts.append({"start": 0.0, "end": round(first_sound - 0.15, 2), "why": "silêncio inicial", "text": ""})
last_sound = next((k * 0.02 for k in range(nk - 1, -1, -1) if not quiet_run[k]), dur)
if dur - last_sound > 0.8:
    cuts.append({"start": round(last_sound + 0.6, 2), "end": round(dur, 2), "why": "silêncio final", "text": ""})

# junta cortes sobrepostos
cuts.sort(key=lambda c: c["start"])
merged = []
for c in cuts:
    if c["end"] - c["start"] < 0.06:
        continue
    if merged and c["start"] <= merged[-1]["end"] + 0.05:
        m = merged[-1]
        m["end"] = max(m["end"], c["end"]); m["why"] += " + " + c["why"]; m["text"] = (m["text"] + " " + c["text"]).strip()
        m["confirm"] = m.get("confirm", False) or c.get("confirm", False)
    else:
        merged.append(dict(c))
json.dump({"duration": round(dur, 3), "cuts": merged}, open(a.out, "w"), ensure_ascii=False, indent=1)
for c in merged:
    print(f'{c["start"]:6.2f}–{c["end"]:6.2f}  {c["why"]:<34} {c["text"]}{"  [CONFIRMAR]" if c.get("confirm") else ""}')
print(f"\n{len(merged)} cortes sugeridos, {sum(c['end'] - c['start'] for c in merged):.2f}s → {a.out}")
