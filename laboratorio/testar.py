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

def rotulo(n):
    return (n.get("text") or n.get("content-desc") or "").strip().rstrip("›").strip().lower()

def escolher(lista, texto, classe=None):
    if classe: return next((n for n in lista if classe in n.get("class", "")), None)
    t = texto.lower()
    # 1º botão com o nome exato; 2º qualquer item com o nome exato; 3º texto que COMEÇA assim.
    # Nunca "contém": uma frase de ajuda que cita o botão não é o botão.
    for regra in (lambda n: rotulo(n) == t and "Button" in n.get("class", ""),
                  lambda n: rotulo(n) == t,
                  lambda n: rotulo(n).startswith(t)):
        achado = next((n for n in lista if regra(n)), None)
        if achado is not None: return achado
    return None

def efeito(p, espera=30):
    """Só passa se a tela mostrar o efeito esperado do passo."""
    fim = time.time() + espera
    while True:
        lista = nos()
        tudo = "\n".join((n.get("text", "") + " " + n.get("content-desc", "")) for n in lista).lower()
        certo = bool(lista)
        if "aparece" in p: certo = certo and p["aparece"].lower() in tudo
        if "some" in p: certo = certo and p["some"].lower() not in tudo
        if "ativa" in p:
            alvo = escolher(lista, p["ativa"])
            certo = certo and alvo is not None and alvo.get("enabled") == "true"
        if certo: return True
        if time.time() > fim: return False
        time.sleep(2)

def procurar(texto, espera=40, classe=None):
    fim = time.time() + espera
    while True:
        lista = nos()
        # o emulador às vezes abre "não está respondendo" de um app do sistema
        if any("isn't responding" in n.get("text", "") for n in lista):
            for n in lista:
                if n.get("text") == "Wait": adb("shell", "input", "tap", *map(str, centro(n)))
        achado = escolher(lista, texto, classe)
        if achado is not None: return achado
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
    if ok and not any(k in p for k in ("aparece", "some", "ativa")) and p["acao"] != "esperar":
        ok = False; reg["motivo"] = "passo sem conferência de efeito"
    elif ok and p["acao"] != "esperar" and not efeito(p):
        ok = False; reg["motivo"] = "tocou, mas o efeito esperado não apareceu"
    elif not ok: reg["motivo"] = "elemento não encontrado"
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
