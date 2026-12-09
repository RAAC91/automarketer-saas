"""Monta o projeto HyperFrames de um Reels a partir de um plano de edição.

uso: python3 build.py <plan.json> <pasta_do_projeto>

O plano (formato em references/plan.md) diz o vídeo, as palavras com tempo, as cenas de motion
graphics, as palavras de destaque e a marca. Todo o resto (legendas palavra a palavra, zooms,
flashes, efeitos sonoros, área segura do Reels) sai daqui, sempre igual.
"""
import html, json, os, shutil, subprocess, sys

PLAN, P = sys.argv[1], sys.argv[2]
plan = json.load(open(PLAN))
base = os.path.dirname(os.path.abspath(PLAN))
rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)

W, H = 1080, 1920
ACC = plan.get("accent", "#FF2D6F")
ACC2 = plan.get("accent2", "#7A5CFF")
FONT = plan.get("font", "Montserrat")
SFX_DIR = os.path.expanduser(plan.get("sfx_dir", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")))
SAFE_L, SAFE_W = 120, 768
# faixa do texto: 880 px = peito (rosto no alto do quadro). Selfie com o rosto baixo: ~360 (acima da cabeça).
TEXT_Y = int(plan.get("text_y", 880))
DY = TEXT_Y - 880
FACE = plan.get("face_y", "29%")  # ponto de zoom (altura do rosto)  # coluna livre do Reels/Shorts abaixo de y=840 (a barra de botões fica à direita)
os.makedirs(f"{P}/compositions", exist_ok=True)
os.makedirs(f"{P}/assets/sfx", exist_ok=True)

video = rel(plan["video"])
shutil.copy(video, f"{P}/assets/footage.mp4")
DUR = round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                                 capture_output=True, text=True).stdout) - 0.02, 2)

FIX = plan.get("fix_words", {})
words = []
for w in json.load(open(rel(plan["words"])))["words"]:
    t = w["w"]
    core = t.strip(",.!?…")
    if core in FIX:
        t = t.replace(core, FIX[core])
    words.append({"i": w["i"], "t": t, "s": w["s"], "e": w["e"]})
WI = {w["i"]: w for w in words}


def T(v):
    """Um tempo do plano: número (segundos) ou "w12" (início da palavra 12) / "w12e" (fim) / "w12+0.2"."""
    if isinstance(v, (int, float)):
        return float(v)
    v = str(v)
    off = 0.0
    for sep in ("+", "-"):
        if sep in v[1:]:
            k = v.rindex(sep)
            off = float(v[k:]); v = v[:k]
            break
    if v.startswith("w"):
        end = v.endswith("e")
        w = WI[int(v[1:-1] if end else v[1:])]
        return round((w["e"] if end else w["s"]) + off, 3)
    return float(v) + off


E = lambda s: html.escape(str(s))
SHADOW = "0 4px 0 rgba(0,0,0,.35), 0 0 24px rgba(0,0,0,.55)"
GLOW = f"0 6px 0 rgba(0,0,0,.35), 0 0 40px {ACC}99"


def accent(text, word):
    """Pinta `word` (se houver) na cor de destaque."""
    t = E(text)
    if word and word.lower() in text.lower():
        k = text.lower().index(word.lower())
        t = E(text[:k]) + f'<span class="acc">{E(text[k:k + len(word)])}</span>' + E(text[k + len(word):])
    return t


def fit(text, base, maxw=SAFE_W, k=0.7):
    return int(min(base, maxw / (k * max(len(text), 1))))


def scene_file(cid, body, css, js, full=False):
    return f"""<template>
<style>
  #root {{ position: absolute; inset: 0; }}
  .mx {{ font-family: "{FONT}", sans-serif; font-weight: 900; text-transform: uppercase; letter-spacing: -0.01em; }}
  .ui {{ font-family: "Inter", sans-serif; }}
  .acc {{ color: {ACC}; }}
  .col {{ position: absolute; left: {SAFE_L}px; width: {SAFE_W}px; text-align: center; }}
{css}
</style>
<div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
<div class="zone" style="position:absolute; inset:0; transform:translateY({DY if not full else 0}px);">
{body}
</div>
</div>
<script>
  const tl = gsap.timeline({{ paused: true }});
{js}
  window.__timelines["{cid}"] = tl;
</script>
</template>
"""


SFX = []      # (arquivo, tempo, volume, duração máx)
HITS = []     # (tempo, escala do zoom)  — punch-ins na câmera
FLASH = []    # tempos de flash branco
PIP = []      # (início, fim) em que a pessoa vira janelinha
BUSY = []     # (início, fim) em que a faixa do peito está ocupada por uma cena (sem legenda)
SCENES = []   # (id, início, duração, html)


def add_sfx(name, t, vol, maxd=None):
    SFX.append((name, t, vol, maxd))


# ---------------------------------------------------------------- cenas
def sc_title(i, c):
    """Gancho: linhas pequenas palavra a palavra + uma palavra herói gigante."""
    s0, s1 = T(c["start"]), T(c["end"])
    body, js = f'<div id="t{i}-wrap" class="col" style="top:{c.get("top", 880)}px;">', ""
    for li, ln in enumerate(c["lines"]):
        if ln.get("hero"):
            fs = fit(ln["text"], 150, k=0.72)
            body += f'<div id="t{i}-hero" class="mx acc" style="font-size:{fs}px; line-height:1; margin-top:6px; display:inline-block; text-shadow:{GLOW};">{E(ln["text"])}</div>'
            at = T(ln["at"])
            js += f'  tl.fromTo("#t{i}-hero", {{ opacity: 0, scale: 1.9, filter: "blur(14px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.28, ease: "expo.out" }}, {at - s0 - 0.04:.3f});\n'
            add_sfx("impact-bass-1", at - 0.01, 0.55, 0.9); HITS.append((at, 1.26)); FLASH.append(at)
            continue
        fs = fit(ln["text"], ln.get("size", 56), k=0.72)
        ws = ln["text"].split()
        times = ln.get("words_at")
        spans = " ".join(f'<span id="t{i}-{li}-{k}" style="display:inline-block;">{E(w)}</span>' for k, w in enumerate(ws))
        body += f'<div class="mx" style="font-size:{fs}px; line-height:1.1; color:#fff; text-shadow:{SHADOW};">{spans}</div>'
        if times:
            for k, tt in enumerate(times[:len(ws)]):
                js += f'  tl.fromTo("#t{i}-{li}-{k}", {{ opacity: 0, filter: "blur(8px)", y: 18 }}, {{ opacity: 1, filter: "blur(0px)", y: 0, duration: 0.16, ease: "power4.out" }}, {max(T(tt) - s0 - 0.03, 0):.3f});\n'
            HITS.append((T(times[0]), 1.12))
    body += "</div>"
    js += f'  tl.to("#t{i}-wrap", {{ opacity: 0, filter: "blur(10px)", duration: 0.16, ease: "power2.in" }}, {s1 - s0 - 0.19:.3f});\n'
    BUSY.append((s0, s1))
    add_sfx("whoosh-short", s1 - 0.15, 0.45)
    return s0, s1, body, "", js


