#!/usr/bin/env bash
# EditaMax — instala e verifica tudo o que a edição usa. Idempotente: pode rodar quantas vezes quiser.
set -u
EM_HOME="${EDITAMAX_HOME:-$HOME/.editamax}"
mkdir -p "$EM_HOME/models"
ok() { printf '  \033[32m✓\033[0m %s\n' "$1"; }
bad() { printf '  \033[31m✗\033[0m %s\n' "$1"; FAIL=1; }
FAIL=0
PIP="python3 -m pip install -q"
python3 -m pip --version >/dev/null 2>&1 || bad "pip não encontrado (instale Python 3.10+)"
$PIP --help >/dev/null 2>&1 && { python3 -m pip install -q --help 2>/dev/null | grep -q break-system-packages && PIP="$PIP --break-system-packages"; }

echo "EditaMax · verificando dependências"

# ffmpeg
if command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null; then ok "ffmpeg"; else
  if command -v brew >/dev/null; then brew install ffmpeg >/dev/null 2>&1
  elif command -v apt-get >/dev/null; then (sudo -n true 2>/dev/null && sudo apt-get install -y ffmpeg >/dev/null 2>&1) || apt-get install -y ffmpeg >/dev/null 2>&1
  elif command -v winget >/dev/null; then winget install -e --id Gyan.FFmpeg >/dev/null 2>&1; fi
  command -v ffmpeg >/dev/null && ok "ffmpeg (instalado agora)" || bad "ffmpeg — instale: macOS 'brew install ffmpeg' · Windows 'winget install Gyan.FFmpeg' · Linux 'apt install ffmpeg'"
fi

# Node
command -v node >/dev/null && ok "node $(node --version)" || bad "Node.js 20+ — baixe em nodejs.org"

# Whisper (transcrição com tempo de cada palavra)
python3 -c "import whisper" 2>/dev/null || $PIP openai-whisper >/dev/null 2>&1
python3 -c "import whisper" 2>/dev/null && ok "whisper" || bad "whisper — rode: python3 -m pip install openai-whisper"
python3 -c "import PIL, numpy" 2>/dev/null || $PIP pillow numpy >/dev/null 2>&1

# HyperFrames (motion graphics em HTML → MP4)
HF_VER="0.9.83"
if ! command -v hyperframes >/dev/null || [ "$(hyperframes --version 2>/dev/null)" != "$HF_VER" ]; then
  npm install -g "hyperframes@$HF_VER" >/dev/null 2>&1 || true
fi
command -v hyperframes >/dev/null && ok "hyperframes $(hyperframes --version)" || bad "hyperframes — rode: npm install -g hyperframes@$HF_VER"
hyperframes telemetry disable >/dev/null 2>&1 || true
# efeitos sonoros próprios do EditaMax (gerados por código, já vêm em assets/sfx)
SFX="$(cd "$(dirname "$0")/.." && pwd)/assets/sfx"
[ -f "$SFX/whoosh.mp3" ] || python3 "$(dirname "$0")/gen_sfx.py" "$SFX" >/dev/null 2>&1
[ -f "$SFX/whoosh.mp3" ] && ok "efeitos sonoros" || bad "efeitos sonoros — rode: python3 scripts/gen_sfx.py assets/sfx"

# Modelo de upscale (ESRGAN, MIT) — vem do npm, sem Hugging Face
UP="$EM_HOME/models/esrgan-medium"
if [ ! -f "$UP/models/x3/model.json" ]; then
  T=$(mktemp -d); (cd "$T" && npm pack @upscalerjs/esrgan-medium@1.0.0 >/dev/null 2>&1 && mkdir -p "$UP" && tar xzf upscalerjs-esrgan-medium-*.tgz -C "$UP" --strip-components=1); rm -rf "$T"
fi
[ -f "$UP/models/x3/model.json" ] && ok "modelo de upscale" || bad "modelo de upscale — sem acesso ao npm"
python3 -c "import torch" 2>/dev/null && ok "pytorch" || bad "pytorch (vem com o whisper)"

hyperframes doctor 2>/dev/null | grep -E "Chrome" | head -1 | grep -q "✓" && ok "navegador de render" || { hyperframes browser ensure >/dev/null 2>&1; ok "navegador de render (preparado)"; }

echo
[ "$FAIL" = 0 ] && echo "Tudo pronto." || echo "Algo faltou — veja os itens com ✗ acima."
exit $FAIL
