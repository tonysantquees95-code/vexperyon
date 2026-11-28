#!/usr/bin/env node
// Monta a prévia (demonstração) com as MESMAS partes do painel de verdade, que moram no servidor:
//   node painel/montar.mjs <vetorial-servidor> <pasta com 01.png…, resultado.json e versao.txt> saida.html
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [servidor, pasta, saida] = process.argv.slice(2);
const { CSS, CORPO, CLIENTE } = await import(pathToFileURL(resolve(servidor, "servidor/src/vexperyon/painel.js")));
const ler = (n, c) => readFileSync(resolve(pasta, n), c);
const r = JSON.parse(ler("resultado.json", "utf8"));
const arquivos = { "1/resultado.json": JSON.stringify(r), "1/versao.txt": ler("versao.txt", "utf8") };
const nomes = ["resultado.json", "versao.txt"];
for (const p of r.passos) { const n = String(p.n).padStart(2, "0"); arquivos[`1/${n}.png`] = "data:image/jpeg;base64," + ler(`${n}.jpg`).toString("base64"); nomes.push(`${n}.png`); }
const demo = { lista: { rodadas: [{ id: 1, app: "vindex", situacao: r.passos.every((p) => p.resultado === "passou") ? "success" : "failure", criado: Date.parse("2026-11-28T02:55:00Z"), arquivos: nomes.map((nome) => ({ nome })) }] }, arquivos };
const moldura = String.raw`
#tam{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-bottom:10px}
#tam button,.chip{background:var(--p2);border:1px solid var(--b);border-radius:12px;padding:8px 12px;font-size:13px}
#tam button[aria-pressed=true]{border:2px solid var(--c);background:#0b2830;font-weight:700}
#tam button[aria-pressed=true]::before{content:"✓ "}
#med{text-align:center;color:var(--s);font-size:12px;margin-bottom:10px}
#palco{width:100%;overflow:hidden;position:relative}
#aparelho{position:absolute;top:0;transform-origin:top left;border:1px solid #33415f;border-radius:20px;overflow:hidden;display:flex;flex-direction:column;background:var(--f)}
.barra{flex:none;height:28px;display:flex;align-items:center;justify-content:space-between;padding:0 16px;background:#111;font-size:12px;color:#ccc}
.nav3{height:44px;justify-content:space-around;font-size:16px}
body{padding:12px}`;
writeFileSync(saida, `<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Vexperyon Painel</title>
<style>${CSS}${moldura}</style></head><body>
<div id="tam" role="group" aria-label="Tamanho da tela"></div><div id="med"></div>
<div id="palco"><div id="aparelho">
<div class="barra" id="topo"><span>9:41</span><span>▮▮▮ 82%</span></div>
<div id="app">${CORPO('<span class="demo">Demonstração</span>')}</div>
<div class="barra nav3" id="base"><span>|||</span><span>○</span><span>‹</span></div>
</div></div>
<script>const DEMO=${JSON.stringify(demo).replaceAll("<", "\\u003c")};
${CLIENTE}
const TAM=[["Celular",360,780,1],["Pequeno",320,640,1],["Deitado",780,360,1],["Tablet",800,1180,1],["Tablet deitado",1180,800,1],["Computador",1366,768,0],["Janela mínima",420,600,0]];
let tam=0;
function medir(){const [n,w,alt,android]=TAM[tam];const a=$("#aparelho");
 $("#topo").style.display=$("#base").style.display=android?"flex":"none";
 a.style.width=w+2+"px";a.style.height=alt+2+"px";
 const L=$("#palco").clientWidth,e=Math.min(1,L/(w+2));a.style.transform="scale("+e+")";a.style.left=Math.max(0,(L-(w+2)*e)/2)+"px";$("#palco").style.height=(alt+2)*e+"px";
 $("#med").textContent=w+" × "+alt+(android?" · barras do Android simuladas":" · janela do Windows")+(e<1?" · reduzido para "+Math.round(e*100)+"%":"")}
$("#tam").replaceChildren(...TAM.map((t,i)=>h("button",{"aria-pressed":String(i===0),onclick:()=>{tam=i;[...$("#tam").children].forEach((c,j)=>c.setAttribute("aria-pressed",String(j===i)));medir()}},t[0])));
addEventListener("resize",medir);medir();
</script></body></html>`);
