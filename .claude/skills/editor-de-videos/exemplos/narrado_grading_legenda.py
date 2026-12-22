"""Sacola mágica v2 — color grading cinematográfico, legenda animada palavra por palavra, voz de senhor emocionado.

uso: python3 edit2.py frames pasta t1,t2   |   python3 edit2.py render saida.mp4
"""
import json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
VO_OFF = 0.5          # narração começa em 0.5 s
XF = 8                # quadros de dissolve nas trocas de assunto
SEGS = [("WA0023", 0.0, 3.0, 0), ("WA0024", 3.0, 6.5, 0), ("WA0028", 7.0, 13.0, 1), ("WA0030", 4.3, 8.6, 1),
        ("WA0030", 21.0, 24.8, 1), ("WA0030", 27.3, 29.8, 0), ("WA0032", 0.0, 7.6, 1)]   # último campo: dissolve na entrada
STARTS = np.cumsum([0] + [b - a for _, a, b, _ in SEGS])
TOTAL = float(STARTS[-1]); N = round(TOTAL * FPS)
THROW = float(STARTS[6]) + 4.4
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fontes")  # Playfair Display (OFL)
F_SANS = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 66)
F_KEY = ImageFont.truetype(f"{FD}/Playfair-700-italic.ttf", 96)
GOLD = (236, 190, 92); CREAM = (255, 249, 238)
KEYS = {"natal", "sacola", "mágica", "amor", "especial", "presente", "vida", "peça"}

# ---------- color grading ----------
def build_lut():
    x = np.arange(256) / 255.0
    s = x + 0.10 * np.sin(2 * np.pi * x) * -0.5 * (1 - x) * 1.6   # leve S
    s = np.clip(0.03 + 0.95 * (3 * s ** 2 - 2 * s ** 3) * 0.55 + 0.45 * s * 0.95, 0, 1)   # contraste filmico com preto levantado
    sh = np.clip(1 - x * 2.2, 0, 1); hi = np.clip((x - 0.45) / 0.55, 0, 1)
    r = s + 0.035 * hi - 0.012 * sh
    g = s + 0.012 * hi + 0.004 * sh
    b = s - 0.030 * hi + 0.022 * sh             # sombras levemente frias, altas luzes quentes (dourado de Natal)
    return [np.clip(c * 255, 0, 255).astype(np.uint8) for c in (r, g, b)]
LUT = build_lut()
rng_g = np.random.default_rng(3)
GRAIN = [rng_g.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]

