"""Compositor cinematográfico do Reels de troca de roupa.

Transições portadas dos shaders do registro do HyperFrames (Apache-2.0): whip-pan, cinematic-zoom,
chromatic-radial-split, glitch, light-leak, flash-through-white. Câmera: punch de zoom nas batidas com
desfoque radial, tremor de câmera na mão, impacto no drop. Grade teal-orange com curva em S, grão, SEM vinheta.

uso: python3 vfx.py render saida_video.mov        (ProRes 422 HQ, sem áudio)
     python3 vfx.py frames pasta 0,40,87,...      (quadros soltos em JPG para conferir)
"""
import json, os, subprocess, sys
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cv2.setNumThreads(4)
W, H = 1080, 1920
META = json.load(open("segs2.json"))
FPS = META["fps"]
SEGS = META["segs"]
B = json.load(open("beats.json"))["beats"]
T0 = META["t0"]
N = SEGS[-1]["f0"] + SEGS[-1]["frames"]
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"

# transição de cada corte k-1 -> k: (tipo, meia-janela em quadros)
HW = {"cut": 0, "drop": 5, "whip": 4, "leak": 7}
TRANS = {s["k"]: (s["trans"], HW[s["trans"]], 1) for s in SEGS if s["k"] > 0}
CUTS = {s["f0"]: s["k"] for s in SEGS if s["k"] > 0}
BEATF = [round((b - T0) * FPS) for b in B if T0 - 0.01 <= b <= META["t_end"] + 0.01]
DROPF = META["drop_f"]


@lru_cache(maxsize=48)
def src(k, i):
    """quadro i (índice no arquivo, 0-based) do trecho k, em 'cover' 1080x1920, float32 0..1."""
    s = SEGS[k]
    i = max(0, min(s["got"] - 1, i))
    hd = f"segs2_hd/{k:02d}/{i + 1:04d}.png"
    p = hd if os.path.exists(hd) and len(os.listdir(f"segs2_hd/{k:02d}")) >= s["got"] else f"segs2/{k:02d}/{i + 1:04d}.png"
    im = cv2.imread(p, cv2.IMREAD_COLOR)[:, :, ::-1]
    h, w = im.shape[:2]
    sc = max(W / w, H / h)
    nw, nh = round(w * sc), round(h * sc)
    im = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_LANCZOS4 if sc > 1 else cv2.INTER_AREA)
    x, y = (nw - W) // 2, (nh - H) // 2
    return np.ascontiguousarray(im[y:y + H, x:x + W]).astype(np.float32) / 255


def seg_frame(k, local):
    return src(k, SEGS[k]["pre"] + local)


def warp(img, scale=1.0, dx=0.0, dy=0.0, rot=0.0, cx=W / 2, cy=H / 2, border=cv2.BORDER_REFLECT):
    M = cv2.getRotationMatrix2D((cx, cy), rot, scale)
    M[0, 2] += dx; M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=border)


def hblur(img, length):
    n = int(length) | 1
    if n < 3:
        return img
    return cv2.blur(img, (n, 1))


def radial(img, amount, samples=6, chroma=0.0):
    """desfoque radial (zoom blur) com separação cromática opcional (escala RGB 1+c, 1, 1-c)."""
    if amount < 1e-3 and chroma < 1e-4:
        return img
    out = np.zeros_like(img)
    for c, cs in enumerate((1 + chroma, 1.0, 1 - chroma)):
        ch = img[:, :, c]
        acc = np.zeros_like(ch)
        for j in range(samples):
            acc += warp(ch, cs * (1 + amount * j / max(1, samples - 1)))
        out[:, :, c] = acc / samples
    return out


def ease(p):
    return p * p * (3 - 2 * p)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- transições (u_progress p: 0 -> 1, corte em p=0.5) ----------