def sc_steps(i, c):
    """Passos numerados que entram na palavra falada."""
    s0, s1 = T(c["start"]), T(c["end"])
    items = c["items"]
    gap = 122 if len(items) <= 3 else 92
    body, js = f'<div id="s{i}" class="col" style="top:880px; height:360px; text-align:left;">', ""
    for k, it in enumerate(items):
        fs = fit(it["text"], 44, maxw=SAFE_W - 150, k=0.72)
        body += f'<div id="s{i}-{k}" class="step" style="top:{k * gap}px;"><div class="num mx">{k + 1}</div><div class="lbl mx" style="font-size:{fs}px;">{E(it["text"])}</div></div>'
        at = T(it["at"])
        js += f'  tl.fromTo("#s{i}-{k}", {{ opacity: 0, x: -80, filter: "blur(10px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.42, ease: "expo.out" }}, {max(at - s0 - 0.05, 0):.3f});\n'
        js += f'  tl.fromTo("#s{i}-{k} .num", {{ scale: 0.3 }}, {{ scale: 1, duration: 0.45, ease: "back.out(2)" }}, {max(at - s0, 0):.3f});\n'
        add_sfx("pop" if k % 2 == 0 else "click", at, 0.32 if k % 2 == 0 else 0.6)
    body += "</div>"
    js += f'  tl.to("#s{i} .step", {{ opacity: 0, filter: "blur(8px)", duration: 0.16, ease: "power2.in", stagger: 0.04 }}, {s1 - s0 - 0.3:.3f});\n'
    css = f"""  .step {{ position:absolute; left:0; right:0; height:{gap - 18}px; display:flex; align-items:center; gap:22px; padding:0 24px;
     border-radius:26px; background:rgba(16,10,18,.82); border:2px solid {ACC}8c; box-shadow:0 12px 40px rgba(0,0,0,.45); }}
  .num {{ width:66px; height:66px; border-radius:50%; background:{ACC}; color:#fff; font-size:40px; display:flex; align-items:center; justify-content:center; flex:none; }}
  .lbl {{ color:#fff; white-space:nowrap; }}"""
    BUSY.append((s0, s1))
    return s0, s1, body, css, js


CHECK = '<svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path id="{id}" d="M5 12.5l4.5 4.5L19 7.5" pathLength="1" style="stroke-dasharray:1; stroke-dashoffset:1;"/></svg>'


def sc_checklist(i, c):
    """Lista de benefícios que vai sendo ticada."""
    s0, s1 = T(c["start"]), T(c["end"])
    body, js = f'<div id="k{i}" class="col" style="top:870px; left:{SAFE_L + 10}px; width:{SAFE_W - 20}px; height:380px; text-align:left;">', ""
    for k, it in enumerate(c["items"]):
        fs = fit(it["text"], 44, maxw=SAFE_W - 120, k=0.72)
        body += f'<div id="k{i}-{k}" class="ft" style="top:{k * 96}px;"><div class="box">{CHECK.format(id=f"k{i}-ck{k}")}</div><div class="fl mx" style="font-size:{fs}px;">{E(it["text"])}</div></div>'
        at = T(it["at"])
        js += f'  tl.fromTo("#k{i}-{k}", {{ opacity: 0, x: 70, filter: "blur(10px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.4, ease: "expo.out" }}, {max(at - s0 - 0.04, 0):.3f});\n'
        js += f'  tl.fromTo("#k{i}-{k} .box", {{ scale: 0.2, rotation: -25 }}, {{ scale: 1, rotation: 0, duration: 0.5, ease: "back.out(2.2)" }}, {max(at - s0, 0):.3f});\n'
        js += f'  tl.fromTo("#k{i}-ck{k}", {{ strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.22, ease: "power2.out" }}, {max(at - s0 + 0.14, 0):.3f});\n'
        add_sfx(["pop", "click", "sparkle", "pop"][k % 4], at, [0.32, 0.6, 0.5, 0.28][k % 4])
        HITS.append((at, 1.08 if k % 2 == 0 else 1.0))
    body += "</div>"
    js += f'  tl.to("#k{i} .ft", {{ opacity: 0, x: -50, filter: "blur(8px)", duration: 0.2, ease: "power3.in", stagger: 0.04 }}, {s1 - s0 - 0.28:.3f});\n'
    css = f"""  .ft {{ position:absolute; left:0; right:0; height:84px; display:flex; align-items:center; gap:22px; }}
  .box {{ width:72px; height:72px; border-radius:20px; background:{ACC}; display:flex; align-items:center; justify-content:center; flex:none; box-shadow:0 0 26px {ACC}99; }}
  .fl {{ color:#fff; white-space:nowrap; text-shadow:{SHADOW}; }}"""
    BUSY.append((s0, s1)); HITS.append((s1, 1.0))
    return s0, s1, body, css, js


DOC = '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h4"/></svg>'
FILM = '<svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/></svg>'
SEND = '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'


