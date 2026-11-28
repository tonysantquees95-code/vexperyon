#!/usr/bin/env python3
"""Monta a prévia do painel: python3 -I painel/montar.py <pasta com 01.jpg…, resultado.json e versao.txt> saida.html"""
import base64, json, sys
from pathlib import Path
aqui, pasta, saida = Path(__file__).parent, Path(sys.argv[1]), Path(sys.argv[2])
dados = json.loads((pasta / "resultado.json").read_text())
dados["versao"] = (pasta / "versao.txt").read_text().strip()
fotos = ["data:image/jpeg;base64," + base64.b64encode((pasta / f"{p['n']:02d}.jpg").read_bytes()).decode() for p in dados["passos"]]
html = (aqui / "modelo.html").read_text().replace("__FOTOS__", json.dumps(fotos)).replace("__DADOS__", json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c"))
saida.write_text(html)
