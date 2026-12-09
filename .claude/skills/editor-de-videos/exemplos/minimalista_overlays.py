"""Reels Abisai — 8 combinações. Edição minimalista: gancho no topo, etiqueta discreta com as cores de cada look,
cartão final com a logo. Sem efeitos de câmera.

uso: python3 edit.py frames pasta t1,t2,...   |   python3 edit.py render saida_v.mov
"""
import subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
GOLD = (227, 179, 65)
CUTS = [0, 6.03, 11.43, 16.43, 21.83, 26.4, 32.1, 37.23, 42.97]
END0 = 42.95          # começa o cartão final (corta o "nos siga... grupo" do vídeo original)
END_D = 0.0
TOTAL = END0 + END_D
N = round(TOTAL * FPS)
LOOKS = [("Vinho", "#6B1F2C", "Bege", "#CDB898"), ("Branco", "#F4F4F2", "Azul-marinho", "#22305A"),
         ("Verde militar", "#4D5528", "Bege", "#D2C3A6"), ("Azul claro", "#AFCBEA", "Preto", "#161616"),
         ("Marrom", "#4A2B1F", "Cáqui", "#C2A57C"), ("Rosa claro", "#F1C9D4", "Azul-marinho", "#1D2848"),
         ("Azul-marinho", "#1E2A4C", "Bege", "#E3D8C3"), ("Branco", "#F4F4F2", "Marrom", "#4B2E22")]
HOOK_END = 2.5


def font(name, size):
    return ImageFont.truetype(FD + name, size)


def ease_out(u):
    u = min(max(u, 0), 1)
    return 1 - (1 - u) ** 3


def rgba_layer(draw_fn, size):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), im)
    return im


def shadowed(im, blur=14, alpha=150, off=(0, 4)):
    a = im.split()[3]
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: v * alpha // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(sh, off)
    out.alpha_composite(im)
    return out


# ---------- gancho ----------
def make_hook():
    f1, f2 = font("InterDisplay-Black.otf", 84), font("InterDisplay-SemiBold.otf", 46)
    im = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pan = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    ImageDraw.Draw(pan).rounded_rectangle((150, 22, W - 150, 345), radius=40, fill=(14, 12, 10, 215))
    for txt, f, y, col in (("8 combinações", f1, 40, (255, 255, 255, 255)), ("que nunca erram", f1, 140, GOLD + (255,)),
                           ("salva pra usar depois", f2, 268, (255, 255, 255, 230))):
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, y), txt, font=f, fill=col)
    im = shadowed(im, 10, 120)
    pan.alpha_composite(im)
    return pan


# ---------- etiqueta do look ----------
def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def make_label(i):
    a, ca, b, cb = LOOKS[i]
    fn, fs = font("Inter-SemiBold.otf", 46), font("Inter-Bold.otf", 26)
    im = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    num = f"{i + 1:02d}"
    fs = font("InterDisplay-Bold.otf", 46)
    sw, gap, plus = 34, 14, "  +  "
    wa, wb, wp = d.textlength(a, font=fn), d.textlength(b, font=fn), d.textlength(plus, font=fn)
    wn = d.textlength(num, font=fs) + 26
    total = wn + sw + gap + wa + wp + sw + gap + wb
    px, py, ph = 34, 64, 84
    x0 = (W - total) / 2
    d.rounded_rectangle((x0 - px, py, x0 + total + px, py + ph), radius=ph / 2, fill=(14, 12, 10, 150))
    cy = py + ph / 2
    d.text((x0, cy), num, font=fs, fill=GOLD + (255,), anchor="lm")
    d.line((x0 + wn - 14, cy - 20, x0 + wn - 14, cy + 20), fill=(255, 255, 255, 90), width=2)
    x = x0 + wn
    for name, col in ((a, ca), (b, cb)):
        d.ellipse((x, cy - sw / 2, x + sw, cy + sw / 2), fill=hexrgb(col) + (255,), outline=(255, 255, 255, 235), width=3)
        x += sw + gap
        d.text((x, cy), name, font=fn, fill=(255, 255, 255, 255), anchor="lm")
        x += d.textlength(name, font=fn)
        if name == a:
            d.text((x, cy), plus, font=fn, fill=(255, 255, 255, 170), anchor="lm")
            x += wp
    return shadowed(im, 10, 90, (0, 2))


