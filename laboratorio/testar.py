#!/usr/bin/env python3
"""Vexperyon · laboratório: segue um roteiro num emulador, tocando e capturando telas."""
import json, os, re, subprocess, sys, time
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

# Exploração: para apps sem roteiro próprio. Só toca em botões desta lista (nada de entrar, criar conta, comprar,
# apagar ou conceder permissão) e digita um e-mail falso sem enviar.
SEGUROS = ["não permitir", "don't allow", "agora não", "depois", "pular", "li e aceito", "li e concordo", "aceitar e continuar",
           "aceito os termos", "velox gaming", "próximo", "continuar", "avançar", "começar", "entendi", "ok, entendi", "fechar"]
EMAIL_FALSO = "teste@exemplo.invalid"

def primeiro_pacote():
    linhas = adb("shell", "pm", "list", "packages", "-3").decode(errors="replace").split()
    instalados = [l.split(":", 1)[1] for l in linhas if l.startswith("package:")]
    return next((p for p in instalados if "vetorial" in p or "venus" in p or "sextafeira" in p), instalados[0] if instalados else "")

def textos_da_tela(lista):
    return "|".join(f'{rotulo(n)}{n.get("checked")}{n.get("enabled")}' for n in lista if rotulo(n))

def explorar():
    global parou
    def anotar(nome, ok, motivo=None):
        reg = {"n": len(passos) + 1, "passo": nome, "resultado": "passou" if ok else "falhou"}
        if motivo: reg["motivo"] = motivo
        passos.append(reg); foto(f'{reg["n"]:02d}')
    prazo = time.time() + 600  # nunca passa de 10 minutos por app
    # espera até 90 s o app mostrar algum texto (abertura lenta no emulador não é falha)
    time.sleep(10)
    lista = nos()
    while not any(rotulo(n) for n in lista) and time.time() < prazo - 510:
        time.sleep(5); lista = nos()
    anotar("Abrir o app", any(rotulo(n) for n in lista), None if any(rotulo(n) for n in lista) else "a tela não mostrou nenhum texto")
    tocados = {}
    avisos = 0; paciencia = 2
    while len(passos) < 18 and time.time() < prazo:
        lista = nos()
        if any("isn't responding" in n.get("text", "") for n in lista):
            alvo = escolher(lista, "wait")
            if alvo is not None and avisos < 3:
                avisos += 1; adb("shell", "input", "tap", *map(str, centro(alvo))); time.sleep(5); continue
            anotar("O app continua respondendo", False, "o Android avisou que um app não está respondendo"); break
        campo = next((n for n in lista if "EditText" in n.get("class", "")), None)
        if campo is not None:
            adb("shell", "input", "tap", *map(str, centro(campo))); time.sleep(1.5)
            adb("shell", "input", "text", EMAIL_FALSO); time.sleep(3)
            # campo com limite de letras (ex.: nome de até 12) corta o texto: basta o começo aparecer
            achou = any(EMAIL_FALSO[:10] in (n.get("text", "") + n.get("content-desc", "")) for n in nos())
            anotar("Digitar um e-mail falso no primeiro campo, sem enviar", achou, None if achou else "o texto não apareceu no campo")
            break
        antes = textos_da_tela(lista)
        escolha = None
        for texto in SEGUROS:
            alvo = next((n for n in lista if (rotulo(n) == texto or (texto.startswith("li e") and rotulo(n).startswith(texto))) and n.get("enabled") == "true"), None)
            if alvo is not None and tocados.get((texto, antes), 0) == 0: escolha = (texto, alvo); break
        if escolha is None:
            if paciencia: paciencia -= 1; time.sleep(10); continue
            break
        tocados[(escolha[0], antes)] = 1
        adb("shell", "input", "tap", *map(str, centro(escolha[1]))); time.sleep(5)
        mudou = textos_da_tela(nos()) != antes
        anotar(f'Tocar em "{escolha[0]}"', mudou, None if mudou else "tocou e a tela não mudou")
    # Voltar do Android não pode derrubar o app com erro
    adb("shell", "input", "keyevent", "4"); time.sleep(4)
    anotar("Botão Voltar do Android", True)

