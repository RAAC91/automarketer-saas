# plano.json

```jsonc
{
  "video": "cortado_hd.mp4",          // vídeo já cortado (e com upscale, se houve)
  "words": "palavras.json",           // transcrição DESSE vídeo (transcribe.py)
  "accent": "#FF2D6F",                // cor de destaque (marca)
  "accent2": "#7A5CFF",               // cor secundária (ícone de vídeo, brilho de fundo)
  "font": "Montserrat",               // Montserrat, Archivo Black, Oswald, Poppins, Inter…
  "fix_words": { "Cloud": "Claude" }, // nomes que o whisper erra
  "emphasis": ["surpreender", "simples", "horas"],
  "caption_words": 3,                 // palavras por legenda (2–3 energia alta, 4 conversa)
  "text_y": 880,                      // altura da faixa de texto: 880 = peito (rosto no alto);
                                      // selfie com o rosto baixo: ~340 (acima da cabeça)
  "face_y": "29%",                    // altura do rosto, ponto dos zooms (selfie: ~"52%")
  "burns": [8.27, 33.07],             // flash queimado (luz quente cruzando a tela) + whoosh nesses tempos
  "caption_style": "hormozi",         // hormozi (padrão recomendado): frase inteira com pop curto, palavra falada
                                      //   em amarelo +8%; karaoke: palavras acendem; dynamic: cada palavra "soca"
  "caption_accent": "#FFE047",        // cor da palavra falada no estilo hormozi
  "caption_size": 80,                 // tamanho fixo da legenda (hormozi); encolhe só se a palavra não couber
  "scenes": [ … ]
}
```

Tempos: número em segundos, `"w12"` (início da palavra 12), `"w12e"` (fim), `"w12+0.2"`, `"w12-0.1"`.
Cenas não podem se sobrepor. Durante uma cena não aparece legenda: a cena é o texto daquele trecho.

## Tipos de cena

**title** — gancho, no início.
```json
{ "type": "title", "start": 0, "end": "w11-0.05",
  "lines": [
    { "text": "O Claude agora pode", "size": 54 },
    { "text": "editar seus vídeos", "size": 56, "words_at": ["w4", "w5", "w6"] },
    { "text": "sozinho", "hero": true, "at": "w8" } ] }
```
Linhas sem `words_at` já estão na tela no quadro 0 (é a capa do Reels). `hero` = palavra gigante na cor de destaque, com flash e impacto.

**steps** — passo a passo numerado (até 4 itens).
```json
{ "type": "steps", "start": "w11-0.05", "end": "w22-0.06",
  "items": [ { "text": "Carrega o EditaMax", "at": "w11" }, { "text": "Manda seu vídeo", "at": "w14" } ] }
```

**checklist** — benefícios ticados (até 4 itens).
```json
{ "type": "checklist", "start": "w53-0.1", "end": "w66-0.1",
  "items": [ { "text": "Corta as pausas", "at": "w53" }, { "text": "Cria animações", "at": "w56" } ] }
```

**chat** — a pessoa vira janelinha e um chat mostra arquivos anexados + pedido digitado.
```json
{ "type": "chat", "start": "w30-0.15", "end": "w45e+0.45",
  "title": "Você só faz isso:", "title_accent": "isso",
  "files": [ { "name": "EditaMax.md", "label": "Arquivo", "at": "w34" },
             { "name": "meu-video.mp4", "label": "Vídeo", "at": "w40" } ],
  "prompt": "Edita esse vídeo pra mim", "type_from": "w42", "type_to": "w45-0.05", "send_at": "w45" }
```
Precisa de pelo menos ~3 s. Arquivos `.mp4/.mov` ganham ícone de vídeo.

**slam** — uma palavra batendo na tela.
```json
{ "type": "slam", "start": "w46-0.15", "end": "w47-0.02", "text": "Pronto!", "at": "w46" }
```

**cta** — final com caixa de comentário digitando a palavra-chave.
```json
{ "type": "cta", "start": "w76-0.1", "at": "w76", "headline": "Comenta", "keyword": "EDITAR",
  "type_at": "w77", "send_at": "w81", "sub": "e receba o EditaMax pronto", "sub_accent": "EditaMax",
  "sub_at": "w83", "avatar": "EM" }
```
Vai até o fim do vídeo se não tiver `end`.

**lower** — cartão de nome de quem fala (some a legenda durante ele).
```json
{ "type": "lower", "start": "w11-0.05", "end": 12.6, "name": "Vereador Anu", "role": "Jerônimo Monteiro – ES" }
```

**endcard** — cartão final em tela cheia: escurece a imagem, nome grande, linhas de apoio, impacto.
```json
{ "type": "endcard", "start": 48.17, "kicker": "Vereador", "name": "Anu", "lines": ["Jerônimo Monteiro – ES", "Região do Caparaó"] }
```

Com logo (PNG com fundo transparente): fundo claro e a logo revelada como uma pincelada. Logo em fundo preto:
recorte o preto antes (alpha pela luminância) e confira sobre fundo claro.
```json
{ "type": "endcard", "start": 46.97, "logo": "logo/logo.png", "logo_width": 900, "logo_top": 660, "bg": "#F4F7FF" }
```

Logo em motion (camadas do mesmo tamanho, separadas por cor/componente), sobre vidro fosco claro.
Comece o cartão ~0,9 s depois da última palavra, para não cortar a fala. Entradas: wipe-right, wipe-left,
write (escreve da esquerda), slam (impacto + som), drop, fade.
```json
{ "type": "endcard", "start": 47.76, "logo_width": 900, "logo_top": 620, "bg": "rgba(236,242,255,.74)", "blur": 18,
  "layers": [ { "src": "logo/faixa1.png", "in": "wipe-right", "at": 0.25 },
              { "src": "logo/texto.png", "in": "slam", "at": 0.55 } ] }
```

Verifique o nome e o cargo de quem aparece (crachá, site oficial) antes de escrever na tela.

## O que é automático

- Legendas palavra a palavra fora das cenas (cada palavra acende quando é dita; `emphasis` em destaque com zoom).
- Zooms de ritmo (palavra herói, destaques, itens da checklist), janelinha no `chat`, flashes nos impactos.
- Efeitos sonoros: impacto no herói/slam/CTA, pop/clique nos itens, digitação, whoosh nas transições, riser antes do CTA.
- Tudo dentro da área que o Reels não cobre com botões (texto na coluna x 120–888 px, faixa do peito y ≈ 860–1250).

## Exemplo completo

O plano do vídeo de demonstração do EditaMax (30 s) está em `example-plan.json`.
