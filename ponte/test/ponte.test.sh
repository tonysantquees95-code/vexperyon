#!/usr/bin/env bash
# Teste de ponta a ponta no wrangler dev: bloqueios e o login completo.
set -u
cd "$(dirname "$0")/.."
SENHA="senha-somente-de-teste-local-123456"
dir=$(mktemp -d); B=http://localhost:8799; CB=https://claude.ai/api/mcp/auth_callback; falhas=0
npx wrangler dev --port 8799 --var VEXPERYON_SENHA:$SENHA --persist-to "$dir/estado" >"$dir/dev.log" 2>&1 & PID=$!
trap 'kill $PID 2>/dev/null; wait $PID 2>/dev/null' EXIT
for i in $(seq 60); do curl -s -o /dev/null $B/ && break; sleep 1; done
t(){ if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FALHA $1 (esperado $2, veio $3)"; falhas=1; fi; }
cod(){ curl -s -o /dev/null -w '%{http_code}' "$@"; }
rpc='{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
t "sem token é barrado" 401 "$(cod -X POST $B/mcp -d "$rpc")"
t "token falso é barrado" 401 "$(cod -X POST $B/mcp -H 'Authorization: Bearer falso' -d "$rpc")"
reg(){ curl -s "$@" -X POST $B/oauth/register -H 'Content-Type: application/json'; }
meta(){ printf '{"client_name":"t","redirect_uris":["%s"],"token_endpoint_auth_method":"none"}' "$1"; }
t "registro de outro destino é barrado" 403 "$(reg -o /dev/null -w '%{http_code}' -d "$(meta https://exemplo.invalid/cb)")"
ID=$(reg -d "$(meta $CB)" | jq -r .client_id)
VER=$(openssl rand -hex 32); DES=$(printf %s "$VER" | openssl dgst -sha256 -binary | basenc --base64url | tr -d '=')
URL="$B/authorize?response_type=code&client_id=$ID&redirect_uri=$CB&state=abc&scope=teste&code_challenge=$DES&code_challenge_method=S256&resource=$B/mcp"
curl -s -D "$dir/h" -o "$dir/p" "$URL"
H=$(grep -o 'name="handle" value="[^"]*"' "$dir/p" | sed 's/.*value="//;s/"$//')
CK=$(grep -i '^set-cookie:' "$dir/h" | sed 's/^[^:]*: //;s/;.*//' | tr -d '\r')
envia(){ curl -s -D "$dir/r" -o /dev/null -w '%{http_code}' -X POST $B/authorize -H "Cookie: $CK" -H "Origin: $B" --data-urlencode "handle=$H" -d decisao=sim --data-urlencode "senha=$1"; }
t "senha errada é barrada" 401 "$(envia errada)"
t "senha certa autoriza" 302 "$(envia $SENHA)"
CODE=$(grep -i '^location:' "$dir/r" | grep -o 'code=[^&]*' | cut -d= -f2 | tr -d '\r' | sed 's/%3A/:/g')
TOKEN=$(curl -s -X POST $B/oauth/token -d grant_type=authorization_code -d "code=$CODE" -d "client_id=$ID" -d "redirect_uri=$CB" -d "code_verifier=$VER" -d "resource=$B/mcp" | jq -r .access_token)
chama(){ curl -s -X POST $B/mcp -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -d "$1"; }
t "início da conexão" vexperyon-ponte "$(chama '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18"}}' | jq -r .result.serverInfo.name)"
t "existe só um comando" voce_esta_ai "$(chama "$rpc" | jq -r '[.result.tools[].name]|join(",")')"
t "comando responde" "Estou aqui" "$(chama '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"voce_esta_ai"}}' | jq -r '.result.content[0].text' | cut -c1-10)"
ult=""; for i in $(seq 8); do ult=$(envia errada); done
t "excesso de tentativas é limitado" 429 "$ult"
exit $falhas