def sc_chat(i, c):
    """Demonstração: a pessoa vira janelinha embaixo e um chat mostra arquivos + pedido sendo digitado."""
    s0, s1 = T(c["start"]), T(c["end"])
    chips = ""
    js = f"""  tl.fromTo("#c{i}-title", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, 0.05);
  tl.fromTo("#c{i}-card", {{ opacity: 0, y: -60, scale: 0.92 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.6, ease: "expo.out" }}, 0.1);
"""
    for k, f in enumerate(c.get("files", [])[:2]):
        icon, col = (FILM, ACC2) if f.get("kind") == "video" or f["name"].lower().endswith((".mp4", ".mov")) else (DOC, ACC)
        chips += f'<div id="c{i}-f{k}" class="chip"><div class="ico" style="background:{col};">{icon}</div><div><div class="cn">{E(f["name"])}</div><div class="cs">{E(f.get("label", ""))}</div></div></div>'
        at = T(f["at"])
        js += f'  tl.fromTo("#c{i}-f{k}", {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.8)" }}, {at - s0:.3f});\n'
        add_sfx("pop", at, 0.32 - 0.05 * k)
    prompt = c["prompt"]
    ty0, ty1, send = T(c["type_from"]), T(c["type_to"]), T(c["send_at"])
    chars = "".join(f'<span class="ch" id="c{i}-ch{k}">{E(ch) if ch != " " else "&nbsp;"}</span>' for k, ch in enumerate(prompt))
    js += f'  for (let k = 0; k < {len(prompt)}; k++) tl.set("#c{i}-ch" + k, {{ opacity: 1 }}, {ty0 - s0:.3f} + k * {(ty1 - ty0) / len(prompt):.4f});\n'
    js += f'  tl.fromTo("#c{i}-send", {{ scale: 1 }}, {{ scale: 0.82, duration: 0.08, ease: "power2.in" }}, {send - s0:.3f});\n'
    js += f'  tl.to("#c{i}-send", {{ scale: 1, duration: 0.3, ease: "back.out(2.5)" }}, {send - s0 + 0.08:.3f});\n'
    js += f'  tl.to("#c{i}-card, #c{i}-title", {{ opacity: 0, y: -40, filter: "blur(10px)", duration: 0.25, ease: "power3.in" }}, {s1 - s0 - 0.35:.3f});\n'
    add_sfx("typing", ty0, 0.4); add_sfx("click", send, 0.6)
    title = c.get("title", "")
    body = f"""<div id="c{i}-title" class="col mx" style="top:290px; font-size:{fit(title, 56)}px; color:#fff;">{accent(title, c.get("title_accent"))}</div>
<div id="c{i}-card" class="ui"><div class="chips">{chips}</div>
  <div class="field"><div class="txt">{chars}<span class="caret"></span></div><div id="c{i}-send" class="send">{SEND}</div></div></div>"""
    css = f"""  #c{i}-card {{ position:absolute; left:{SAFE_L}px; width:{SAFE_W}px; top:380px; height:440px; border-radius:40px; background:rgba(22,16,26,.92);
     border:2px solid rgba(255,255,255,.10); box-shadow:0 30px 80px rgba(0,0,0,.55); padding:40px; }}
  .chips {{ display:flex; gap:20px; height:120px; }}
  .chip {{ flex:1; display:flex; align-items:center; gap:14px; padding:0 16px; border-radius:24px; background:rgba(255,255,255,.06); border:1.5px solid rgba(255,255,255,.12); min-width:0; }}
  .ico {{ width:60px; height:60px; border-radius:18px; display:flex; align-items:center; justify-content:center; flex:none; }}
  .cn {{ color:#fff; font-size:28px; font-weight:700; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
  .cs {{ color:rgba(255,255,255,.6); font-size:28px; margin-top:2px; }}
  .field {{ position:relative; margin-top:36px; height:180px; border-radius:28px; background:rgba(0,0,0,.35); border:2px solid {ACC}73; padding:30px 32px; }}
  .txt {{ color:#fff; font-size:42px; font-weight:700; line-height:1.25; padding-right:110px; }}
  .ch {{ opacity:0; }}
  .caret {{ display:inline-block; width:4px; height:46px; background:{ACC}; vertical-align:-6px; margin-left:4px; }}
  .send {{ position:absolute; right:24px; bottom:24px; width:84px; height:84px; border-radius:50%; background:{ACC}; display:flex; align-items:center; justify-content:center; box-shadow:0 0 30px {ACC}99; }}"""
    PIP.append((s0, s1 - 0.38)); BUSY.append((s0, s1))
    add_sfx("whoosh-short", s0 - 0.02, 0.5); add_sfx("whoosh", s1 - 0.4, 0.45)
    return s0, s1, body, css, js


def sc_slam(i, c):
    """Uma palavra gigante batendo na tela (PRONTO!, OLHA ISSO!)."""
    s0, s1, at = T(c["start"]), T(c["end"]), T(c["at"])
    fs = fit(c["text"], 140, k=0.75)
    body = f'<div id="m{i}" class="col mx acc" style="top:930px; font-size:{fs}px; text-shadow:0 8px 0 rgba(0,0,0,.35), 0 0 60px {ACC}b3;">{E(c["text"])}</div>'
    js = f"""  tl.fromTo("#m{i}", {{ opacity: 0, scale: 2.2, filter: "blur(18px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.22, ease: "expo.out" }}, {at - s0 - 0.03:.3f});
  tl.to("#m{i}", {{ opacity: 0, scale: 0.9, filter: "blur(10px)", duration: 0.14, ease: "power2.in" }}, {s1 - s0 - 0.17:.3f});
"""
    add_sfx("impact-bass-1", at - 0.01, 0.55, 0.9); HITS.append((at, 1.18)); HITS.append((s1, 1.0)); FLASH.append(at); BUSY.append((s0, s1))
    return s0, s1, body, "", js


