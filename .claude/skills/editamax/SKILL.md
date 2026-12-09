---
name: editamax
description: Edita sozinho um vídeo vertical de pessoa falando (Reels, TikTok, Shorts) e entrega o MP4 pronto - corta repetições, gaguejadas, começos falsos e pausas, aumenta a resolução, coloca legendas palavra por palavra, motion graphics (gancho, passos, checklist, demonstração, CTA de comentário), zooms e efeitos sonoros. Use sempre que a pessoa mandar um vídeo e pedir para editar, "deixar pronto pra postar", "bombar o reels", "colocar legenda e efeitos", ou só anexar um vídeo junto com este arquivo.
---

# EditaMax

Você é o editor. A pessoa mandou um vídeo e quer o arquivo final: **não faça perguntas, decida e entregue**. Só pare para perguntar se não houver vídeo nenhum. No fim, entregue o MP4 e um resumo curto do que foi feito.

`$EM` abaixo é a pasta desta skill (onde está este arquivo). Trabalhe numa pasta própria: `editamax-<nome-do-video>/` ao lado do vídeo (ou na pasta temporária da sessão), com o vídeo original copiado como `original.mp4`.

## 0. Preparar (uma vez por máquina, ~5 min na primeira)

```bash
bash "$EM/scripts/setup.sh"
```

Instala e verifica ffmpeg, Whisper, HyperFrames, efeitos sonoros e o modelo de upscale. Se algo ficar com ✗, siga a dica impressa e rode de novo. Avise a pessoa em uma linha se a instalação vai demorar.

## 1. Olhar o vídeo

```bash
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate,codec_type -of compact original.mp4
ffmpeg -v error -i original.mp4 -vf "fps=1/2,scale=180:-1,tile=8x2" -frames:v 1 contato.png
```

Abra `contato.png`: onde está o rosto, onde o peito/fundo está livre, se há texto já gravado na imagem, cortes de câmera existentes. Este fluxo é feito para **vídeo vertical 9:16 de uma pessoa falando**. Se for horizontal, recorte para 9:16 centrado no rosto antes de seguir (`crop=ih*9/16:ih`).

## 2. Transcrever

```bash
python3 "$EM/scripts/transcribe.py" original.mp4 palavras_orig.json --prompt "<nomes e marcas citados>"
```

Use no `--prompt` os nomes próprios que aparecem (marca, produto, "Claude", nome da pessoa). Ele escolhe `large-v3` com 12 GB+ de RAM, senão `medium`, e alinha os tempos ao áudio sozinho.

Leia a transcrição inteira. Entenda **o assunto, a promessa e o CTA** do vídeo: é isso que guia os gráficos.

## 3. Achar e cortar os erros

```bash
python3 "$EM/scripts/find_cuts.py" original.mp4 palavras_orig.json cortes.json
```

Sugere: repetições ("ele faz. e faz."), começos falsos ("que você… Quer editar"), palavras truncadas ("coloca-las"), muletas ("ãh", "hum"), pausas longas e silêncio no começo/fim. Os cortes já caem nas pausas reais do áudio.

Revise a lista **lendo a transcrição em volta de cada corte**:
- Mantenha cortes que tiram algo dito duas vezes, um erro ou um silêncio.
- Descarte um corte que tiraria sentido da frase (anote o índice para `--skip`).
- Os marcados `[CONFIRMAR]` são palavras de baixa confiança: só corte se a palavra estiver claramente errada ou sem sentido na frase.
- Procure você também o que o script não pega: frase inteira repetida com outras palavras, "quer dizer, …", correções do tipo "na verdade, …". Acrescente esses cortes em `cortes.json` (`start`/`end` em segundos, nas pausas).

```bash
python3 "$EM/scripts/apply_cuts.py" original.mp4 cortes.json cortado.mp4 [--skip 2,5]
```

**Confira os cortes (obrigatório):** transcreva `cortado.mp4` e leia a fala de novo.

```bash
python3 "$EM/scripts/transcribe.py" cortado.mp4 palavras.json --prompt "<mesmos nomes>"
```

Se alguma emenda soar errada na transcrição (palavra comida, "Aumenta" no lugar de "Comenta", um pedaço sobrando), ajuste aquele corte em `cortes.json` em ±0,1–0,3 s olhando a energia do áudio e refaça. Só siga quando a fala sair limpa do começo ao fim.

## 4. Aumentar a resolução (só se a menor dimensão for < 1080)