pacote = roteiro.get("pacote") or primeiro_pacote()
adb("logcat", "-c")
adb("shell", "monkey", "-p", pacote, "-c", "android.intent.category.LAUNCHER", "1")
parou = False
if roteiro.get("explorar"): explorar()
for i, p in enumerate(roteiro.get("passos", []), 1) if not roteiro.get("explorar") else []:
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
    if not ok:
        # diz só o motivo provável (nunca o conteúdo do registro do aparelho)
        if not adb("shell", "pidof", pacote).strip():
            registro = adb("logcat", "-d", "-b", "main,system,events").decode(errors="replace")
            linhas = [l.lower() for l in registro.splitlines() if pacote in l]
            causas = {"falta de memória no emulador": ("lowmemorykiller", "lmk"), "app sem resposta (ANR)": ("anr in",),
                      "o processo caiu": ("has died", "am_crash", "fatal signal"), "o sistema encerrou o app": ("force stop", "am_kill", "killing")}
            causa = next((c for c, sinais in causas.items() if any(x in l for l in linhas for x in sinais)), "causa não identificada")
            reg["motivo"] += f" [o app não estava mais aberto: {causa}]"
            # só o motivo que o próprio Android dá ao encerrar o processo (texto do sistema, sem dados da tela)
            razoes = [m.group(1).strip()[:90] for l in registro.splitlines() if pacote in l
                      for m in [re.search(r"am_(?:kill|proc_died|crash|anr)\s*:\s*\[(.*)\]", l), re.search(r"(?:Killing \d+:\S+ \(adj -?\d+\): |Force stopping \S+ [^:]*: )(.*)$", l)] if m]
            for r in razoes[-6:]: print("ENCERRAMENTO " + r)
        else:
            reg["motivo"] += " [o app continuava aberto]"
    reg["resultado"] = "passou" if ok else "falhou"
    reg["segundos"] = round(time.time() - inicio, 1)
    foto(f"{i:02d}")
    if not ok and not p.get("opcional"): parou = True

# Falha conhecida do emulador: o serviço de fontes do Google reinicia e o Android fecha junto quem o usa.
# Só nesse caso o teste recomeça do zero, uma única vez.
if any(p["resultado"] == "falhou" for p in passos) and not os.environ.get("REPETIDO") \
        and "depends on provider com.google.android.gms" in adb("logcat", "-d", "-b", "main,system,events").decode(errors="replace"):
    print("REPETINDO: o serviço do Google do emulador reiniciou e fechou o app", flush=True)
    time.sleep(60); adb("shell", "pm", "clear", pacote); adb("logcat", "-b", "all", "-c")
    for velho in saida.glob("[0-9][0-9].*"): velho.unlink()
    adb("shell", "monkey", "-p", pacote, "-c", "android.intent.category.LAUNCHER", "1")
    os.environ["REPETIDO"] = "1"; sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, "-I", *sys.argv])

queda = adb("logcat", "-d", "-b", "crash").decode(errors="replace")
(saida / "quedas.txt").write_text(queda[-20000:])
vivo = bool(adb("shell", "pidof", pacote).strip())
(saida / "resultado.json").write_text(json.dumps({"passos": passos, "app_aberto_no_fim": vivo, "houve_queda": pacote in queda}, ensure_ascii=False, indent=2))
print(json.dumps(passos, ensure_ascii=False, indent=2))
for p in passos:
    if p["resultado"] == "falhou":
        # anotação pública só com passo e motivo genérico (nunca conteúdo de tela)
        print(f"::error::passo {p['n']} falhou: {p['passo']} — {p.get('motivo', 'sem motivo registrado')}")
print(f"RESUMO pacote={pacote} telas={len(passos)} falhas={sum(p['resultado'] == 'falhou' for p in passos)} queda={'sim' if pacote in queda else 'nao'} aberto_no_fim={'sim' if vivo else 'nao'}")
sys.exit(1 if pacote in queda or any(p["resultado"] == "falhou" for p in passos) else 0)