def t_whip(A, Bm, p, d):
    e = ease(p)
    speed = np.sin(np.pi * p)  # velocidade máxima no corte
    a = hblur(warp(A, dx=-d * e * 1.5 * W, border=cv2.BORDER_WRAP), 6 + speed * 0.16 * W)
    b = hblur(warp(Bm, dx=d * (1 - e) * 1.5 * W, border=cv2.BORDER_WRAP), 6 + speed * 0.16 * W)
    return a * (1 - e) + b * e


def t_zoom(A, Bm, p):
    a = radial(A, p * 0.08, 8, 0.06 * p * 0.5)
    b = radial(warp(Bm, 1 + (1 - p) * 0.25), (1 - p) * 0.06, 8, 0.06 * (1 - p) * 0.5)
    return a * (1 - ease(p)) + b * ease(p)


def chroma_split(img, s):
    c = (warp(img[:, :, 0], 1 + s), img[:, :, 1], warp(img[:, :, 2], 1 - s))
    return np.dstack(c)


def t_chroma(A, Bm, p):
    a = chroma_split(A, p * 0.06)
    b = chroma_split(Bm, -(1 - p) * 0.06)
    e = sstep(0.35, 0.65, p)
    return a * (1 - e) + b * e


def t_glitch(A, Bm, p, k):
    inten = p * (1 - p) * 4
    img = A if p < 0.5 else Bm
    rng = np.random.default_rng(int(p * 17) + 97 * k)
    out = img.copy()
    # linhas deslocadas
    rows = 60
    hrow = H // rows
    shifts = (rng.random(rows) - 0.5) * 2 * inten * 0.08 * W * (rng.random(rows) > 0.55)
    for r in range(rows):
        if shifts[r]:
            out[r * hrow:(r + 1) * hrow] = np.roll(out[r * hrow:(r + 1) * hrow], int(shifts[r]), axis=1)
    # blocos 12x8 deslocados
    bw, bh = W // 12, H // 8
    for by in range(8):
        for bx in range(12):
            if rng.random() > 0.83 + (1 - inten) * 0.15:
                sx = int(np.clip(bx * bw + (rng.random() - 0.5) * 0.3 * W, 0, W - bw))
                sy = int(np.clip(by * bh + (rng.random() - 0.5) * 0.1 * H, 0, H - bh))
                other = Bm if p < 0.5 else A
                srcimg = other if rng.random() > 0.5 else out
                out[by * bh:(by + 1) * bh, bx * bw:(bx + 1) * bw] = srcimg[sy:sy + bh, sx:sx + bw]
    # split RGB
    sh = int(inten * 0.035 * W)
    if sh:
        out[:, :, 0] = np.roll(out[:, :, 0], sh, axis=1)
        out[:, :, 2] = np.roll(out[:, :, 2], -sh, axis=1)
    # scanlines + flicker + quantização
    out *= (1 - 0.12 * inten * (np.arange(H) % 4 < 2))[:, None, None]
    out *= 1 + (rng.random() - 0.5) * 0.4 * inten
    lv = 256 * (1 - inten * 0.5) + 8 * inten * 0.5
    out = np.floor(out * lv) / lv
    return out


YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
_LD = np.sqrt(((XX / W - 1.15) * W / H) ** 2 + (YY / H + 0.08) ** 2)  # vazamento vindo do canto superior direito
_LCOL = (1 - np.clip(_LD * 0.7, 0, 1))[..., None] * np.array([1, .5, .15], np.float32) + \
        np.clip(_LD * 0.7, 0, 1)[..., None] * np.array([1, .9, .75], np.float32)


def t_leak(A, Bm, p):
    amt = np.sin(np.pi * p)
    leak = np.clip(np.exp(-_LD * 2.6) * amt * 1.3, 0, 0.9)[..., None]
    e = sstep(0.15, 0.85, p)
    base = A * (1 - e) + Bm * e
    x = base + _LCOL * leak
    # tonemap suave (estilo ACES) só onde estourou
    return np.where(x > 0.8, 0.8 + (x - 0.8) / (1 + (x - 0.8) * 2.5), x)


