# Vexperyon · Ponte para o seu celular

[![GitHub stars](https://img.shields.io/github/stars/tonysantquees95-code/vexperyon?style=social)](https://github.com/tonysantquees95-code/vexperyon/stargazers)

⭐ **Curtiu? Deixe uma estrela!** Sou o Toni, desenvolvedor vibecode solo da Vetorial Tech — cada estrela ajuda a divulgar meu trabalho e meus projetos. Obrigado!

⭐ **Liked it? Leave a star!** I'm Toni, a solo vibecode developer behind Vetorial Tech — every star helps spread the word about my work and projects. Thank you!

## English

Vetorial Tech internal tool, in connection-testing phase.

Ferramenta interna da Vetorial Tech, em **fase de prova de conexão**.

## Laboratório de testes (caminho atual)
`laboratorio/`: um Android virtual no GitHub Actions segue um roteiro, toca, digita e captura telas. O resultado vai para o servidor da Vetorial (só o administrador lê; 3 rodadas por app). O repositório é público: o log mostra só os nomes dos passos. **Ainda só dados falsos.**

A ponte abaixo está parada e nunca foi publicada.

## O que existe hoje
`ponte/`: um Worker com login (OAuth) e um único comando, `voce_esta_ai`. **Não há acesso a nenhum celular.**

## Publicar o teste
1. Em *Settings → Secrets and variables → Actions*, cadastre `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` e `VEXPERYON_SENHA` (aleatória, 20+ caracteres).
2. Em *Actions → Publicar ponte de teste*, toque em *Run workflow*.
3. No painel do Cloudflare, abra o Worker `vexperyon-ponte` e copie o endereço. No Claude, adicione o conector usando esse endereço com `/mcp` no final.

Nunca grave no repositório o endereço da ponte, tokens ou senhas.

## Proteções do teste
- Só o endereço de retorno do Claude pode se registrar e autorizar.
- Autorização pede a senha, com limite de tentativas.
- Logs de observabilidade desligados.

## Testes
`cd ponte && npm ci && npm test` (usa `wrangler dev`, só local).

## Para desligar
Exclua o Worker `vexperyon-ponte` e o KV `vexperyon-ponte-oauth` no painel do Cloudflare.
