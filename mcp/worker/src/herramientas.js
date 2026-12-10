// Herramientas MCP sobre Cloudflare D1. Misma lógica que servidor_local.py.

const MAX_FILAS_SQL = 200;
const MAX_RESULTADOS = 50;
const MAX_RANGO = 60;

const sinAcentos = (s) => s.normalize("NFD").replace(/\p{Mn}/gu, "");

export function normalizarNumero(s) {
  let x = sinAcentos(String(s)).toLowerCase();
  x = x.replace(/^\s*(art(iculo)?\.?)\s*/, "");
  x = x.replace(/[\s.\-º°]/g, "");
  x = x.replace(/^(\d+)o(?=$|[a-z])/, "$1");
  return x;
}

export function consultaFts(texto, modo = "todas") {
  const palabras = (String(texto).match(/[\p{L}\p{N}_]+/gu) || []).filter(
    (p) => !["AND", "OR", "NOT", "NEAR"].includes(p),
  );
  if (!palabras.length) throw new Error("La búsqueda no tiene palabras");
  if (modo === "frase") return `"${palabras.join(" ")}"`;
  return palabras.map((p) => `"${p}"`).join(modo === "cualquiera" ? " OR " : " ");
}

const cita = (a) => {
  const ref = a.tipo !== "transitorio" ? `Art. ${a.numero}` : `Transitorio ${a.numero}`;
  const reforma = a.ultima_reforma ? `, última reforma ${a.ultima_reforma}` : "";
  return `${ref}, ${a.ley || a.clave}${reforma}`;
};

const todas = async (db, sql, ...args) => (await db.prepare(sql).bind(...args).all()).results;
const una = (db, sql, ...args) => db.prepare(sql).bind(...args).first();

async function resolverLey(db, ley) {
  const exacta = await una(db, "SELECT * FROM leyes WHERE clave = ? COLLATE NOCASE", ley);
  if (exacta) return exacta;
  const p = `%${ley}%`;
  const cands = await todas(
    db,
    "SELECT id, clave, nombre, ambito FROM leyes WHERE clave LIKE ? OR nombre LIKE ? " +
      "ORDER BY length(nombre) LIMIT 20",
    p, p,
  );
  if (cands.length === 1) return una(db, "SELECT * FROM leyes WHERE id = ?", cands[0].id);
  return cands;
}

const sinLey = (ley, cands) =>
  cands.length
    ? { error: `'${ley}' coincide con varias leyes; repite usando la clave exacta.`, candidatas: cands }
    : { error: `No hay ninguna ley que coincida con '${ley}'. Usa listar_leyes.` };

// ------------------------------------------------------------------ herramientas

async function listar_leyes(db, { ambito, materia } = {}) {
  let sql =
    "SELECT l.clave, l.nombre, l.ambito, l.materia, l.ultima_reforma, l.fuente, l.url_fuente, " +
    "COUNT(a.id) AS articulos FROM leyes l LEFT JOIN articulos a ON a.ley_id = l.id WHERE 1=1";
  const args = [];
  if (ambito) { sql += " AND l.ambito LIKE ?"; args.push(`%${ambito}%`); }
  if (materia) { sql += " AND l.materia LIKE ?"; args.push(`%${materia}%`); }
  sql += " GROUP BY l.id ORDER BY l.ambito, l.nombre";
  return todas(db, sql, ...args);
}

