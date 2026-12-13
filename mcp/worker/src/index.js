// Servidor MCP remoto (Streamable HTTP, sin estado) sobre Cloudflare Workers + D1.
// Leyes Clave México — Factor Clave Analytics.
//
// Rutas:
//   POST /mcp/<MCP_TOKEN>                     (para clientes que solo aceptan una URL, ej. claude.ai)
//   POST /mcp  + Authorization: Bearer <MCP_TOKEN>   (para clientes que permiten encabezados)
//   GET  /                                    salud (sin datos)

import { HERRAMIENTAS } from "./herramientas.js";

const VERSIONES = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"];
const SERVIDOR = { name: "leyes-mexico", version: "1.0.0" };
const INSTRUCCIONES =
  "Base de datos de leyes mexicanas vigentes (federales y de Puebla), un registro por artículo. " +
  "Úsala para citar texto legal EXACTO en lugar de responder de memoria. Flujo sugerido: " +
  "listar_leyes → buscar (por tema) u obtener_articulo (por número). Al citar, incluye la clave " +
  "de la ley, el número de artículo y la fecha de última reforma.";

const json = (cuerpo, status = 200) =>
  new Response(JSON.stringify(cuerpo), { status, headers: { "content-type": "application/json" } });

function iguales(a, b) {
  // Comparación de tiempo constante para no filtrar el token por tiempos de respuesta.
  const x = new TextEncoder().encode(a);
  const y = new TextEncoder().encode(b);
  let dif = x.length ^ y.length;
  for (let i = 0; i < Math.max(x.length, y.length); i++) dif |= (x[i] ?? 0) ^ (y[i] ?? 0);
  return dif === 0;
}

function autorizado(request, url, env) {
  const token = env.MCP_TOKEN;
  if (!token || token.length < 24) return false; // sin token configurado no se abre nada
  const enRuta = url.pathname.startsWith("/mcp/") ? url.pathname.slice(5) : "";
  const enHeader = (request.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  return iguales(enRuta || enHeader, token);
}

async function atender(msg, env) {
  const { id, method, params = {} } = msg;
  const ok = (result) => ({ jsonrpc: "2.0", id, result });
  const err = (code, message) => ({ jsonrpc: "2.0", id: id ?? null, error: { code, message } });

  if (msg.jsonrpc !== "2.0" || typeof method !== "string") return err(-32600, "Solicitud inválida");
  if (id === undefined) return null; // notificación (ej. notifications/initialized): sin respuesta

  switch (method) {
    case "initialize": {
      const pedida = params.protocolVersion;
      return ok({
        protocolVersion: VERSIONES.includes(pedida) ? pedida : VERSIONES[1],
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVIDOR,
        instructions: INSTRUCCIONES,
      });
    }
    case "ping":
      return ok({});
    case "tools/list":
      return ok({
        tools: Object.entries(HERRAMIENTAS).map(([name, h]) => ({
          name,
          description: h.description,
          inputSchema: h.inputSchema,
          annotations: { readOnlyHint: true, openWorldHint: false },
        })),
      });
    case "tools/call": {
      const h = HERRAMIENTAS[params.name];
      if (!h) return err(-32602, `Herramienta desconocida: ${params.name}`);
      try {
        const r = await h.fn(env.DB, params.arguments || {});
        return ok({
          content: [{ type: "text", text: JSON.stringify(r) }],
          isError: Boolean(r && !Array.isArray(r) && r.error),
        });
      } catch (e) {
        return ok({ content: [{ type: "text", text: `Error: ${e.message}` }], isError: true });
      }
    }
    default:
      return err(-32601, `Método no soportado: ${method}`);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/" && request.method === "GET")
      return new Response("leyes-mexico MCP: OK\n", { headers: { "content-type": "text/plain" } });
    if (url.pathname !== "/mcp" && !url.pathname.startsWith("/mcp/"))
      return new Response("No encontrado", { status: 404 });
    if (!autorizado(request, url, env)) return json({ error: "No autorizado" }, 401);
    if (request.method !== "POST")
      return new Response("Este servidor no usa SSE; usa POST.", { status: 405, headers: { allow: "POST" } });

    let cuerpo;
    try {
      cuerpo = await request.json();
    } catch {
      return json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "JSON inválido" } }, 400);
    }
    const lote = Array.isArray(cuerpo);
    const respuestas = (await Promise.all((lote ? cuerpo : [cuerpo]).map((m) => atender(m, env)))).filter(Boolean);
    if (!respuestas.length) return new Response(null, { status: 202 });
    return json(lote ? respuestas : respuestas[0]);
  },
};