def t_flash(A, Bm, p):
    a = A + (1 - A) * 0.85 * sstep(0.1, 0.5, p)
    b = Bm + (1 - Bm) * 0.85 * (1 - sstep(0.5, 0.85, p))
    e = sstep(0.35, 0.65, p)
    return a * (1 - e) + b * e


def t_drop(A, Bm, p):
    img = t_zoom(A, Bm, p)
    return img


# ---------- câmera ----------
def punch(g):
    """zoom de impacto acumulado das batidas até o quadro g; devolve (escala, velocidade)."""
    z, v = 0.0, 0.0
    for bf in BEATF:
        if bf > g:
            break
        dt = (g - bf) / FPS
        if dt > 0.6:
            continue
        a = 0.16 if bf == DROPF else (0.055 if bf in CUTS else 0.022)
        tau = 0.14 if bf == DROPF else 0.10
        z += a * np.exp(-dt / tau)
        v += a * np.exp(-dt / tau) / tau / FPS
    return z, v


def shake(g):
    t = g / FPS
    r = np.random.default_rng(7)
    fr = r.uniform(0.6, 2.2, 6); ph = r.uniform(0, 6.28, 6)
    dx = 5.5 * (np.sin(fr[0] * 6.28 * t + ph[0]) * .6 + np.sin(fr[1] * 2.1 * 6.28 * t + ph[1]) * .4)
    dy = 5.5 * (np.sin(fr[2] * 6.28 * t + ph[2]) * .6 + np.sin(fr[3] * 1.7 * 6.28 * t + ph[3]) * .4)
    rot = 0.28 * np.sin(fr[4] * 6.28 * t + ph[4])
    dd = (g - DROPF) / FPS  # tremor de impacto no drop
    if 0 <= dd < 0.7:
        k = np.exp(-dd / 0.18) * 26
        dx += k * np.sin(dd * 2 * np.pi * 13)
        dy += k * np.cos(dd * 2 * np.pi * 11)
        rot += np.exp(-dd / 0.18) * 1.1 * np.sin(dd * 2 * np.pi * 9)
    # tremorzinho em cada corte
    for c in CUTS:
        dc = (g - c) / FPS
        if 0 <= dc < 0.3 and c != DROPF:
            k = np.exp(-dc / 0.08) * 9
            dx += k * np.sin(dc * 2 * np.pi * 15); dy += k * np.cos(dc * 2 * np.pi * 12)
    return dx, dy, rot


# ---------- cor ----------
def grade(x):
    x = np.clip(x, 0, 1.2)
    # balanço leve + curva em S suave
    s = x * x * (3 - 2 * np.clip(x, 0, 1))
    x = x * 0.62 + s * 0.38
    lum = (x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722)[..., None]
    # saturação
    x = lum + (x - lum) * 1.13
    # split toning: sombras teal, altas luzes laranja (pele quente)
    sh = np.clip(1 - lum * 2.2, 0, 1)
    hi = np.clip((lum - 0.5) * 2, 0, 1)
    x = x + sh * np.array([-0.035, 0.012, 0.04], np.float32) + hi * np.array([0.035, 0.01, -0.03], np.float32)
    # preto levemente levantado (filme) e branco contido
    x = 0.018 + x * 0.975
    # nitidez
    bl = cv2.GaussianBlur(x, (0, 0), 1.6)
    x = x + (x - bl) * 0.45
    return x


GRAIN_RNG = np.random.default_rng(3)


def grain(x):
    n = GRAIN_RNG.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
    lum = x.mean(axis=2, keepdims=True)
    return x + n[..., None] * 0.022 * (0.5 + 0.8 * lum * (1 - lum) * 4) * 0.6


