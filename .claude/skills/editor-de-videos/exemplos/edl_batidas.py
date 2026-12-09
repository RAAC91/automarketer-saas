"""Versão 2: planos longos, um modelo de camisa por frase musical (32 batidas), transição só na troca de modelo.

uso: python3 edl2.py   -> segs2/NN/%04d.png + segs2.json
"""
import json, os, subprocess
FPS = 30
B = json.load(open("beats.json"))["beats"]
# (batida inicial, batida final, vídeo, segundo inicial, transição de entrada, rótulo)
EDL = [
    (60, 76, "WA0066", 0.0, None, "modelo 1 - sorriso / gancho"),
    (76, 84, "WA0066", 8.4, "cut", "modelo 1 - corpo inteiro, braço na lente"),
    (84, 100, "WA0068", 29.8, "drop", "modelo 2 - DROP, branca lisa no salão"),
    (100, 116, "WA0068", 37.0, "cut", "modelo 2 - dançando"),
    (116, 148, "WA0067", 1.8, "whip", "modelo 3 - branca com zíper, plano contínuo"),
    (148, 164, "WA0068", 90.2, "leak", "modelo 4 - azul-marinho, corpo inteiro"),
    (164, 188, "WA0068", 104.0, "cut", "modelo 4 - dançando + CTA"),
]
T0 = B[EDL[0][0]]
fr = lambda b: round((B[b] - T0) * FPS)
HND = 8
meta = []
for k, (b0, b1, src, sin, tr, label) in enumerate(EDL):
    n = fr(b1) - fr(b0)
    pre = min(HND, int(sin * FPS))
    d = f"segs2/{k:02d}"
    os.makedirs(d, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{sin - pre / FPS:.3f}", "-i", f"raw/{src}.mp4", "-vf", f"fps={FPS}",
                    "-frames:v", str(n + pre + HND), f"{d}/%04d.png"], check=True)
    got = len(os.listdir(d))
    meta.append({"k": k, "src": src, "in": sin, "frames": n, "pre": pre, "post": got - pre - n, "got": got, "label": label,
                 "f0": fr(b0), "trans": tr})
    print(f"{k:02d} {fr(b0) / FPS:6.2f}s {n / FPS:5.2f}s {src}@{sin}  {tr}  {label}  got {got}")
json.dump({"t0": T0, "t_end": B[EDL[-1][1]], "fps": FPS, "segs": meta, "drop_f": fr(84), "cta_f": fr(180)},
          open("segs2.json", "w"), indent=1)
print("total", round(B[EDL[-1][1]] - T0, 2), "s")
