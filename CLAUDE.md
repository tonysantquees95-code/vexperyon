# Vexperyon — notas para quem mexe no código
- `laboratorio/`: testes dos apps num Android virtual (GitHub Actions). `android/` e `desktop/`: os apps, que abrem o painel do servidor.
- O visual do painel mora no `vetorial-servidor` (`servidor/src/vexperyon/painel.js`).
- A ponte nativa (atualização e PDF) só vale para o endereço do servidor: não abra outro endereço dentro do app.
- Repositório público: nunca coloque chave, token ou senha no código.
- `teste/seguranca.test.mjs` é o mesmo em todos os apps da suíte e roda antes de cada versão.
- Mudança importante: uma linha no topo da tabela do `MANUAL.md`.