async function obtener_articulo(db, { ley, numero }) {
  const l = await resolverLey(db, ley);
  if (Array.isArray(l)) return sinLey(ley, l);
  const buscado = normalizarNumero(numero);
  const m = buscado.match(/^\d+/);
  const cands = m
    ? await todas(db, "SELECT * FROM vista_articulos WHERE clave = ? AND numero_int = ? ORDER BY orden",
        l.clave, parseInt(m[0], 10))
    : await todas(db, "SELECT * FROM vista_articulos WHERE clave = ? AND numero LIKE ? ORDER BY orden",
        l.clave, `%${numero}%`);
  const exactos = cands
    .filter((a) => normalizarNumero(a.numero) === buscado)
    .sort((a, b) => (a.tipo !== "articulo") - (b.tipo !== "articulo"));
  if (exactos.length) {
    const a = { ...exactos[0], cita: cita(exactos[0]) };
    if (exactos.length > 1)
      a.otras_coincidencias = exactos.slice(1).map(({ numero, tipo, orden }) => ({ numero, tipo, orden }));
    return a;
  }
  if (cands.length)
    return {
      error: `No encontré exactamente el artículo '${numero}'. Parecidos:`,
      candidatos: cands.map(({ numero, tipo, orden }) => ({ numero, tipo, orden })),
    };
  return { error: `La ley ${l.clave} no tiene artículo '${numero}'.` };
}

async function buscar(db, { consulta, ley, modo = "todas", limite = 10 }) {
  limite = Math.max(1, Math.min(parseInt(limite, 10) || 10, MAX_RESULTADOS));
  const expr = consultaFts(consulta, modo);
  let sql =
    "SELECT v.clave, v.ley, v.ultima_reforma, v.tipo, v.numero, v.libro, v.titulo, v.capitulo, " +
    "v.pagina, snippet(articulos_fts, 1, '[', ']', ' … ', 24) AS fragmento " +
    "FROM articulos_fts JOIN vista_articulos v ON v.id = articulos_fts.rowid " +
    "WHERE articulos_fts MATCH ?";
  const args = [expr];
  if (ley) {
    const l = await resolverLey(db, ley);
    if (Array.isArray(l)) return sinLey(ley, l);
    sql += " AND v.clave = ?";
    args.push(l.clave);
  }
  sql += " ORDER BY bm25(articulos_fts) LIMIT ?";
  args.push(limite);
  const res = (await todas(db, sql, ...args)).map((r) => ({ ...r, cita: cita(r) }));
  return { consulta_fts: expr, total: res.length, resultados: res };
}

async function obtener_rango(db, { ley, desde, hasta }) {
  const l = await resolverLey(db, ley);
  if (Array.isArray(l)) return sinLey(ley, l);
  const ordenDe = async (num, primero) => {
    const n = normalizarNumero(num).match(/^\d+/);
    if (!n) return null;
    const r = await una(db,
      `SELECT ${primero ? "MIN" : "MAX"}(orden) AS o FROM articulos ` +
        "WHERE ley_id = ? AND numero_int = ? AND tipo = 'articulo'",
      l.id, parseInt(n[0], 10));
    return r ? r.o : null;
  };
  let o1 = await ordenDe(desde, true);
  let o2 = await ordenDe(hasta, false);
  if (o1 == null || o2 == null) return { error: "No encontré el artículo inicial o final en esa ley." };
  if (o2 < o1) [o1, o2] = [o2, o1];
  const articulos = await todas(db,
    "SELECT tipo, numero, libro, titulo, capitulo, seccion, texto, pagina, orden " +
      "FROM vista_articulos WHERE clave = ? AND orden BETWEEN ? AND ? ORDER BY orden LIMIT ?",
    l.clave, o1, o2, MAX_RANGO);
  return { ley: l.nombre, clave: l.clave, ultima_reforma: l.ultima_reforma,
    truncado: o2 - o1 + 1 > MAX_RANGO, articulos };
}

async function estructura_ley(db, { ley }) {
  const l = await resolverLey(db, ley);
  if (Array.isArray(l)) return sinLey(ley, l);
  const indice = await todas(db,
    "WITH g AS (SELECT libro, titulo, capitulo, MIN(orden) AS o1, MAX(orden) AS o2, " +
      "COUNT(*) AS articulos FROM articulos WHERE ley_id = ? GROUP BY libro, titulo, capitulo) " +
      "SELECT g.libro, g.titulo, g.capitulo, d.numero AS desde, h.numero AS hasta, g.articulos " +
      "FROM g JOIN articulos d ON d.ley_id = ? AND d.orden = g.o1 " +
      "JOIN articulos h ON h.ley_id = ? AND h.orden = g.o2 ORDER BY g.o1",
    l.id, l.id, l.id);
  return { ley: l.nombre, clave: l.clave, ultima_reforma: l.ultima_reforma, indice };
}

