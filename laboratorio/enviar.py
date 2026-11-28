#!/usr/bin/env python3
"""Vexperyon · envia o resultado da rodada para o servidor da Vetorial (privado). Nada vai para o GitHub."""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

SERVIDOR = "https://venus-servidor.tonysantquees95.workers.dev"
NOME = re.compile(r"^(\d{2}\.(png|txt)|resultado\.json|quedas\.txt|versao\.txt)$")

def pedir(url, token, corpo=None):
    r = urllib.request.Request(url, data=corpo, method="GET" if corpo is None else "POST",
        headers={"authorization": f"Bearer {token}", "content-type": "application/octet-stream", "user-agent": "vexperyon-laboratorio"})
    with urllib.request.urlopen(r, timeout=60) as resposta:
        return json.load(resposta)

def identidade():
    # o token do GitHub vale poucos minutos: pede um novo a cada envio
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=vexperyon-resultados"
    return pedir(url, os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"])["value"]

def enviar(consulta, corpo):
    for tentativa in range(3):
        try:
            return pedir(f"{SERVIDOR}/vexperyon/envio?{urllib.parse.urlencode(consulta)}", identidade(), corpo)
        except urllib.error.URLError as erro:
            codigo = getattr(erro, "code", 0)
            if tentativa == 2 or 400 <= codigo < 500: sys.exit(f"Envio recusado ou sem resposta ({codigo or 'rede'})")
            time.sleep(5)

pasta, app, situacao = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
# vários apps na mesma execução: cada um precisa do seu número de rodada
base = {"rodada": int(os.environ["GITHUB_RUN_ID"]) * 100 + int(os.environ.get("INDICE", "0")), "app": app}
arquivos = sorted(p for p in pasta.iterdir() if p.is_file() and NOME.match(p.name))
for p in arquivos:
    enviar({**base, "arquivo": p.name}, p.read_bytes() or b"\n")
if arquivos:
    enviar({**base, "fim": "success" if situacao == "success" else "failure"}, b"")
print(f"{len(arquivos)} arquivos guardados no servidor.")
