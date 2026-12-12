# Manual do Vexperyon

## Estado atual
Prova do laboratório de testes na nuvem (emulador + toques + capturas). A ponte está parada e não foi publicada no Cloudflare; os segredos dela não são necessários.

## Onde ficam as chaves
Nos *Secrets* do Actions deste repositório: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `VEXPERYON_SENHA`. Os valores nunca entram no código.

## Últimas movimentações
| Data | O que mudou | Onde |
|---|---|---|
| 2026-12-11 | Laboratório pós-renomeação: roteiro espera "Bem-vindo ao Vlop Clean" (novo `roteiros/vlop-clean.json`); matriz nova (repos renomeados, sem voxix/v-space encerrados, com brazzuca e 15-browser) vai no patch de workflow do PR, porque o app do GitHub da Muse não escreve em `.github/workflows` | `laboratorio/`, workflow |
| 2026-11-29 | Apps próprios: Android e Windows abrem o painel, atualizam por dentro e entregam o PDF. Versões saem como releases `1.N` e aparecem no Painel Dev e no Vindex | `android/`, `desktop/`, `.github/workflows/app.yml` |
| 2026-11-29 | O laboratório aceita testar um app só (entrada `app`, usada pelo botão Testar do painel), sem cancelar o teste dos outros | workflow |
| 2026-11-28 | O laboratório testa os 9 apps Android. Vindex tem roteiro próprio; os outros usam a exploração segura (apresentação, e-mail falso sem enviar, botão Voltar) | `laboratorio/testar.py`, `laboratorio/roteiros/`, workflow |
| 2026-11-28 | Painel com login e histórico real: o código mora no `vetorial-servidor` (`servidor/src/vexperyon/painel.js`), no endereço `/vexperyon` do servidor. Aqui fica só o montador da demonstração. | `painel/montar.mjs` |
| 2026-11-28 | Resultados privados: vão para o servidor da Vetorial; fim dos anexos e do ramo `resultados` | `laboratorio/enviar.py`, workflow |
| 2026-11-27 | Ponte de teste com login, comando único e publicação manual | `ponte/`, `.github/workflows/ponte.yml` |
| 2026-11-27 | Mudança de caminho: laboratório de testes com emulador no GitHub Actions | `laboratorio/`, `.github/workflows/laboratorio.yml` |
