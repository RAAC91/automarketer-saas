"""Biblioteca de música CC0 (domínio público) a partir do acervo SoundSafari/cc0-1.0-music no GitHub
(~9 mil faixas de Free Music Archive, Chosic, FreePD, Pixabay e Freesound, todas CC0 = livres para Reels sem crédito).

Clona só o índice (sem baixar áudio) e puxa cada faixa sob demanda.

uso:
  python3 musica_cc0.py buscar "<regex>"            # lista faixas cujo nome casa com o regex (sem chiptune)
  python3 musica_cc0.py baixar <pasta> "<regex>"    # copia as faixas que casam para <pasta>
  python3 musica_cc0.py analisar <pasta>            # BPM, punch, brilho, grave e trecho mais forte de cada faixa
  python3 musica_cc0.py batidas <faixa.mp3> <saida.json> [bpm_aprox]   # batidas + mapa de energia + maiores subidas

Regex prontos:
  adrenalina/luta: "metal|rock|fight|battle|power|furious|hardwave|clash|army|climax|action|epic|warrior"
  calmo/moda:      "chill|lofi|lo-fi|ambient|soft|piano|acoustic|smooth|groove"
"""
import json, os, re, subprocess, sys

REPO = "https://github.com/SoundSafari/cc0-1.0-music"
CACHE = os.path.expanduser("~/.cache/editor-de-videos/cc0-1.0-music")
# cara de videogame (o dono reprovou para vídeo de luta)
CHIP = re.compile(r"komiku|chiptune|8.?bit|retro|arcade|video.?game|game.?boy|nes\b|pixel", re.I)


def indice():
    if not os.path.isdir(os.path.join(CACHE, ".git")):
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
        # --filter=blob:none + --no-checkout: baixa só a lista de arquivos (segundos), não os 9 mil áudios
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", REPO, CACHE],
                       check=True, env=env)
    # ATENÇÃO: nunca use `git ls-tree -l` aqui — pedir o tamanho força o download de todos os áudios (GBs)
    out = subprocess.run(["git", "-C", CACHE, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", "HEAD"],
                         check=True, capture_output=True, text=True).stdout
    return [p for p in out.splitlines() if re.search(r"\.(mp3|ogg|wav)$", p, re.I)]


def buscar(rx):
    r = re.compile(rx, re.I)
    return [p for p in indice() if r.search(os.path.basename(p)) and not CHIP.search(p)]


def baixar(dest, rx):
    os.makedirs(dest, exist_ok=True)
    for i, p in enumerate(buscar(rx), 1):
        nome = re.sub(r"\(chosic\.com\)", "", os.path.basename(p)).replace(" ", "_")
        out = os.path.join(dest, f"{i:02d}_{nome}")
        with open(out, "wb") as f:
            subprocess.run(["git", "-C", CACHE, "show", f"HEAD:{p}"], check=True, stdout=f)
        print(out)


def analisar(pasta):
    import glob, warnings
    import numpy as np, librosa
    warnings.filterwarnings("ignore")
    print("faixa | dur | bpm | perc (batida) | cent (brilho; guitarra distorcida ~1800-3200) | flat | grave | trecho mais forte")
    for f in sorted(glob.glob(os.path.join(pasta, "*.mp3"))):
        y, sr = librosa.load(f, sr=22050, mono=True)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        rms = librosa.feature.rms(y=y, hop_length=2048)[0]
        win = int(34 * sr / 2048)
        best = int(np.argmax(np.convolve(rms, np.ones(win), "valid"))) if len(rms) > win else 0
        seg = y[best * 2048: best * 2048 + 34 * sr]
        _, P = librosa.effects.hpss(seg)
        perc = float(np.sum(P ** 2) / (np.sum(seg ** 2) + 1e-9))
        cent = float(np.mean(librosa.feature.spectral_centroid(y=seg, sr=sr)))
        flat = float(np.mean(librosa.feature.spectral_flatness(y=seg)))
        S = np.abs(librosa.stft(seg)); fr = librosa.fft_frequencies(sr=sr)
        bass = float(S[fr < 120].sum() / S.sum())
        print(f"{os.path.basename(f)[:55]:55s} {len(y)/sr:5.0f}s {float(np.atleast_1d(tempo)[0]):6.1f} "
              f"perc{perc:5.2f} cent{cent:6.0f} flat{flat:6.3f} grave{bass:5.2f} @{best*2048/sr:4.0f}s")


def batidas(f, out, bpm=120.0):
    import warnings
    import numpy as np, librosa
    warnings.filterwarnings("ignore")
    y, sr = librosa.load(f, sr=22050)
    oenv = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=sr, start_bpm=bpm)
    bt = librosa.frames_to_time(beats, sr=sr)
    r = librosa.feature.rms(y=y, hop_length=2205)[0]; m = r.max()   # 0,1 s por caractere
    barra = "".join("█" if v > .8 * m else "▆" if v > .6 * m else "▄" if v > .4 * m else "▂" if v > .2 * m else "_" for v in r)
    sec = [float(np.mean(r[s * 10:(s + 1) * 10])) for s in range(len(r) // 10)]
    saltos = sorted(((np.mean(sec[s:s + 3]) - np.mean(sec[s - 3:s]), s) for s in range(3, len(sec) - 3)), reverse=True)[:6]
    print(f"tempo {float(np.atleast_1d(tempo)[0]):.1f} bpm · {len(bt)} batidas · intervalo {float(np.median(np.diff(bt))):.3f}s")
    print("energia (0,1 s por caractere):"); print(barra[:600])
    print("maiores subidas (segundo):", [s for _, s in saltos])
    json.dump({"beats": bt.tolist(), "tempo": float(np.atleast_1d(tempo)[0])}, open(out, "w"))
    print("batidas ->", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "buscar":
        print("\n".join(buscar(sys.argv[2])))
    elif cmd == "baixar":
        baixar(sys.argv[2], sys.argv[3])
    elif cmd == "analisar":
        analisar(sys.argv[2])
    elif cmd == "batidas":
        batidas(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 120.0)
    else:
        print(__doc__)
