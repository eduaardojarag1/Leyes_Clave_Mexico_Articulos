// Pruebas contra un Worker corriendo (local o desplegado).
//   MCP_URL=http://localhost:8787 MCP_TOKEN=... npm test
// Requiere la base de prueba cargada (mcp/pruebas/crear_base_prueba.py + exportar_a_d1.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { normalizarNumero, consultaFts, validarSql } from "../src/herramientas.js";

const URL_BASE = process.env.MCP_URL || "http://localhost:8787";
const TOKEN = process.env.MCP_TOKEN || "token-de-prueba-local-123456789";

let n = 0;
async function rpc(method, params, { ruta = `/mcp/${TOKEN}`, headers = {} } = {}) {
  const r = await fetch(URL_BASE + ruta, {
    method: "POST",
    headers: { "content-type": "application/json", accept: "application/json, text/event-stream", ...headers },
    body: JSON.stringify({ jsonrpc: "2.0", id: ++n, method, params }),
  });
  return { status: r.status, cuerpo: r.status === 200 ? await r.json() : null };
}
const llamar = async (name, args) =>
  JSON.parse((await rpc("tools/call", { name, arguments: args })).cuerpo.result.content[0].text);

test("utilidades puras", () => {
  assert.equal(normalizarNumero("Artículo 74 Bis."), "74bis");
  assert.equal(normalizarNumero("1o."), "1");
  assert.equal(consultaFts('autorización" OR ('), '"autorización"');
  assert.ok(validarSql("WITH x AS (SELECT 1) DELETE FROM leyes").error);
  assert.ok(validarSql("SELECT 1; DROP TABLE leyes").error);
  assert.equal(validarSql("select 1;").limpio, "select 1");
});

test("sin token no entra", async () => {
  assert.equal((await rpc("tools/list", {}, { ruta: "/mcp/token-equivocado" })).status, 401);
  assert.equal((await rpc("tools/list", {}, { ruta: "/mcp" })).status, 401);
});

test("token por encabezado Bearer", async () => {
  const r = await rpc("ping", {}, { ruta: "/mcp", headers: { authorization: `Bearer ${TOKEN}` } });
  assert.equal(r.status, 200);
});

test("initialize y tools/list", async () => {
  const i = (await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {},
    clientInfo: { name: "prueba", version: "0" } })).cuerpo.result;
  assert.equal(i.protocolVersion, "2025-06-18");
  const tools = (await rpc("tools/list", {})).cuerpo.result.tools.map((t) => t.name).sort();
  assert.deepEqual(tools, ["buscar", "consulta_sql", "estructura_ley", "listar_leyes", "obtener_articulo", "obtener_rango"]);
});

test("herramientas sobre D1", async () => {
  assert.equal((await llamar("listar_leyes", { ambito: "puebla" }))[0].articulos, 6);
  const a = await llamar("obtener_articulo", { ley: "trabajo", numero: "74 bis" });
  assert.equal(a.numero, "74 Bis");
  assert.match(a.cita, /Art\. 74 Bis.*2025-06-01/);
  assert.equal((await llamar("obtener_articulo", { ley: "seguridad privada", numero: "1o" })).numero, "1o.");
  assert.equal((await llamar("buscar", { consulta: "revalidacion" })).resultados[0].numero, "14 Bis");
  assert.equal((await llamar("buscar", { consulta: "descanso obligatorio", modo: "frase", ley: "trabajo" })).total, 2);
  const rango = await llamar("obtener_rango", { ley: "seguridad privada", desde: "2", hasta: "15" });
  assert.deepEqual(rango.articulos.map((x) => x.numero), ["2", "14", "14 Bis", "15"]);
  const idx = (await llamar("estructura_ley", { ley: "seguridad privada" })).indice;
  assert.equal(idx[1].hasta, "14 Bis");
  assert.deepEqual((await llamar("consulta_sql", { sql: "SELECT count(*) AS n FROM articulos" })).filas, [[9]]);
  assert.ok((await llamar("consulta_sql", { sql: "DELETE FROM articulos" })).error);
  assert.deepEqual((await llamar("consulta_sql", { sql: "SELECT count(*) AS n FROM articulos" })).filas, [[9]]);
});
