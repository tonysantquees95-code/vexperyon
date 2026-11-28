#!/usr/bin/env python3
"""Vexperyon · laboratório: segue um roteiro num emulador, tocando e capturando telas."""
import json, re, subprocess, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path

roteiro = json.loads(Path(sys.argv[1]).read_text())
saida = Path(sys.argv[2]); saida.mkdir(parents=True, exist_ok=True)
passos = []

def adb(*a, **k):
    return subprocess.run(["adb", *a], capture_output=True, timeout=90, **k).stdout

def arvore():
    adb("shell", "rm", "-f", "/sdcard/tela.xml")
    adb("shell", "uiautomator", "dump", "/sdcard/tela.xml")
    try: return ET.fromstring(adb("exec-out", "cat", "/sdcard/tela.xml"))
    except ET.ParseError: return None

def nos():
    r = arvore()
    return [] if r is None else list(r.iter("node"))

def centro(n):
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
    return (x1 + x2) // 2, (y1 + y2) // 2

def procurar(texto, espera=40, classe=None):
    fim = time.time() + espera
    while True:
        lista = nos()
        # o emulador às vezes abre "não está respondendo" de um app do sistema
        if any("isn't responding" in n.get("text", "") for n in lista):
            for n in lista:
                if n.get("text") == "Wait": adb("shell", "input", "tap", *map(str, centro(n)))
        for n in lista:
            if classe and classe in n.get("class", ""): return n
            if texto and texto.lower() in (n.get("text", "") + " " + n.get("content-desc", "")).lower(): return n
        if time.time() > fim: return None
        time.sleep(2)

def foto(nome):
    (saida / f"{nome}.png").write_bytes(adb("exec-out", "screencap", "-p"))
    textos = [f'{n.get("class","").split(".")[-1]} | {n.get("text") or n.get("content-desc")} | {n.get("bounds")} | ativo={n.get("enabled")}'
              for n in nos() if n.get("text") or n.get("content-desc")]
    (saida / f"{nome}.txt").write_text("\n".join(textos) + "\n")

pacote = roteiro["pacote"]
adb("logcat", "-c")
adb("shell", "monkey", "-p", pacote, "-c", "android.intent.category.LAUNCHER", "1")
parou = False
for i, p in enumerate(roteiro["passos"], 1):
    reg = {"n": i, "passo": p["nome"], "resultado": "não testado"}
    passos.append(reg)
    if parou: continue
    inicio = time.time(); ok = True
    if p["acao"] == "esperar":
        ok = procurar(p["texto"], 90) is not None
    elif p["acao"] in ("tocar", "digitar"):
        alvo = procurar(p.get("texto"), classe=p.get("classe"))
        ok = alvo is not None
        if ok:
            adb("shell", "input", "tap", *map(str, centro(alvo)))
            if p["acao"] == "digitar":
                time.sleep(1.5); adb("shell", "input", "text", p["valor"])
    time.sleep(p.get("pausa", 3))
    reg["resultado"] = "passou" if ok else "falhou"
    reg["segundos"] = round(time.time() - inicio, 1)
    foto(f"{i:02d}")
    if not ok and not p.get("opcional"): parou = True

queda = adb("logcat", "-d", "-b", "crash").decode(errors="replace")
(saida / "quedas.txt").write_text(queda[-20000:])
vivo = bool(adb("shell", "pidof", pacote).strip())
(saida / "resultado.json").write_text(json.dumps({"passos": passos, "app_aberto_no_fim": vivo, "houve_queda": pacote in queda}, ensure_ascii=False, indent=2))
print(json.dumps(passos, ensure_ascii=False, indent=2))
sys.exit(1 if any(p["resultado"] == "falhou" for p in passos) else 0)