def sc_cta(i, c):
    """Chamada final: palavra grande + caixa de comentário digitando a palavra-chave."""
    s0, s1 = T(c["start"]), T(c.get("end", DUR))
    at, ty, send = T(c["at"]), T(c["type_at"]), T(c["send_at"])
    kw = c["keyword"]
    cc = "".join(f'<span class="cc" id="q{i}-c{k}">{E(ch)}</span>' for k, ch in enumerate(kw))
    sub = c.get("sub", "")
    head = c.get("headline", "Comenta")
    body = f"""<div id="q{i}-big" class="col mx" style="top:860px; font-size:{fit(head, 128, k=0.75)}px; color:#fff; text-shadow:{SHADOW};">{E(head)}</div>
<div id="q{i}-box" class="ui"><div class="av mx">{E(c.get("avatar", "EU"))}</div>
  <div class="ctxt"><span id="q{i}-ph">{E(c.get("placeholder", "Adicione um comentário..."))}</span>{cc}<span class="caret"></span></div>
  <div id="q{i}-send" class="mx pub">{E(c.get("button", "Publicar"))}</div></div>
<div id="q{i}-sub" class="col mx" style="top:1160px; font-size:{fit(sub, 38)}px; color:#fff; text-shadow:{SHADOW};">{accent(sub, c.get("sub_accent"))}</div>"""
    js = f"""  tl.fromTo("#q{i}-big", {{ opacity: 0, scale: 1.8, filter: "blur(16px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.26, ease: "expo.out" }}, {at - s0 - 0.03:.3f});
  tl.fromTo("#q{i}-box", {{ opacity: 0, y: 60, scale: 0.9 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.5, ease: "expo.out" }}, {at - s0 + 0.15:.3f});
  tl.set("#q{i}-ph", {{ display: "none" }}, {ty - s0:.3f});
  for (let k = 0; k < {len(kw)}; k++) tl.set("#q{i}-c" + k, {{ display: "inline" }}, {ty - s0:.3f} + k * 0.085);
  tl.to("#q{i}-send", {{ scale: 1.25, duration: 0.1, ease: "power2.out" }}, {send - s0:.3f});
  tl.to("#q{i}-send", {{ scale: 1, duration: 0.25, ease: "back.out(2)" }}, {send - s0 + 0.1:.3f});
  tl.fromTo("#q{i}-box", {{ boxShadow: "0 20px 60px rgba(0,0,0,.5), 0 0 0 0px {ACC}00" }}, {{ boxShadow: "0 20px 60px rgba(0,0,0,.5), 0 0 0 8px {ACC}ff", duration: 0.3, ease: "power2.out" }}, {send - s0:.3f});
"""
    if sub:
        js += f'  tl.fromTo("#q{i}-sub", {{ opacity: 0, filter: "blur(8px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out" }}, {T(c.get("sub_at", send + 0.3)) - s0:.3f});\n'
    css = f"""  #q{i}-box {{ position:absolute; left:{SAFE_L}px; width:{SAFE_W}px; top:1010px; height:116px; border-radius:58px; background:rgba(255,255,255,.96);
     display:flex; align-items:center; padding:0 18px; gap:20px; box-shadow:0 20px 60px rgba(0,0,0,.5); }}
  .av {{ width:80px; height:80px; border-radius:50%; background:linear-gradient(135deg,{ACC},{ACC2}); color:#fff; font-size:30px; display:flex; align-items:center; justify-content:center; flex:none; }}
  .ctxt {{ flex:1; font-size:44px; font-weight:900; color:#111; white-space:nowrap; font-family:"{FONT}",sans-serif; overflow:hidden; }}
  #q{i}-ph {{ font-family:"Inter",sans-serif; font-weight:400; font-size:30px; color:#888; }}
  .cc {{ display:none; }}
  .caret {{ display:inline-block; width:4px; height:44px; background:{ACC}; vertical-align:-6px; margin-left:4px; }}
  .pub {{ font-size:32px; color:{ACC}; padding-right:16px; text-transform:none; }}"""
    add_sfx("riser", at - 3.4, 0.22, 3.5); add_sfx("impact-bass-1", at - 0.01, 0.55, 0.9); add_sfx("typing", ty, 0.35); add_sfx("click", send, 0.6)
    HITS.append((at, 1.14)); HITS.append((send, 1.0)); FLASH.append(at); BUSY.append((s0, s1))
    return s0, s1, body, css, js


def sc_lower(i, c):
    """Cartão de nome (quem está falando), na faixa do texto."""
    s0, s1 = T(c["start"]), T(c["end"])
    body = f"""<div id="l{i}" class="col" style="top:{c.get('top', 900)}px; text-align:left; left:{SAFE_L + 20}px;">
  <div id="l{i}-bar" class="lbar"></div>
  <div id="l{i}-name" class="mx lname">{E(c["name"])}</div>
  <div id="l{i}-role" class="ui lrole">{E(c.get("role", ""))}</div></div>"""
    css = f"""  .lbar {{ width:10px; height:150px; background:{ACC}; position:absolute; left:-30px; top:6px; border-radius:6px; transform-origin:50% 0; }}
  .lname {{ color:#fff; font-size:{fit(c["name"], 92, maxw=SAFE_W - 40, k=0.72)}px; line-height:1; text-shadow:{SHADOW}; }}
  .lrole {{ color:#fff; font-size:34px; font-weight:700; margin-top:12px; text-shadow:{SHADOW}; opacity:.92; }}"""
    js = f"""  tl.fromTo("#l{i}-bar", {{ scaleY: 0 }}, {{ scaleY: 1, duration: 0.35, ease: "expo.out" }}, 0.0);
  tl.fromTo("#l{i}-name", {{ opacity: 0, x: -40, filter: "blur(8px)" }}, {{ opacity: 1, x: 0, filter: "blur(0px)", duration: 0.4, ease: "expo.out" }}, 0.08);
  tl.fromTo("#l{i}-role", {{ opacity: 0, x: -30 }}, {{ opacity: 0.92, x: 0, duration: 0.4, ease: "expo.out" }}, 0.2);
  tl.to("#l{i}", {{ opacity: 0, filter: "blur(8px)", duration: 0.2, ease: "power2.in" }}, {s1 - s0 - 0.22:.3f});
"""
    add_sfx("whoosh-short", s0, 0.35)
    BUSY.append((s0, s1))
    return s0, s1, body, css, js


