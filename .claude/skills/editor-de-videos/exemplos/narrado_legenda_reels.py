"""Sacola mágica v3 — narração do usuário, cor natural, legenda padrão Reels palavra por palavra."""
import json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
VO = 0.3
SEGS = [("WA0023", 0.0, 3.0), ("WA0024", 3.0, 7.8), ("WA0028", 6.9, 10.2), ("WA0030", 22.4, 24.0),
        ("WA0030", 5.6, 6.9), ("WA0028", 11.0, 12.4), ("WA0031", 0.0, 2.3), ("WA0032", 0.0, 5.2)]
TOTAL = sum(b - a for _, a, b in SEGS)

FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf", 76)
WHITE = (255, 255, 255); HL = (255, 214, 64)

r = json.load(open("vo3/user_whisper.json"))
WORDS = []
for s in r["segments"]:
    for w in s["words"]:
        t = w["word"].strip().replace("Abysai", "Abisai")
        if w["start"] + VO < TOTAL:
            WORDS.append([t, w["start"] + VO, w["end"] + VO])
# blocos de até 3 palavras, quebrando na pontuação
CH, cur = [], []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w[0][-1] in ",.?!":
        CH.append(cur); cur = []
if cur: CH.append(cur)

def word_img(txt, color):
    bb = FONT.getbbox(txt)
    im = Image.new("RGBA", (bb[2] + 40, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20, 40), txt, font=FONT, fill=color + (255,), stroke_width=5, stroke_fill=(0, 0, 0, 255))
    a = np.asarray(im).astype(np.float32) / 255
    sh = cv2.GaussianBlur(a[..., 3], (0, 0), 8) * 0.55
    out = np.zeros_like(a)
    out[..., 3] = np.clip(np.maximum(sh, a[..., 3]), 0, 1)
    out[..., :3] = a[..., :3] * a[..., 3:4] / np.maximum(out[..., 3:4], 1e-4)
    return out, bb[2]

LAY = []
for ch in CH:
    items = [(word_img(t.upper(), WHITE), word_img(t.upper(), HL), s, e) for t, s, e in ch]
    gap = 22
    tw = sum(i[0][1] for i in items) + gap * (len(items) - 1)
    x = (W - tw) / 2; pos = []
    for (wi, ww), (hi, _), s, e in items:
        pos.append((wi, hi, x - 20, s, e)); x += ww + gap
    LAY.append((pos, ch[0][1], ch[-1][2]))

def over(dst, L, x, y, alpha=1.0, scale=1.0):
    if scale != 1.0:
        h0, w0 = L.shape[:2]
        L = cv2.resize(L, (int(w0 * scale), int(h0 * scale)), interpolation=cv2.INTER_LINEAR)
        x += (w0 - L.shape[1]) / 2; y += (h0 - L.shape[0]) / 2
    h, w = L.shape[:2]; x, y = int(x), int(y)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    l = L[ya - y:yb - y, xa - x:xb - x]; a = l[..., 3:4] * alpha
    dst[ya:yb, xa:xb] = dst[ya:yb, xa:xb] * (1 - a) + l[..., :3] * a

def captions(img, t):
    for k, (pos, t0, t1) in enumerate(LAY):
        nxt = LAY[k + 1][1] if k + 1 < len(LAY) else 1e9
        if not (t0 - 0.05 <= t < min(nxt, t1 + 0.5)):
            continue
        u = min(1, (t - t0 + 0.05) / 0.12)
        sc0 = 0.92 + 0.08 * u                          # bloco entra com um "pop" curto
        for wi, hi, x, s, e in pos:
            active = s - 0.03 <= t < (e if t < e else s - 1)
            spoken = t >= s - 0.03
            over(img, hi if active else wi, x, 1330, u * (1.0 if spoken else 0.55), sc0 * (1.06 if active else 1.0))

def frames():
    for src, a, b in SEGS:
        n = round((b - a) * FPS)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", f"raw/{src}.mp4", "-frames:v", str(n), "-vf",
                              f"fps={FPS},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.3,eq=contrast=1.03:brightness=0.005,format=rgb24",
                              "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
        last = None
        for i in range(n):
            buf = p.stdout.read(W * H * 3)
            if len(buf) == W * H * 3:
                last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            yield last
        p.wait()

def compose(g, fr):
    img = fr.astype(np.float32) / 255
    captions(img, g / FPS)
    return img

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        os.makedirs(sys.argv[2], exist_ok=True)
        want = {round(float(x) * FPS): x for x in sys.argv[3].split(",")}
        for g, fr in enumerate(frames()):
            if g in want:
                Image.fromarray((np.clip(compose(g, fr), 0, 1) * 255).astype(np.uint8)).save(f"{sys.argv[2]}/{float(want[g]):06.2f}.jpg", quality=88)
            if g > max(want): break
    else:
        out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for g, fr in enumerate(frames()):
            out.stdin.write((np.clip(compose(g, fr), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        out.stdin.close(); out.wait(); print("ok", TOTAL)
