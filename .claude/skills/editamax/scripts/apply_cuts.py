"""Aplica os cortes no vídeo (imagem + som juntos, microfade de 12 ms em cada emenda).

uso: python3 apply_cuts.py <entrada.mp4> <cuts.json> <saida.mp4> [--skip i,j]

Saída com um keyframe por segundo (-g = fps), como o HyperFrames precisa para buscar quadros sem travar.
"""
import argparse, json, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("cuts"); ap.add_argument("out")
ap.add_argument("--skip", default="", help="índices de cortes a ignorar")
a = ap.parse_args()

skip = {int(x) for x in a.skip.split(",") if x.strip()}
data = json.load(open(a.cuts))
cuts = sorted((c["start"], c["end"]) for k, c in enumerate(data["cuts"]) if k not in skip)
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate:format=duration",
                        "-of", "json", a.src], capture_output=True, text=True, check=True)
info = json.loads(probe.stdout)
end = float(info["format"]["duration"])
num, den = info["streams"][0]["r_frame_rate"].split("/")
fps = max(1, round(float(num) / float(den)))

keep, t = [], 0.0
for s, e in cuts:
    if s > t:
        keep.append((t, s))
    t = max(t, e)
if t < end:
    keep.append((t, end))

if not cuts:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-g", str(fps),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", a.out], check=True)
else:
    f, cat = [], ""
    for i, (s, e) in enumerate(keep):
        f.append(f"[0:v]trim={s}:{e},setpts=PTS-STARTPTS[v{i}]")
        fi = ",afade=t=in:st=0:d=0.012" if i > 0 else ""
        fo = f",afade=t=out:st={e - s - 0.012:.3f}:d=0.012" if i < len(keep) - 1 else ""
        f.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS{fi}{fo}[a{i}]")
        cat += f"[v{i}][a{i}]"
    f.append(f"{cat}concat=n={len(keep)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-g", str(fps), "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", a.out], check=True)
out = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.out],
                           capture_output=True, text=True).stdout)
print(f"{len(cuts)} cortes aplicados · {end:.2f}s → {out:.2f}s · {a.out}")