def sc_endcard(i, c):
    """Cartão final em tela cheia: escurece a imagem e mostra nome, cargo e linhas extras.
    Com "logo": fundo claro e a logo revelada como uma pincelada (para logos escuras/coloridas)."""
    s0, s1 = T(c["start"]), T(c.get("end", DUR))
    if c.get("layers"):
        # logo em camadas (mesmo tamanho de tela), cada uma com sua entrada
        lw = int(c.get("logo_width", 900))
        top = int(c.get("logo_top", 660))
        bg = c.get("bg", "rgba(236,242,255,.74)")
        body = f'<div id="e{i}-shade" class="eshade"></div>'
        css = f"""  .eshade {{ position:absolute; inset:0; background:{bg}; backdrop-filter: blur({int(c.get('blur', 18))}px); }}
  .elayer {{ position:absolute; left:{(W - lw) // 2}px; top:{top}px; width:{lw}px; height:auto; }}"""
        js = f'  tl.fromTo("#e{i}-shade", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4, ease: "power2.out" }}, 0);\n'
        MOVES = {
            "wipe-right": ('{ clipPath: "inset(0% 100% 0% 0%)" }', '{ clipPath: "inset(0% 0% 0% 0%)", duration: 0.45, ease: "power3.out" }'),
            "wipe-left": ('{ clipPath: "inset(0% 0% 0% 100%)" }', '{ clipPath: "inset(0% 0% 0% 0%)", duration: 0.45, ease: "power3.out" }'),
            "write": ('{ clipPath: "inset(0% 100% 0% 0%)" }', '{ clipPath: "inset(0% 0% 0% 0%)", duration: 0.55, ease: "power2.out" }'),
            "slam": ('{ opacity: 0, scale: 1.35, filter: "blur(14px)" }', '{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.32, ease: "expo.out" }'),
            "drop": ('{ opacity: 0, y: -34 }', '{ opacity: 1, y: 0, duration: 0.38, ease: "expo.out" }'),
            "fade": ('{ opacity: 0 }', '{ opacity: 1, duration: 0.4, ease: "power2.out" }'),
        }
        for k, L in enumerate(c["layers"]):
            src = rel(L["src"])
            ext = os.path.splitext(src)[1]
            shutil.copy(src, f"{P}/assets/logo{i}_{k}{ext}")
            body += f'\n<img id="e{i}-l{k}" class="elayer" src="assets/logo{i}_{k}{ext}" alt="" />'
            fr, to = MOVES[L.get("in", "fade")]
            js += f'  tl.fromTo("#e{i}-l{k}", {fr}, {to}, {float(L.get("at", 0.3)):.2f});\n'
            if L.get("in") == "slam":
                add_sfx("impact-bass-1", s0 + float(L.get("at", 0.3)) + 0.02, 0.45, 0.9)
            elif L.get("in") in ("wipe-right", "wipe-left"):
                add_sfx("whoosh-short", s0 + float(L.get("at", 0.3)) - 0.05, 0.3)
        BUSY.append((s0, s1))
        return s0, s1, body, css, js
    if c.get("logo"):
        src = rel(c["logo"])
        ext = os.path.splitext(src)[1]
        shutil.copy(src, f"{P}/assets/logo{i}{ext}")
        lw = int(c.get("logo_width", 900))
        bg = c.get("bg", "#F4F7FF")
        body = f"""<div id="e{i}-shade" class="eshade"></div>
<img id="e{i}-logo" class="elogo" src="assets/logo{i}{ext}" alt="logo" />"""
        css = f"""  .eshade {{ position:absolute; inset:0; background:radial-gradient(1100px 900px at 50% 45%, {bg}, {bg}f2 60%, {bg}e6); }}
  .elogo {{ position:absolute; left:{(W - lw) // 2}px; top:{int(c.get('logo_top', 640))}px; width:{lw}px; height:auto; }}"""
        js = f"""  tl.fromTo("#e{i}-shade", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45, ease: "power2.out" }}, 0);
  tl.fromTo("#e{i}-logo", {{ clipPath: "inset(0% 100% 0% 0%)", scale: 1.06 }}, {{ clipPath: "inset(0% 0% 0% 0%)", scale: 1, duration: 0.7, ease: "power3.inOut" }}, 0.3);
"""
        add_sfx("whoosh", s0 + 0.28, 0.4); BUSY.append((s0, s1))
        return s0, s1, body, css, js
    lines = c.get("lines", [])
    body = f"""<div id="e{i}-shade" class="eshade"></div>
<div id="e{i}" class="col" style="top:{c.get('top', 700)}px;">
  <div id="e{i}-kick" class="ui ekick">{E(c.get("kicker", ""))}</div>
  <div id="e{i}-name" class="mx ename">{E(c["name"])}</div>
  <div id="e{i}-rule" class="erule"></div>
  {''.join(f'<div id="e{i}-ln{k}" class="ui eline">{E(t)}</div>' for k, t in enumerate(lines))}
</div>"""
    css = f"""  .eshade {{ position:absolute; inset:0; background:radial-gradient(1200px 900px at 50% 45%, rgba(8,10,20,.55), rgba(8,10,20,.9)); }}
  .ekick {{ color:{ACC}; font-size:34px; font-weight:800; letter-spacing:.18em; text-transform:uppercase; }}
  .ename {{ color:#fff; font-size:{fit(c["name"], 190, k=0.75)}px; line-height:1; margin-top:10px; text-shadow:0 8px 40px rgba(0,0,0,.6); }}
  .erule {{ width:220px; height:8px; background:{ACC}; margin:28px auto 26px; border-radius:4px; }}
  .eline {{ color:#fff; font-size:40px; font-weight:700; line-height:1.35; opacity:.95; }}"""
    js = f"""  tl.fromTo("#e{i}-shade", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 0);
  tl.fromTo("#e{i}-kick", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "expo.out" }}, 0.25);
  tl.fromTo("#e{i}-name", {{ opacity: 0, scale: 1.6, filter: "blur(16px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.45, ease: "expo.out" }}, 0.35);
  tl.fromTo("#e{i}-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.45, ease: "expo.out" }}, 0.6);
"""
    for k in range(len(lines)):
        js += f'  tl.fromTo("#e{i}-ln{k}", {{ opacity: 0, y: 24 }}, {{ opacity: 0.95, y: 0, duration: 0.4, ease: "expo.out" }}, {0.75 + 0.15 * k:.2f});\n'
    add_sfx("impact-bass-1", s0 + 0.34, 0.5, 0.9); FLASH.append(s0 + 0.35); BUSY.append((s0, s1))
    return s0, s1, body, css, js


