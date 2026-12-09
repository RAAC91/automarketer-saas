"""Música (trecho do refrão) + efeitos sonoros sincronizados às transições, mixados a -14 LUFS.

uso: python3 mix.py video.mov saida.mov saida.mp4
"""
import json, os, subprocess, sys
from transicoes_vfx import SEGS, TRANS, FPS, T0, META

VID, OUT_MOV, OUT_MP4 = sys.argv[1:4]
SFX = os.environ.get("EM_SFX", ".claude/skills/editamax/assets/sfx/")
dur = META["t_end"] - T0
# (arquivo, tempo do pico no arquivo, ganho)
KIT = {"whoosh": ("whoosh", 0.20, 0.45), "whoosh2": ("whoosh-short", 0.12, 0.55), "glitch": ("glitch-3", 0.12, 0.45),
       "sparkle": ("sparkle", 0.27, 0.3), "impact": ("impact-bass-1", 0.03, 0.9), "riser": ("riser", 3.15, 0.35)}
ev = []
alt = 0
for s in SEGS[1:]:
    c = s["f0"] / FPS
    typ = TRANS[s["k"]][0]
    if typ == "cut":
        continue
    if typ == "whip":
        ev.append(("whoosh", c))
    elif typ == "drop":
        ev += [("riser", c), ("impact", c), ("whoosh", c)]
    elif typ == "glitch":
        ev.append(("glitch", c))
    elif typ == "leak":
        ev += [("sparkle", c), ("whoosh2", c)]
    elif typ in ("chroma", "zoom"):
        ev.append(("whoosh2", c))
    elif typ == "flash":
        ev += [("impact", c), ("sparkle", c)]

inputs = ["-i", VID, "-ss", f"{T0:.3f}", "-t", f"{dur:.3f}", "-i", "musica.mp3"]
fc, labels = [], ["[m]"]
fc.append(f"[1:a]aresample=48000,afade=t=in:st=0:d=0.03,afade=t=out:st={dur - 1.5:.3f}:d=1.5[m]")
for j, (name, t) in enumerate(ev):
    f, peak, g = KIT[name]
    inputs += ["-i", SFX + f + ".mp3"]
    start = t - peak
    trim = max(0, -start)
    fc.append(f"[{j + 2}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=start={trim:.3f},asetpts=PTS-STARTPTS,"
              f"volume={g},adelay={int(max(0, start) * 1000)}:all=1[s{j}]")
    labels.append(f"[s{j}]")
fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,alimiter=limit=0.95,"
          f"loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
                "-c:v", "copy", "-c:a", "pcm_s24le", "-t", f"{dur:.3f}", OUT_MOV], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT_MOV, "-c:v", "libx264", "-preset", "slow", "-crf", "15",
                "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUT_MP4], check=True)
print("sfx:", [(n, round(t, 2)) for n, t in ev])