# ---------- texto do CTA ----------
def text_layer(txt, size, color, stroke):
    f = ImageFont.truetype(FONT, size)
    bb = f.getbbox(txt, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 60, bb[3] - bb[1] + 60
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((30 - bb[0], 36 - bb[1]), txt, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    ImageDraw.Draw(im).text((30 - bb[0], 30 - bb[1]), txt, font=f, fill=color, stroke_width=stroke, stroke_fill=(0, 0, 0, 235))
    return np.asarray(Image.alpha_composite(sh, im)).astype(np.float32) / 255


CTA = [(text_layer("QUAL LOOK", 124, (255, 255, 255, 255), 8), 360, 0.22),
       (text_layer("VOCÊ ESCOLHE?", 108, (255, 212, 59, 255), 8), 500, 0.52),
       (text_layer("comenta aqui 👇".replace(" 👇", ""), 56, (255, 255, 255, 255), 5), 640, 1.0)]


def over(x, layer, cx, cy, scale, alpha):
    if alpha <= 0:
        return x
    L = layer
    if abs(scale - 1) > 1e-3:
        L = cv2.resize(L, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = L.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya:
        return x
    l = L[ya - y0:yb - y0, xa - x0:xb - x0]
    a = l[..., 3:4] * alpha
    x[ya:yb, xa:xb] = x[ya:yb, xa:xb] * (1 - a) + l[..., :3] * a
    return x


def cta(x, g):
    t = (g - META["cta_f"]) / FPS
    for L, cy, t1 in CTA:
        u = (t - t1) / 0.16
        if u <= 0:
            continue
        u = min(u, 1)
        sc = 1 + 0.35 * (1 - u) ** 2 - 0.06 * np.sin(np.pi * u) if u < 1 else 1.0  # pop com leve overshoot
        x = over(x, L, W / 2, cy, sc, min(1, u * 1.6))
    return x


# ---------- composição ----------
def seg_at(g):
    k = max(s["k"] for s in SEGS if s["f0"] <= g)
    return k, g - SEGS[k]["f0"]


def compose(g):
    k, i = seg_at(g)
    img = None
    for c, kk in CUTS.items():  # dentro de alguma janela de transição?
        typ, h, d = TRANS[kk]
        if h and c - h <= g < c + h:
            p = (g - (c - h) + 0.5) / (2 * h)
            A = seg_frame(kk - 1, g - SEGS[kk - 1]["f0"])
            Bm = seg_frame(kk, g - c)
            img = {"whip": lambda: t_whip(A, Bm, p, d), "zoom": lambda: t_zoom(A, Bm, p), "drop": lambda: t_drop(A, Bm, p),
                   "chroma": lambda: t_chroma(A, Bm, p), "glitch": lambda: t_glitch(A, Bm, p, kk),
                   "leak": lambda: t_leak(A, Bm, p), "flash": lambda: t_flash(A, Bm, p)}[typ]()
            break
    if img is None:
        img = seg_frame(k, i)
    # câmera
    # flash de impacto no drop
    dd = g - DROPF
    if 0 <= dd < 6:
        img = img + (1 - img) * 0.22 * np.exp(-dd / 1.0)
    img = grade(img)
    img = grain(img)
    if g >= META["cta_f"]:
        img = cta(img, g)
    return np.clip(img, 0, 1)


if __name__ == "__main__":
    if sys.argv[1] == "frames":
        os.makedirs(sys.argv[2], exist_ok=True)
        for g in map(int, sys.argv[3].split(",")):
            cv2.imwrite(f"{sys.argv[2]}/{g:04d}.jpg", (compose(g)[:, :, ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print("ok")
    elif sys.argv[1] == "render":
        out = sys.argv[2]
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-pix_fmt", "yuv422p10le",
                              "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out], stdin=subprocess.PIPE)
        for g in range(N):
            p.stdin.write((compose(g) * 65535 + 0.5).astype(np.uint16).tobytes())
            if g % 30 == 0:
                print(g, "/", N, flush=True)
        p.stdin.close(); p.wait()
        print("pronto", out, N, "quadros")