for k, bt in enumerate(plan.get("burns", [])):  # flash queimado: whoosh no corte
    add_sfx("whoosh" if k % 2 else "whoosh-short", T(bt) - 0.12, 0.38)


KINDS = {"lower": sc_lower, "endcard": sc_endcard, "title": sc_title, "steps": sc_steps, "checklist": sc_checklist, "chat": sc_chat, "slam": sc_slam, "cta": sc_cta}
for i, c in enumerate(plan.get("scenes", [])):
    s0, s1, body, css, js = KINDS[c["type"]](i, c)
    cid = f'{c["type"]}{i}'
    open(f"{P}/compositions/{cid}.html", "w").write(scene_file(cid, body, css, js, full=c["type"] == "endcard"))
    SCENES.append((cid, round(s0, 3), round(s1 - s0, 3)))

# ---------------------------------------------------------------- legendas
EMPH = {e.lower() for e in plan.get("emphasis", [])}
MAXW = plan.get("caption_words", 3)
busy = lambda t: any(a - 0.05 <= t < b for a, b in BUSY)
groups, cur = [], []
for k, w in enumerate(words):
    if busy(w["s"]) or busy((w["s"] + w["e"]) / 2):
        if cur:
            groups.append(cur); cur = []
        continue
    if cur and (len(cur) >= MAXW or w["s"] - cur[-1]["e"] > 0.15 or cur[-1]["t"][-1:] in ".?!,"):
        groups.append(cur); cur = []
    cur.append(w)
if cur:
    groups.append(cur)
cap_body, cap_js = "", ""
STYLE = plan.get("caption_style", "karaoke")  # karaoke | dynamic | hormozi
for gi, g in enumerate(groups):
    if STYLE in ("dynamic", "hormozi"):
        continue
    st = round(max(g[0]["s"] - 0.06, 0.1), 2)
    nxt = groups[gi + 1][0]["s"] - 0.06 if gi + 1 < len(groups) else DUR
    en = min(g[-1]["e"] + 0.25, nxt, DUR)
    for a, b in BUSY:  # nunca divide a faixa do peito com uma cena
        if st < a < en:
            en = a
    en = round(en, 2)
    if en - st < 0.12:
        continue
    txt = " ".join(w["t"].strip(",.") for w in g)
    fs = fit(txt.upper(), 104, maxw=720, k=0.68)
    spans = ""
    for wi, w in enumerate(g):
        tw = w["t"].strip(",.")
        em = tw.strip("?!").lower() in EMPH
        spans += f'<span id="cw{gi}-{wi}" class="cw{" em" if em else ""}">{E(tw)}</span>'
        if em:
            cap_js += f'  tl.fromTo("#cw{gi}-{wi}", {{ color: "rgba(255,255,255,.5)", scale: 1 }}, {{ color: "{ACC}", scale: 1.08, duration: 0.14, ease: "back.out(3)" }}, {w["s"]});\n'
            HITS.append((w["s"], 1.2))
        else:
            cap_js += f'  tl.fromTo("#cw{gi}-{wi}", {{ color: "rgba(255,255,255,.5)" }}, {{ color: "#ffffff", duration: 0.06 }}, {w["s"]});\n'
    cap_body += f'\n  <div id="cg{gi}" class="clip cg mx" data-start="{st}" data-duration="{round(en - st, 2)}" data-track-index="0" style="font-size:{fs}px;"><div id="cgi{gi}">{spans}</div></div>'
    cap_js += f'  tl.fromTo("#cgi{gi}", {{ opacity: 0, scale: 0.86, y: 14 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.14, ease: "back.out(2)" }}, {st});\n'
    cap_js += f'  tl.to("#cgi{gi}", {{ opacity: 0, duration: 0.1, ease: "power2.in" }}, {en - 0.1:.2f});\n  tl.set("#cgi{gi}", {{ opacity: 0 }}, {en - 0.001:.3f});\n'
cap_css = f"""  .cg {{ position:absolute; left:{SAFE_L}px; width:{SAFE_W}px; top:{1050 + DY}px; text-align:center; color:#fff; line-height:1.1; overflow:visible;
     text-shadow:0 5px 0 rgba(0,0,0,.45), 0 0 26px rgba(0,0,0,.6); }}
  .cw {{ display:inline-block; margin:0 0.13em; }}
  .cw.em {{ margin:0 0.45em; text-shadow:0 5px 0 rgba(0,0,0,.45), 0 0 34px {ACC}bf; }}"""