const SQL_PROHIBIDO =
  /\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex)\b/i;

export function validarSql(sql) {
  const limpio = String(sql).trim().replace(/;\s*$/, "").trim();
  if (limpio.includes(";")) return { error: "Solo se permite una sentencia por consulta." };
  if (!/^(select|with)\b/i.test(limpio) || SQL_PROHIBIDO.test(limpio))
    return { error: "Solo se permiten consultas de lectura (SELECT / WITH)." };
  return { limpio };
}

async function consulta_sql(db, { sql }) {
  const v = validarSql(sql);
  if (v.error) return v;
  try {
    const { results } = await db.prepare(v.limpio).all();
    const columnas = results.length ? Object.keys(results[0]) : [];
    return {
      columnas,
      filas: results.slice(0, MAX_FILAS_SQL).map((r) => columnas.map((c) => r[c])),
      truncado: results.length > MAX_FILAS_SQL,
    };
  } catch (e) {
    return { error: `SQL: ${e.message}` };
  }
}

// ------------------------------------------------------------------ catálogo MCP

const texto = (description) => ({ type: "string", description });

export const HERRAMIENTAS = {
  listar_leyes: {
    fn: listar_leyes,
    description:
      "Lista las leyes de la base con su clave, ámbito (Federal/Puebla), materia, fecha de última " +
      "reforma y número de artículos. Filtra opcionalmente por ámbito o materia.",
    inputSchema: { type: "object", properties: { ambito: texto("Federal o Puebla"), materia: texto("ej. civil, laboral") } },
  },
  obtener_articulo: {
    fn: obtener_articulo,
    description:
      "Devuelve el texto exacto de un artículo con su ubicación (libro, título, capítulo, sección, " +
      "página) y una cita lista para usar.",
    inputSchema: {
      type: "object",
      properties: {
        ley: texto("Clave exacta o parte del nombre (ej. 'Seguridad Privada')"),
        numero: texto("'14', '74 Bis', '1o.' o 'Artículo 14'"),
      },
      required: ["ley", "numero"],
    },
  },
  buscar: {
    fn: buscar,
    description:
      "Búsqueda de texto completo en todos los artículos (ignora acentos y mayúsculas). Devuelve los " +
      "artículos más relevantes con un fragmento resaltado entre [ ].",
    inputSchema: {
      type: "object",
      properties: {
        consulta: texto("Palabras o frase a buscar"),
        ley: texto("Opcional: limita a una ley (clave o parte del nombre)"),
        modo: { type: "string", enum: ["todas", "cualquiera", "frase"], default: "todas" },
        limite: { type: "integer", minimum: 1, maximum: MAX_RESULTADOS, default: 10 },
      },
      required: ["consulta"],
    },
  },
  obtener_rango: {
    fn: obtener_rango,
    description:
      "Devuelve varios artículos seguidos de una ley (ej. del 10 al 20), en orden, para leer un " +
      "capítulo completo. Máximo 60 artículos por llamada.",
    inputSchema: {
      type: "object",
      properties: { ley: texto("Clave o parte del nombre"), desde: texto("Artículo inicial"), hasta: texto("Artículo final") },
      required: ["ley", "desde", "hasta"],
    },
  },
  estructura_ley: {
    fn: estructura_ley,
    description: "Índice de una ley: libros, títulos y capítulos con el rango de artículos de cada uno.",
    inputSchema: { type: "object", properties: { ley: texto("Clave o parte del nombre") }, required: ["ley"] },
  },
  consulta_sql: {
    fn: consulta_sql,
    description:
      "Ejecuta una consulta SQL de SOLO LECTURA (SELECT o WITH) para análisis. Tablas: leyes, " +
      "articulos, corridas; vista: vista_articulos; FTS5: articulos_fts. Máximo 200 filas.",
    inputSchema: { type: "object", properties: { sql: texto("Una sola sentencia SELECT/WITH") }, required: ["sql"] },
  },
};
