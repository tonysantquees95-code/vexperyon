// Vexperyon · ponte de TESTE. Só prova que o Claude conecta e faz login.
// Não há nenhum acesso ao celular aqui.
import { OAuthProvider, AuthorizationError } from "@cloudflare/workers-oauth-provider";

const RETORNO_DO_CLAUDE = "https://claude.ai/api/mcp/auth_callback";
const SENHA_MINIMA = 20;
const VERSOES = ["2025-11-25", "2025-06-18", "2025-03-26"];

const json = (corpo, status = 200) => Response.json(corpo, { status, headers: { "Cache-Control": "no-store" } });
const escapar = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const mcp = {
  async fetch(request) {
    if (request.method !== "POST") return new Response(null, { status: 405, headers: { Allow: "POST" } });
    let msg;
    try { msg = await request.json(); } catch { return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "JSON inválido" } }, 400); }
    if (!msg || Array.isArray(msg) || typeof msg.method !== "string")
      return json({ jsonrpc: "2.0", id: null, error: { code: -32600, message: "Pedido inválido" } }, 400);
    if (msg.id === undefined) return new Response(null, { status: 202 });
    const ok = (result) => json({ jsonrpc: "2.0", id: msg.id, result });
    const erro = (code, message) => json({ jsonrpc: "2.0", id: msg.id, error: { code, message } });
    if (msg.method === "initialize") {
      const pedida = msg.params?.protocolVersion;
      return ok({ protocolVersion: VERSOES.includes(pedida) ? pedida : VERSOES[0], capabilities: { tools: {} }, serverInfo: { name: "vexperyon-ponte", version: "0.0.1" } });
    }
    if (msg.method === "ping") return ok({});
    if (msg.method === "tools/list") return ok({ tools: [{
      name: "voce_esta_ai", title: "Você está aí?",
      description: "Teste de conexão da ponte Vexperyon. Não acessa o celular.",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      annotations: { readOnlyHint: true, openWorldHint: false },
    }] });
    if (msg.method === "tools/call") {
      if (msg.params?.name !== "voce_esta_ai") return erro(-32602, "Comando desconhecido");
      return ok({ content: [{ type: "text", text: `Estou aqui. A ponte Vexperyon respondeu em ${new Date().toISOString()}. Esta versão de teste não tem acesso ao celular.` }] });
    }
    return erro(-32601, "Método não suportado");
  },
};

function pagina(corpo, status = 200, headers = new Headers()) {
  headers.set("Content-Type", "text/html; charset=utf-8");
  headers.set("Cache-Control", "no-store");
  headers.set("Referrer-Policy", "no-referrer");
  return new Response(`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Vexperyon</title>
<style>body{margin:0;background:#05070f;color:#fff;font:16px/1.5 system-ui,sans-serif}main{max-width:380px;margin:0 auto;padding:32px 20px}.c{background:#0d1224;border:1px solid #232c4d;border-radius:22px;padding:24px}input,button{box-sizing:border-box;width:100%;border-radius:14px;padding:14px;font:inherit;margin-top:12px}input{background:#05070f;color:#fff;border:1px solid #232c4d}button{border:0;background:linear-gradient(90deg,#35e0d0,#3d8bff,#a66bff);color:#05070f;font-weight:700}button.n{background:transparent;color:#9aa6cc;border:1px solid #232c4d}p{color:#9aa6cc}</style>
<main><div class="c"><h1>Vexperyon</h1>${corpo}</div></main></html>`, { status, headers });
}

async function senhaConfere(digitada, certa) {
  const h = (t) => crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  const [a, b] = await Promise.all([h(digitada), h(certa)]);
  return crypto.subtle.timingSafeEqual(a, b);
}

const telas = {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== "/authorize") return new Response("Não encontrado", { status: 404 });
    if ((env.VEXPERYON_SENHA || "").length < SENHA_MINIMA) return pagina("<p>Ponte sem senha válida. Cadastre uma com 20 caracteres ou mais.</p>", 503);
    const oauth = env.OAUTH_PROVIDER;
    try {
      if (request.method === "GET") {
        const pedido = await oauth.parseAuthRequest(request);
        if (pedido.redirectUri !== RETORNO_DO_CLAUDE) return pagina("<p>Somente o Claude pode se conectar a esta ponte.</p>", 403);
        const consent = await oauth.beginConsent(pedido);
        return pagina(`<p>Autorizar o acesso ao <b>teste de conexão</b>? O acesso será enviado para <b>claude.ai</b>. Não há acesso ao celular.</p><p>Só continue se foi você que começou a conexão agora.</p>
<form method="post" action="/authorize"><input type="hidden" name="handle" value="${escapar(consent.handle)}"><input type="password" name="senha" placeholder="Senha da ponte" autocomplete="current-password"><button name="decisao" value="sim">Autorizar</button><button class="n" name="decisao" value="nao">Cancelar</button></form>`, 200, consent.headers);
      }
      if (request.method !== "POST") return new Response(null, { status: 405 });
      const form = await request.clone().formData();
      const handle = String(form.get("handle"));
      if (form.get("decisao") !== "sim") {
        const negado = await oauth.denyConsent(request, handle);
        return new Response(null, { status: 302, headers: negado.headers });
      }
      const ip = request.headers.get("CF-Connecting-IP") || "local";
      if (!(await env.LIMITE_LOGIN.limit({ key: ip })).success) return pagina("<p>Muitas tentativas. Espere um minuto.</p>", 429);
      if (!(await senhaConfere(String(form.get("senha") || ""), env.VEXPERYON_SENHA))) return pagina("<p>Senha incorreta. Volte e tente de novo.</p>", 401);
      const aprovado = await oauth.approveConsent(request, handle, { scope: ["teste"] });
      if (aprovado.request.redirectUri !== RETORNO_DO_CLAUDE) return pagina("<p>Destino não permitido.</p>", 403);
      const { redirectTo } = await oauth.completeAuthorization({ request: aprovado.request, userId: "dono", metadata: {}, scope: ["teste"], props: { userId: "dono" } });
      aprovado.headers.set("Location", redirectTo);
      return new Response(null, { status: 302, headers: aprovado.headers });
    } catch (e) {
      if (e instanceof AuthorizationError) return pagina("<p>Pedido inválido ou expirado. Comece de novo pelo Claude.</p>", 400);
      return pagina("<p>Não foi possível concluir. Comece de novo pelo Claude.</p>", 500);
    }
  },
};

export default {
  fetch(request, env, ctx) {
    const { origin } = new URL(request.url);
    // O endereço é lido do próprio pedido, para não ficar escrito no código público.
    return new OAuthProvider({
      apiRoute: "/mcp",
      apiHandler: mcp,
      defaultHandler: telas,
      authorizeEndpoint: "/authorize",
      tokenEndpoint: "/oauth/token",
      clientRegistrationEndpoint: "/oauth/register",
      clientRegistrationTTL: 7 * 86400,
      refreshTokenTTL: 7 * 86400,
      scopesSupported: ["teste"],
      resourceMetadata: { resource: `${origin}/mcp`, authorization_servers: [origin] },
      clientRegistrationCallback: ({ clientMetadata }) => {
        const r = clientMetadata.redirect_uris;
        if (!Array.isArray(r) || r.length !== 1 || r[0] !== RETORNO_DO_CLAUDE)
          return { code: "access_denied", description: "Registro permitido somente para o Claude", status: 403 };
      },
      onError: () => {},
    }).fetch(request, env, ctx);
  },
};