if STYLE == "hormozi":
    # frase inteira aparece junto com um pop curto; a palavra falada fica na cor de destaque e cresce 8%
    HACC = plan.get("caption_accent", "#FFE047")
    for gi, g in enumerate(groups):
        st = round(max(g[0]["s"] - 0.04, 0.1), 2)
        nxt = groups[gi + 1][0]["s"] - 0.04 if gi + 1 < len(groups) else DUR
        en = min(g[-1]["e"] + 0.1, nxt, DUR)
        for a_, b_ in BUSY:
            if st < a_ < en:
                en = a_
        en = round(en, 2)
        if en - st < 0.12:
            continue
        txt = " ".join(w["t"].strip(",.") for w in g)
        longest = max(len(w["t"].strip(",.")) for w in g)
        fs = fit("X" * longest, int(plan.get("caption_size", 80)), maxw=640, k=0.74)  # tamanho fixo; só encolhe se a palavra não couber
        spans = ""
        for wi, w in enumerate(g):
            tw = w["t"].strip(",.")
            spans += f'<span id="cw{gi}-{wi}" class="cw">{E(tw)}</span>'
            on = max(w["s"], st)
            off = w["e"] if wi + 1 == len(g) else g[wi + 1]["s"]
            cap_js += f'  tl.fromTo("#cw{gi}-{wi}", {{ color: "#FFFFFF", scale: 1 }}, {{ color: "{HACC}", scale: 1.08, duration: 0.05 }}, {on:.3f});\n'
            if wi + 1 < len(g):
                cap_js += f'  tl.to("#cw{gi}-{wi}", {{ color: "#FFFFFF", scale: 1, duration: 0.05 }}, {max(off, on + 0.06):.3f});\n'
            if tw.strip("?!").lower() in EMPH:
                HITS.append((w["s"], 1.15))
        cap_body += f'\n  <div id="cg{gi}" class="clip cg mx" data-start="{st}" data-duration="{round(en - st, 2)}" data-track-index="0" style="font-size:{fs}px;"><div id="cgi{gi}">{spans}</div></div>'
        cap_js += f'  tl.fromTo("#cgi{gi}", {{ scale: 0.92 }}, {{ scale: 1.045, duration: 0.12, ease: "power2.out" }}, {st});\n'
        cap_js += f'  tl.to("#cgi{gi}", {{ scale: 1, duration: 0.11, ease: "power2.inOut" }}, {st + 0.12:.3f});\n'
        cap_js += f'  tl.set("#cgi{gi}", {{ opacity: 0 }}, {en - 0.001:.3f});\n'
    cap_css = f"""  .cg {{ position:absolute; left:{SAFE_L + 34}px; width:{SAFE_W - 68}px; top:{1030 + DY}px; text-align:center; color:#fff; line-height:1.1; overflow:visible;
     font-family:"Archivo Black","Montserrat",sans-serif; font-weight:400; letter-spacing:-0.025em;
     -webkit-text-stroke: 4px #101010; paint-order: stroke fill; text-shadow:0 3px 12px rgba(0,0,0,.8), 0 1px 2px rgba(0,0,0,.9); }}
  .cg > div {{ display:inline-block; }}
  .cw {{ display:inline-block; margin:0 0.24em; transform-origin:50% 60%; }}"""
if STYLE == "dynamic":
    # cada palavra entra sozinha com um "soco"; destaques ganham uma tarja na cor de destaque;
    # o bloco alterna uma leve inclinação; sai rápido com desfoque
    for gi, g in enumerate(groups):
        st = round(max(g[0]["s"] - 0.04, 0.1), 2)
        nxt = groups[gi + 1][0]["s"] - 0.04 if gi + 1 < len(groups) else DUR
        en = min(g[-1]["e"] + 0.2, nxt, DUR)
        for a_, b_ in BUSY:
            if st < a_ < en:
                en = a_
        en = round(en, 2)
        if en - st < 0.12:
            continue
        txt = " ".join(w["t"].strip(",.") for w in g)
        fs = fit(txt.upper(), 124, maxw=700, k=0.7)
        rot = (-3, 2.5, -1.5, 3)[gi % 4]
        spans = ""
        for wi, w in enumerate(g):
            tw = w["t"].strip(",.")
            em = tw.strip("?!").lower() in EMPH
            spans += f'<span id="cw{gi}-{wi}" class="cw{" em" if em else ""}">{E(tw)}</span>'
            t_in = max(w["s"] - 0.03, st)
            if em:
                cap_js += f'  tl.fromTo("#cw{gi}-{wi}", {{ opacity: 0, scale: 2.1, rotation: -8, filter: "blur(10px)" }}, {{ opacity: 1, scale: 1.12, rotation: 0, filter: "blur(0px)", duration: 0.2, ease: "back.out(2.6)" }}, {t_in:.3f});\n'
                HITS.append((w["s"], 1.2))
            else:
                cap_js += f'  tl.fromTo("#cw{gi}-{wi}", {{ opacity: 0, scale: 1.7, y: 30, filter: "blur(8px)" }}, {{ opacity: 1, scale: 1, y: 0, filter: "blur(0px)", duration: 0.16, ease: "back.out(2.2)" }}, {t_in:.3f});\n'
        cap_body += f'\n  <div id="cg{gi}" class="clip cg mx" data-start="{st}" data-duration="{round(en - st, 2)}" data-track-index="0" style="font-size:{fs}px;"><div id="cgi{gi}">{spans}</div></div>'
        cap_js += f'  tl.fromTo("#cgi{gi}", {{ rotation: 0 }}, {{ rotation: {rot}, duration: 0.25, ease: "back.out(2)" }}, {st});\n'
        cap_js += f'  tl.to("#cgi{gi}", {{ opacity: 0, scale: 0.85, filter: "blur(8px)", duration: 0.1, ease: "power2.in" }}, {en - 0.1:.2f});\n  tl.set("#cgi{gi}", {{ opacity: 0 }}, {en - 0.001:.3f});\n'
    cap_css = f"""  .cg {{ position:absolute; left:{SAFE_L + 34}px; width:{SAFE_W - 68}px; top:{1030 + DY}px; text-align:center; color:#fff; line-height:1.08; overflow:visible;
     -webkit-text-stroke: 3px rgba(0,0,0,.85); paint-order: stroke fill; text-shadow:0 8px 0 rgba(0,0,0,.5), 0 0 30px rgba(0,0,0,.55); }}
  .cg > div {{ display:inline-block; }}
  .cw {{ display:inline-block; margin:0 0.12em; }}
  .cw.em {{ color:#111; background:{ACC}; padding:0.02em 0.22em 0.06em; border-radius:0.16em; margin:0.05em 0.2em;
     -webkit-text-stroke:0; text-shadow:none; box-shadow:0 10px 30px rgba(0,0,0,.45); }}"""