def grade(rgb8, g):
    out = np.dstack([cv2.LUT(rgb8[..., i], LUT[i]) for i in range(3)])
    hsv = cv2.cvtColor(out, cv2.COLOR_RGB2HSV).astype(np.float32)
    hue = hsv[..., 0]
    red = ((hue < 10) | (hue > 170)).astype(np.float32)
    hsv[..., 1] *= 1.06 + 0.10 * red                  # vermelho do Natal mais rico
    img = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255
    # bloom / halation nas luzes da árvore e do teto
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    lum = small.max(axis=2, keepdims=True)
    hl = np.clip((lum - 0.72) / 0.28, 0, 1) * small
    bl = cv2.GaussianBlur(hl, (0, 0), 9) + cv2.GaussianBlur(hl, (0, 0), 3) * 0.5
    bl = cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * np.array([1.0, 0.85, 0.62], np.float32)
    img = 1 - (1 - img) * (1 - 0.45 * bl)             # screen
    gr = cv2.resize(GRAIN[g % 6], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
    mid = 4 * img * (1 - img)
    return img + gr * 0.018 * mid

# ---------- leitura dos planos com dissolve ----------
def read_seg(src, a, b, extra):
    n = round((b - a) * FPS) + extra
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", f"raw/{src}.mp4", "-frames:v", str(n), "-vf",
                          f"fps={FPS},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.45,format=rgb24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    last = None
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield last
    p.wait()
    while _ < n - 1:                                   # completa se o clipe acabar antes
        _ += 1; yield last

def frames():
    tail = []
    for k, (src, a, b, _) in enumerate(SEGS):
        nxt = SEGS[k + 1][3] if k + 1 < len(SEGS) else 0
        n_main = round((b - a) * FPS)
        buf = []
        for i, fr in enumerate(read_seg(src, a, b, XF if nxt else 0)):
            if i < len(tail):
                u = (i + 1) / (len(tail) + 1); u = u * u * (3 - 2 * u)
                fr = (tail[i].astype(np.float32) * (1 - u) + fr.astype(np.float32) * u).astype(np.uint8)
            if i < n_main:
                yield fr
            else:
                buf.append(fr)
        tail = buf

# ---------- legenda palavra por palavra ----------
WORDS = json.load(open("vo2/words.json"))
PHR = []; cur = []
for w, s, e in WORDS:
    cur.append([w, s + VO_OFF, e + VO_OFF])
    if w.endswith((".", "...", ",")) and (w.endswith((".", "...")) or w.lower().startswith("presente")):
        PHR.append(cur); cur = []
if cur: PHR.append(cur)

def render_word(w, key, color):
    f = F_KEY if key else F_SANS
    bb = f.getbbox(w)
    im = Image.new("RGBA", (bb[2] + 40, f.size + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((20, 30 - (8 if key else 0)), w, font=f, fill=color + (255,))
    a = np.asarray(im).astype(np.float32) / 255
    sh = np.maximum(cv2.GaussianBlur(a[..., 3], (0, 0), 2.5) * 0.95, cv2.GaussianBlur(a[..., 3], (0, 0), 14) * 0.7)
    out = np.zeros_like(a)
    out[..., 3] = np.clip(sh + a[..., 3], 0, 1)
    out[..., :3] = np.where(a[..., 3:4] > 0, a[..., :3], 0) * a[..., 3:4] / np.maximum(out[..., 3:4], 1e-4)
    return out, bb[2], bb[3]

LAY = []   # por frase: lista de (img_branca, img_ouro, x, y, start)
for ph in PHR:
    items = []
    for w, s, e in ph:
        clean = w.strip(".,").rstrip(".")
        key = clean.lower() in KEYS
        txt = clean
        im, wd, _ = render_word(txt, key, GOLD if key else CREAM)
        hi, _, _ = render_word(txt, key, GOLD)
        items.append([im, hi, wd, key, s, e])
    lines, line, lw = [], [], 0
    for it in items:
        gap = 18
        if line and lw + gap + it[2] > 900:
            lines.append((line, lw)); line, lw = [], 0
        lw += (gap if line else 0) + it[2]; line.append(it)
    lines.append((line, lw))
    out = []
    y = 1320 - (len(lines) - 1) * 58
    for line, lw in lines:
        x = (W - lw) / 2
        for it in line:
            out.append((it[0], it[1], x - 20, y - (14 if it[3] else 0), it[4], it[5], it[3]))
            x += it[2] + 18
        y += 116
    end = ph[-1][2]
    LAY.append((out, ph[0][1] - 0.1, end))

def over(dst, L, x, y, alpha, scale=1.0):
    if alpha <= 0.003:
        return
    if abs(scale - 1) > 0.01:
        h0, w0 = L.shape[:2]
        L = cv2.resize(L, (max(1, int(w0 * scale)), max(1, int(h0 * scale))), interpolation=cv2.INTER_LINEAR)
        x += (w0 - L.shape[1]) / 2; y += (h0 - L.shape[0]) / 2
    h, w = L.shape[:2]; x, y = int(x), int(y)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya:
        return
    l = L[ya - y:yb - y, xa - x:xb - x]
    a = l[..., 3:4] * alpha
    dst[ya:yb, xa:xb] = dst[ya:yb, xa:xb] * (1 - a) + l[..., :3] * a

def back(u):
    c = 1.9; u = min(max(u, 0), 1)
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2

def captions(img, t):
    for k, (items, t0, end) in enumerate(LAY):
        nxt = LAY[k + 1][1] if k + 1 < len(LAY) else 99
        t_out = min(end + 0.7, nxt - 0.02)
        if t < t0 or t > t_out:
            continue
        fo = min(1, (t_out - t) / 0.22)
        lift = (1 - fo) * -18
        for im, hi, x, y, s, e, key in items:
            p = (t - (s - 0.08)) / 0.32
            if p <= 0:
                continue
            a = min(1, p * 1.6) * fo
            sc = (0.7 + 0.3 * back(p)) if key else (0.9 + 0.1 * back(p))
            dy = (1 - min(1, p)) ** 2 * 26 + lift
            over(img, im, x, y + dy, a, sc)
            # palavra falada brilha em dourado e volta
            if not key:
                glow = max(0, 1 - abs(t - (s + e) / 2) / max(0.25, (e - s)))
                over(img, hi, x, y + dy, a * glow * 0.85, sc)

# ---------- brilho mágico das roupas no chão ----------
rng = np.random.default_rng(12)
P = 140
PX = rng.normal(950, 90, P); PY = rng.normal(1790, 50, P)
PV = rng.uniform(60, 220, P); PS = rng.uniform(2.5, 7, P); PT = rng.uniform(0, 1.6, P); PW = rng.uniform(0, 6.28, P)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
GLOW = np.exp(-(((XX - 950) / 280) ** 2 + ((YY - 1780) / 220) ** 2))[..., None] * np.array([1.0, 0.78, 0.42], np.float32)

def magic(img, t):
    k = t - (THROW + 0.15)
    if k <= 0:
        return img
    g = 1 - (1 - min(k / 1.6, 1)) ** 3
    img += GLOW * 0.28 * g
    layer = np.zeros((H, W), np.float32)
    for i in range(P):
        tt = k - PT[i]
        if tt <= 0: continue
        x = PX[i] + 18 * np.sin(PW[i] + tt * 2.2); y = PY[i] - PV[i] * tt
        life = max(0.0, 1 - tt / 2.2)
        if life <= 0 or not (0 <= x < W and 0 <= y < H): continue
        r = int(PS[i] * 4); x0, y0 = int(x), int(y)
        ya, yb, xa, xb = max(0, y0 - r), min(H, y0 + r), max(0, x0 - r), min(W, x0 + r)
        layer[ya:yb, xa:xb] += np.exp(-(((XX[ya:yb, xa:xb] - x) ** 2 + (YY[ya:yb, xa:xb] - y) ** 2) / (PS[i] ** 2))) * life * (0.6 + 0.4 * np.sin(tt * 9 + PW[i]) ** 2)
    img += np.clip(layer, 0, 1.5)[..., None] * np.array([1.0, 0.86, 0.55], np.float32)
    return img

def compose(g, fr):
    t = g / FPS
    img = grade(fr, g)
    if t < 0.6:                                        # abre do preto
        img *= (t / 0.6) ** 1.5
    img = magic(img, t)
    captions(img, t)
    return np.clip(img, 0, 1)

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        os.makedirs(sys.argv[2], exist_ok=True)
        want = {round(float(x) * FPS): x for x in sys.argv[3].split(",")}
        for g, fr in enumerate(frames()):
            if g in want:
                Image.fromarray((compose(g, fr) * 255).astype(np.uint8)).save(f"{sys.argv[2]}/{float(want[g]):06.2f}.jpg", quality=88)
            if g > max(want): break
    else:
        out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", sys.argv[2]],
                               stdin=subprocess.PIPE)
        g = 0
        for fr in frames():
            out.stdin.write((compose(g, fr) * 255 + 0.5).astype(np.uint8).tobytes()); g += 1
        out.stdin.close(); out.wait()
        print("pronto", g, "quadros de", N, "| total", TOTAL, "| arremesso", THROW)