# ---------- cartão final ----------
LOGO = Image.open(os.environ.get("LOGO", "raw/logo.png")).convert("RGBA").crop((0, 0, 1500, 800))
LOGO_W = 800
LOGO = LOGO.resize((LOGO_W, round(800 * LOGO_W / 1500)), Image.LANCZOS)
LOGO_A = np.asarray(LOGO).astype(np.float32) / 255
HANDLE = shadowed(rgba_layer(lambda d, im: d.text((W / 2, 40), "@abisaimodamasculina", font=font("Inter-Medium.otf", 44),
                                                 fill=(255, 255, 255, 220), anchor="mm"), (W, 80)), 6, 60)
SUB = rgba_layer(lambda d, im: d.text((W / 2, 30), "SIGA PARA MAIS COMBINAÇÕES", font=font("Inter-SemiBold.otf", 26),
                                       fill=GOLD + (200,), anchor="mm"), (W, 60))
BG = np.empty((H, W, 3), np.float32)
BG[:] = (np.array([20, 17, 14], np.float32) / 255)
glow_y, glow_x = np.mgrid[0:H, 0:W].astype(np.float32)
GLOW = np.exp(-(((glow_x - W / 2) / 520) ** 2 + ((glow_y - 900) / 420) ** 2))[..., None] * np.array([0.10, 0.075, 0.03], np.float32)
BG = BG + GLOW


def over(dst, layer, x, y, alpha=1.0):
    """layer: PIL RGBA ou array float RGBA"""
    L = np.asarray(layer).astype(np.float32) / 255 if isinstance(layer, Image.Image) else layer
    h, w = L.shape[:2]
    x, y = int(round(x)), int(round(y))
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya or alpha <= 0:
        return dst
    l = L[ya - y:yb - y, xa - x:xb - x]
    a = l[..., 3:4] * alpha
    dst[ya:yb, xa:xb] = dst[ya:yb, xa:xb] * (1 - a) + l[..., :3] * a
    return dst


def endcard(t):
    img = BG.copy()
    u = ease_out(t / 0.9)
    sc = 1.05 - 0.05 * u
    L = LOGO if abs(sc - 1) < 1e-3 else LOGO.resize((round(LOGO.width * sc), round(LOGO.height * sc)), Image.LANCZOS)
    La = np.asarray(L).astype(np.float32) / 255
    # brilho dourado passando pela logo
    s = (t - 0.9) / 0.8
    if 0 < s < 1:
        xs = np.arange(La.shape[1])[None, :] - (np.arange(La.shape[0])[:, None] * 0.35)
        band = np.exp(-((xs - (-200 + s * (La.shape[1] + 400))) / 70) ** 2)[..., None]
        La = La.copy(); La[..., :3] = np.clip(La[..., :3] + band * 0.45, 0, 1)
    lx, ly = (W - La.shape[1]) / 2, 880 - La.shape[0] / 2 + (1 - u) * 20
    img = over(img, La, lx, ly, u)
    v = ease_out((t - 0.7) / 0.5)
    img = over(img, SUB, 0, 1130 + (1 - v) * 14, v)
    v2 = ease_out((t - 1.0) / 0.5)
    img = over(img, HANDLE, 0, 1210 + (1 - v2) * 14, v2)
    return img


# ---------- vídeo ----------
def read_frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "raw/src.mp4", "-vf",
                          f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.35,eq=contrast=1.03:saturation=1.04,format=rgb24",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32) / 255


HOOK = make_hook()
LABELS = [make_label(i) for i in range(8)]


def compose(g, frame):
    t = g / FPS
    if t >= END0:
        img = endcard(t - END0)
        if t - END0 < 0.3 and frame is not None:      # passagem suave do último look para o cartão
            a = (t - END0) / 0.3
            img = frame * (1 - a) + img * a
        return img
    img = frame
    # gancho
    if t < HOOK_END:
        a = 1.0 if t < HOOK_END - 0.3 else (HOOK_END - t) / 0.3
        img = over(img, HOOK, 0, 1110, a)
    # etiqueta do look atual
    k = max(i for i, c in enumerate(CUTS[:-1]) if c <= t)
    t_in = max(CUTS[k], HOOK_END if k == 0 else 0) + 0.12
    t_out = CUTS[k + 1]
    u = ease_out((t - t_in) / 0.35)
    fade = min(1, (t_out - t) / 0.15)
    if u > 0:
        img = over(img, LABELS[k], 0, 80 + (1 - u) * 16, u * fade)
    if t >= SAVE_T:
        img = closing(img, t - SAVE_T)
    return img