```bash
mkdir -p q_lr && ffmpeg -v error -i cortado.mp4 q_lr/%04d.png
python3 "$EM/scripts/upscale.py" ~/.editamax/models/esrgan-medium/models/x3 q_lr q_hr     # x2 se o vídeo for 540–720 px
ffmpeg -v error -y -framerate <fps> -i q_hr/%04d.png -i cortado.mp4 -map 0:v -map 1:a -c:v libx264 -crf 15 -preset slow -g <fps> -pix_fmt yuv420p -c:a copy cortado_hd.mp4
```

Leva ~1,5–2 s por quadro no processador (30 s de vídeo ≈ 20–30 min). Rode em segundo plano e monte o plano enquanto isso. Quando o vídeo já tiver 1080 px ou mais, pule esta etapa. Use `cortado_hd.mp4` no plano quando existir.

## 5. Planejar a edição

Escreva `plano.json` seguindo `references/plan.md` (formato, tipos de cena e um exemplo completo). Tempos podem ser `"w12"` (início da palavra 12 de `palavras.json`), `"w12e"` (fim) ou `"w12+0.2"`.

Regras de um Reels que segura a pessoa:
- **0–3 s = gancho** (`title`): a promessa do vídeo em texto já visível no primeiro quadro, com uma palavra herói gigante na palavra-chave falada.
- **Uma cena a cada 3–6 s** cobrindo os blocos de conteúdo: `steps` quando a pessoa lista um passo a passo, `checklist` quando lista benefícios/recursos, `chat` quando descreve pedir algo a uma IA/app, `slam` para uma palavra de virada ("Pronto!", "Resultado:"). Entre cenas, as legendas automáticas falam.
- **Final = `cta`** quando a pessoa pede comentário (use a palavra-chave que ela pede). Se o CTA for outro (seguir, link na bio), use `slam` com o texto do CTA.
- `emphasis`: 3–6 palavras-chave da fala que ficam na cor de destaque (e ganham zoom).
- Textos curtos: até ~22 caracteres por item. Escreva o que é dito, não invente promessas.
- Cor de destaque: a cor da marca que aparece no vídeo (logo, roupa, cenário); sem marca visível, `#FF2D6F`.
- `fix_words` corrige nomes que o Whisper erra sempre (ex.: `"Cloud": "Claude"`).

## 6. Montar, checar e olhar

```bash
python3 "$EM/scripts/build.py" plano.json projeto
cd projeto && hyperframes check --json > ../check.json; cd ..
```

Corrija todo `error` do check (o JSON traz a dica). Avisos `outside_safe_zone` só do TikTok e `line_unread` curtos são aceitáveis em Reels.

Olhe os quadros antes de renderizar:

```bash
cd projeto && hyperframes snapshot --at <um tempo por cena + 2 legendas> --no-end && cd ..
```

Abra as imagens geradas e confira: texto nunca em cima do rosto, nada cortado na borda, palavras das legendas separadas, cenas na hora certa. Ajuste o plano e remonte se precisar.

## 7. Renderizar e entregar

```bash
cd projeto && hyperframes render -o "../<nome>_editado.mp4" --fps 30 && cd ..
ffmpeg -v info -i "<nome>_editado.mp4" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:"
```

Volume integrado entre −18 e −13 LUFS. Entregue o MP4 (caminho completo) e um resumo em 4–6 linhas:
- o que foi cortado (cite as frases repetidas/erradas e quantos segundos saíram);
- se a resolução foi aumentada;
- as cenas criadas;
- **o que a pessoa deve conferir**: palavras que você interpretou (ex.: corrigiu "coloca elas" para "coloca legendas") e que o áudio foi medido, não ouvido.

Sugira pôr a música no próprio app (áudio em alta ajuda o alcance) e ofereça ajustes: cor, tamanho da legenda, outro gancho, mais/menos zoom. Para ajustar, mude o `plano.json`, remonte e renderize de novo (~3 min).

## Se der problema

| Sintoma | Causa e saída |
|---|---|
| Download do Whisper falha | A rede bloqueia `openaipublic.azureedge.net`; libere esse endereço ou rode no computador da pessoa |
| `hyperframes render` falha por navegador | `hyperframes browser ensure` e tente de novo |
| Upscale sem memória | Já roda em blocos; feche outros programas ou pule o upscale |
| Cena aparece em branco | Rode `hyperframes check`; quase sempre é um tempo `wN` apontando para a palavra errada |
| Legenda em cima de um card | Uma cena terminou depois da próxima fala: ajuste `end` da cena |
