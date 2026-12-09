"""Efeitos sonoros CC0 do Freesound (API). Só baixa licença Creative Commons 0 e pula sons com cara de videogame.

A chave da API fica salva no ambiente (rede segura): o proxy injeta o cabeçalho sozinho, não coloque chave aqui.
Downloads vêm de cdn.freesound.org (já liberado no ambiente).

uso: python3 freesound_get.py <pasta> <categoria> "<busca em inglês>" [quantos=5] [duração_máx_s=8]

Buscas que funcionam bem:
  socos: "punch hit body"  · impacto: "cinematic impact boom"  · whoosh: "whoosh swoosh fast"
  torcida: "crowd cheer"   · sino de luta: "boxing ring bell"  · gongo: "gong hit"   · tambor: "big drum hit"
"""
import json, os, re, sys, urllib.parse, urllib.request

if len(sys.argv) < 4:
    print(__doc__); sys.exit(1)
dest, cat, q = sys.argv[1], sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 5
dmax = float(sys.argv[5]) if len(sys.argv) > 5 else 8
params = {"query": q, "filter": f'license:"Creative Commons 0" duration:[0.1 TO {dmax}]', "sort": "rating_desc",
          "fields": "id,name,duration,username,previews,avg_rating,num_downloads", "page_size": str(n * 3)}
res = json.load(urllib.request.urlopen("https://freesound.org/apiv2/search/text/?" + urllib.parse.urlencode(params),
                                       timeout=30))["results"]
os.makedirs(os.path.join(dest, cat), exist_ok=True)
got = 0
for r in res:
    if re.search(r"videogame|video game|8.?bit|retro|chiptune|arcade", r["name"], re.I):
        continue
    nm = re.sub(r"[^A-Za-z0-9]+", "_", r["name"])[:50].strip("_")
    out = os.path.join(dest, cat, f"{r['id']}_{nm}.mp3")
    urllib.request.urlretrieve(r["previews"]["preview-hq-mp3"], out)
    print(f"{cat:10s} {r['duration']:5.1f}s ★{r.get('avg_rating', 0):.1f} ↓{r.get('num_downloads', 0):6d}  {r['name'][:60]}  -> {out}")
    got += 1
    if got >= n:
        break
if not got:
    print(f"nada CC0 para '{q}' — tente outras palavras em inglês")