# ---------- fechamento sobre o vídeo: "salva pra não perder" + logo pequena ----------
SAVE_T = 40.15


def bookmark(fill):
    S = 4
    im = Image.new("RGBA", (40 * S, 52 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(3 * S, 3 * S), (37 * S, 3 * S), (37 * S, 49 * S), (20 * S, 36 * S), (3 * S, 49 * S)]
    if fill:
        d.polygon(pts, fill=GOLD + (255,))
    d.line(pts + [pts[0]], fill=(255, 255, 255, 255), width=3 * S, joint="curve")
    return im.resize((40, 52), Image.LANCZOS)


BM_EMPTY, BM_FULL = bookmark(False), bookmark(True)
SAVE_TXT = "Salva pra não perder"
_f = font("Inter-SemiBold.otf", 46)
_tw = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(SAVE_TXT, font=_f)
PILL_W, PILL_H = int(_tw + 40 + 22 + 2 * 38), 108


def pill(full):
    im = Image.new("RGBA", (PILL_W, PILL_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, PILL_W - 1, PILL_H - 1), radius=PILL_H // 2, fill=(14, 12, 10, 238))
    d.text((38 + 40 + 22, PILL_H / 2), SAVE_TXT, font=_f, fill=(255, 255, 255, 255), anchor="lm")
    return im


PILL = pill(False)
SMALL_LOGO = shadowed(LOGO.resize((300, round(LOGO.height * 300 / LOGO.width)), Image.LANCZOS), 10, 140, (0, 3))


def closing(img, t):
    u = ease_out(t / 0.4)
    if u <= 0:
        return img
    px, py = (W - PILL_W) / 2, 1238 + (1 - u) * 24
    img = over(img, PILL, px, py, u)
    # ícone: vazio, depois "salva" (preenche em dourado com um pulo)
    tf = t - 0.75
    if tf < 0:
        img = over(img, BM_EMPTY, px + 38, py + (PILL_H - 52) / 2, u)
    else:
        k = min(tf / 0.25, 1)
        sc = 1 + 0.35 * np.sin(np.pi * k)
        bm = BM_FULL.resize((round(40 * sc), round(52 * sc)), Image.LANCZOS)
        img = over(img, bm, px + 38 + 20 - bm.width / 2, py + PILL_H / 2 - bm.height / 2, 1)
    v = ease_out((t - 0.45) / 0.5)
    if v > 0:
        img = over(img, SMALL_LOGO, (W - SMALL_LOGO.width) / 2, 1384 + (1 - v) * 16, v)
    return img


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "frames":
        os.makedirs(sys.argv[2], exist_ok=True)
        want = {round(float(x) * FPS): x for x in sys.argv[3].split(",")}
        last = None
        for g, fr in enumerate(read_frames()):
            last = fr
            if g in want:
                Image.fromarray((np.clip(compose(g, fr), 0, 1) * 255).astype(np.uint8)).save(f"{sys.argv[2]}/{float(want[g]):06.2f}.jpg", quality=88)
        for g in want:
            if g >= round(END0 * FPS):
                Image.fromarray((np.clip(compose(g, last), 0, 1) * 255).astype(np.uint8)).save(f"{sys.argv[2]}/{float(want[g]):06.2f}.jpg", quality=88)
    else:
        out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-", "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-pix_fmt", "yuv422p10le",
                                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", sys.argv[2]], stdin=subprocess.PIPE)
        g, last = 0, None
        for fr in read_frames():
            if g >= N:
                break
            last = fr if g < round(END0 * FPS) else last
            out.stdin.write((np.clip(compose(g, fr if g < round(END0 * FPS) else last), 0, 1) * 65535 + .5).astype(np.uint16).tobytes())
            g += 1
        while g < N:
            out.stdin.write((np.clip(compose(g, last), 0, 1) * 65535 + .5).astype(np.uint16).tobytes())
            g += 1
        out.stdin.close(); out.wait()
        print("pronto", sys.argv[2], N, "quadros")