open(f"{P}/compositions/captions.html", "w").write(scene_file("captions", cap_body, cap_css, cap_js, full=True))

# ---------------------------------------------------------------- efeitos sonoros
audio, lanes = "", [0.0, 0.0, 0.0]
SFX.sort(key=lambda x: x[1])
for n, (name, t, vol, maxd) in enumerate(SFX):
    src = f"{SFX_DIR}/{name}.mp3"
    if not os.path.exists(src) or t < 0 or t >= DUR - 0.1:
        continue
    shutil.copy(src, f"{P}/assets/sfx/{name}.mp3")
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    d = min(d, maxd or d, DUR - t)
    fade = ' data-fade-out="0.45"' if maxd else ""
    lane = next((k for k in range(3) if lanes[k] <= t + 1e-6), 2)
    lanes[lane] = t + d
    audio += f'\n      <audio id="sfx{n}" class="clip" src="assets/sfx/{name}.mp3" data-start="{t:.2f}" data-duration="{d:.2f}" data-volume="{vol}"{fade} data-track-index="{9 + lane}"></audio>'

# ---------------------------------------------------------------- câmera
cam = ""
in_pip = lambda t: any(a - 0.1 <= t <= b + 0.6 for a, b in PIP)
last = -1.0
for t, s in sorted(HITS):
    if in_pip(t) or t - last < 0.35 or t >= DUR:
        continue
    cam += f'      tl.set("#cam", {{ scale: {s} }}, {t:.2f});\n'
    last = t
    # volta ao normal depois de um destaque, se nada mais acontecer logo
    if s >= 1.18:
        nxt = [x for x, _ in HITS if x > t + 0.05]
        back = min(t + 0.9, (nxt[0] if nxt else DUR) - 0.01)
        if not in_pip(back) and back < DUR:
            cam += f'      tl.set("#cam", {{ scale: 1.0 }}, {back:.2f});\n'
for a, b in PIP:
    cam += f"""      tl.set("#cam", {{ scale: 1, transformOrigin: "50% 50%" }}, {a - 0.04:.2f});
      tl.to("#cam", {{ scale: 0.5, y: 440, borderRadius: 64, duration: 0.55, ease: "power3.inOut" }}, {a - 0.02:.2f});
      tl.to("#scrim", {{ opacity: 0, duration: 0.3 }}, {a:.2f});
      tl.to("#cam", {{ scale: 1, y: 0, borderRadius: 0, duration: 0.5, ease: "power3.inOut" }}, {b:.2f});
      tl.to("#scrim", {{ opacity: 1, duration: 0.3 }}, {b + 0.2:.2f});
      tl.set("#cam", {{ transformOrigin: "50% {FACE}" }}, {b + 0.52:.2f});
"""
for t in [T(x) for x in plan.get("burns", [])]:
    cam += f'''      tl.fromTo("#burn", {{ opacity: 0, x: -260, scale: 1.1 }}, {{ opacity: 0.95, x: 0, scale: 1, duration: 0.12, ease: "power2.out" }}, {t - 0.1:.2f});
      tl.to("#burn", {{ opacity: 0, x: 220, duration: 0.38, ease: "power2.in" }}, {t + 0.04:.2f});
'''
for t in FLASH:
    cam += f'      tl.set("#flash", {{ opacity: 0.85 }}, {t:.2f});\n      tl.to("#flash", {{ opacity: 0, duration: 0.22, ease: "power2.out" }}, {t + 0.01:.2f});\n'

hosts = "".join(f"""
      <div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{st}" data-duration="{du}"
        data-track-index="2" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:5;"></div>""" for cid, st, du in SCENES)
hosts += f"""
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{DUR}"
        data-track-index="3" data-track-kind="captions" data-width="{W}" data-height="{H}" style="z-index:6;"></div>"""

open(f"{P}/index.html", "w").write(f"""<!doctype html>
<html lang="pt-BR" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #0b0710; }}
      body {{ font-family: "Inter", sans-serif; }}
      #bg {{ position: absolute; inset: 0; z-index: 0;
        background: radial-gradient(900px 700px at 50% 25%, {ACC}59, {ACC}00 70%), radial-gradient(700px 600px at 85% 90%, {ACC2}40, {ACC2}00 70%), #0b0710; }}
      #cam {{ position: absolute; inset: 0; z-index: 1; overflow: hidden; transform-origin: 50% {FACE}; }}
      #footage {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; object-fit: cover; }}
      #scrim {{ position: absolute; left: 0; right: 0; top: {780 + DY}px; height: 620px; pointer-events: none;
        background: linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,.42) 35%, rgba(0,0,0,.42) 70%, rgba(0,0,0,0) 100%); }}
      #flash {{ position: absolute; inset: 0; z-index: 20; background: #fff; pointer-events: none; opacity: 0; }}
      #burn {{ position: absolute; inset: -10%; z-index: 19; pointer-events: none; opacity: 0; mix-blend-mode: screen;
        background: radial-gradient(520px 900px at 30% 50%, rgba(255,250,235,1), rgba(255,170,60,.85) 35%, rgba(255,80,20,.35) 60%, rgba(255,60,0,0) 75%),
                    radial-gradient(400px 700px at 80% 30%, rgba(255,200,120,.7), rgba(255,120,40,0) 70%); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
      <div id="bg"></div>
      <div id="cam">
        <video id="footage" class="clip" src="assets/footage.mp4" playsinline data-has-audio="true" data-volume="1"
          data-start="0" data-duration="{DUR}" data-track-index="0"></video>
        <div id="scrim"></div>
      </div>
      <div id="burn" data-layout-ignore></div>
      <div id="flash" data-layout-ignore></div>
{hosts}
{audio}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
{cam}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")
for f in ("hyperframes.json",):
    if not os.path.exists(f"{P}/{f}"):
        json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
                   "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
                   "media": {"autoProxy": True}}, open(f"{P}/{f}", "w"), indent=2)
print(f"projeto pronto: {len(SCENES)} cenas, {len(groups)} legendas, {len(SFX)} efeitos, {DUR}s → {P}")
