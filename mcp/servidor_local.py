#!/usr/bin/env python3
"""
Servidor MCP local para b_leyes.db (Leyes Clave México — Factor Clave Analytics).

Expone la base de leyes a cualquier IA que hable MCP (Claude Code, Claude Desktop,
Gemini CLI, Kimi CLI, etc.) por stdio. La IA solo lo usa cuando se lo pides:
el proceso lo arranca el cliente de la IA y se cierra al terminar.

La base se abre SIEMPRE en solo lectura: ninguna IA puede modificarla.

Uso:
    LEYES_DB=/root/bases/b_leyes.db python3 servidor_local.py
"""
from __future__ import annotations

import os
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from typing import Any, Iterator

try:  # SDK de MCP 2.x
    from mcp.server.mcpserver import MCPServer as _Servidor
except ImportError:  # SDK de MCP 1.x
    from mcp.server.fastmcp import FastMCP as _Servidor

DB_PATH = os.environ.get("LEYES_DB", "/root/bases/b_leyes.db")
MAX_FILAS_SQL = 200
MAX_RESULTADOS = 50
MAX_RANGO = 60

mcp = _Servidor(
    "leyes-mexico",
    instructions=(
        "Base de datos de leyes mexicanas vigentes (federales y de Puebla), un registro por "
        "artículo. Úsala para citar texto legal EXACTO en lugar de responder de memoria. "
        "Flujo sugerido: listar_leyes → buscar (por tema) u obtener_articulo (por número). "
        "Al citar, incluye la clave de la ley, el número de artículo y la fecha de última reforma."
    ),
)


# ---------------------------------------------------------------- conexión

@contextmanager
def conectar() -> Iterator[sqlite3.Connection]:
    """Abre la base en solo lectura (a nivel de archivo y de sesión) y la cierra al salir."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"No encuentro la base en {DB_PATH} (variable LEYES_DB)")
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA query_only = ON")
        yield con
    finally:
        con.close()


def filas(cur: sqlite3.Cursor) -> list[dict[str, Any]]:
    return [dict(r) for r in cur.fetchall()]


def sin_acentos(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def normalizar_numero(s: str) -> str:
    """'Artículo 74 Bis.' -> '74bis' ; '1o.' -> '1' ; '14' -> '14'."""
    s = sin_acentos(s).lower()
    s = re.sub(r"^\s*(art(iculo)?\.?)\s*", "", s)
    s = re.sub(r"[\s.\-º°]", "", s)
    s = re.sub(r"^(\d+)o(?=$|[a-z])", r"\1", s)  # 1o -> 1
    return s


def resolver_ley(con: sqlite3.Connection, ley: str) -> dict[str, Any] | list[dict[str, Any]]:
    """Devuelve la ley si hay una sola coincidencia, o la lista de candidatas."""
    r = con.execute("SELECT * FROM leyes WHERE clave = ? COLLATE NOCASE", (ley,)).fetchone()
    if r:
        return dict(r)
    patron = f"%{ley}%"
    cands = filas(con.execute(
        "SELECT id, clave, nombre, ambito FROM leyes "
        "WHERE clave LIKE ? OR nombre LIKE ? ORDER BY length(nombre) LIMIT 20",
        (patron, patron),
    ))
    if len(cands) == 1:
        return dict(con.execute("SELECT * FROM leyes WHERE id = ?", (cands[0]["id"],)).fetchone())
    return cands


def consulta_fts(texto: str, modo: str) -> str:
    """Convierte texto libre en una expresión FTS5 segura (sin errores de sintaxis)."""
    palabras = [p for p in re.findall(r"\w+", texto, flags=re.UNICODE)
                if p not in ("AND", "OR", "NOT", "NEAR")]
    if not palabras:
        raise ValueError("La búsqueda no tiene palabras")
    if modo == "frase":
        return '"' + " ".join(palabras) + '"'
    unir = " OR " if modo == "cualquiera" else " "
    return unir.join(f'"{p}"' for p in palabras)


def cita(a: dict[str, Any]) -> str:
    ref = f"Art. {a['numero']}" if a.get("tipo") != "transitorio" else f"Transitorio {a['numero']}"
    reforma = f", última reforma {a['ultima_reforma']}" if a.get("ultima_reforma") else ""
    return f"{ref}, {a.get('ley') or a.get('clave')}{reforma}"


def _sin_ley(ley: str, cands: list[dict[str, Any]]) -> dict[str, Any]:
    if not cands:
        return {"error": f"No hay ninguna ley que coincida con '{ley}'. Usa listar_leyes."}
    return {"error": f"'{ley}' coincide con varias leyes; repite usando la clave exacta.",
            "candidatas": cands}


# ---------------------------------------------------------------- herramientas

@mcp.tool()
def listar_leyes(ambito: str | None = None, materia: str | None = None) -> list[dict[str, Any]]:
    """Lista las leyes de la base con su clave, ámbito (Federal/Puebla), materia,
    fecha de última reforma y número de artículos. Filtra opcionalmente por ámbito o materia."""
    sql = ("SELECT l.clave, l.nombre, l.ambito, l.materia, l.ultima_reforma, l.fuente, "
           "l.url_fuente, COUNT(a.id) AS articulos "
           "FROM leyes l LEFT JOIN articulos a ON a.ley_id = l.id WHERE 1=1")
    args: list[Any] = []
    if ambito:
        sql += " AND l.ambito LIKE ?"
        args.append(f"%{ambito}%")
    if materia:
        sql += " AND l.materia LIKE ?"
        args.append(f"%{materia}%")
    sql += " GROUP BY l.id ORDER BY l.ambito, l.nombre"
    with conectar() as con:
        return filas(con.execute(sql, args))


@mcp.tool()
def obtener_articulo(ley: str, numero: str) -> dict[str, Any]:
    """Devuelve el texto exacto de un artículo con su ubicación (libro, título, capítulo,
    sección, página) y una cita lista para usar.
    ley: clave exacta o parte del nombre (ej. 'Seguridad Privada').
    numero: '14', '74 Bis', '1o.' o 'Artículo 14'."""
    with conectar() as con:
        l = resolver_ley(con, ley)
        if isinstance(l, list):
            return _sin_ley(ley, l)
        buscado = normalizar_numero(numero)
        m = re.match(r"\d+", buscado)
        if m:
            cands = filas(con.execute(
                "SELECT * FROM vista_articulos WHERE clave = ? AND numero_int = ? ORDER BY orden",
                (l["clave"], int(m.group())),
            ))
        else:
            cands = filas(con.execute(
                "SELECT * FROM vista_articulos WHERE clave = ? AND numero LIKE ? ORDER BY orden",
                (l["clave"], f"%{numero}%"),
            ))
        exactos = [a for a in cands if normalizar_numero(a["numero"]) == buscado]
        # Si hay artículo y transitorio con el mismo número, preferir el artículo.
        exactos.sort(key=lambda a: a["tipo"] != "articulo")
        if exactos:
            a = exactos[0]
            a["cita"] = cita(a)
            if len(exactos) > 1:
                a["otras_coincidencias"] = [
                    {"numero": x["numero"], "tipo": x["tipo"], "orden": x["orden"]} for x in exactos[1:]
                ]
            return a
        if cands:
            return {"error": f"No encontré exactamente el artículo '{numero}'. Parecidos:",
                    "candidatos": [{"numero": c["numero"], "tipo": c["tipo"], "orden": c["orden"]}
                                   for c in cands]}
        return {"error": f"La ley {l['clave']} no tiene artículo '{numero}'."}


@mcp.tool()
def buscar(consulta: str, ley: str | None = None, modo: str = "todas",
           limite: int = 10) -> dict[str, Any]:
    """Búsqueda de texto completo en todos los artículos (ignora acentos y mayúsculas).
    modo: 'todas' (todas las palabras, por defecto), 'cualquiera' (alguna) o 'frase' (frase exacta).
    ley: opcional, limita la búsqueda a una ley (clave o parte del nombre).
    Devuelve los artículos más relevantes con un fragmento resaltado entre [ ]."""
    limite = max(1, min(int(limite), MAX_RESULTADOS))
    expr = consulta_fts(consulta, modo)
    with conectar() as con:
        sql = ("SELECT v.clave, v.ley, v.ultima_reforma, v.tipo, v.numero, v.libro, v.titulo, "
               "v.capitulo, v.pagina, "
               "snippet(articulos_fts, 1, '[', ']', ' … ', 24) AS fragmento "
               "FROM articulos_fts JOIN vista_articulos v ON v.id = articulos_fts.rowid "
               "WHERE articulos_fts MATCH ?")
        args: list[Any] = [expr]
        if ley:
            l = resolver_ley(con, ley)
            if isinstance(l, list):
                return _sin_ley(ley, l)
            sql += " AND v.clave = ?"
            args.append(l["clave"])
        sql += " ORDER BY bm25(articulos_fts) LIMIT ?"
        args.append(limite)
        res = filas(con.execute(sql, args))
    for r in res:
        r["cita"] = cita(r)
    return {"consulta_fts": expr, "total": len(res), "resultados": res}


@mcp.tool()
def obtener_rango(ley: str, desde: str, hasta: str) -> dict[str, Any]:
    """Devuelve varios artículos seguidos de una ley (ej. del 10 al 20), en orden,
    para leer un capítulo completo. Máximo 60 artículos por llamada."""
    with conectar() as con:
        l = resolver_ley(con, ley)
        if isinstance(l, list):
            return _sin_ley(ley, l)

        def orden_de(num: str, primero: bool) -> int | None:
            n = re.match(r"\d+", normalizar_numero(num))
            if not n:
                return None
            r = con.execute(
                f"SELECT {'MIN' if primero else 'MAX'}(orden) FROM articulos "
                "WHERE ley_id = ? AND numero_int = ? AND tipo = 'articulo'",
                (l["id"], int(n.group())),
            ).fetchone()[0]
            return r

        o1, o2 = orden_de(desde, True), orden_de(hasta, False)
        if o1 is None or o2 is None:
            return {"error": "No encontré el artículo inicial o final en esa ley."}
        if o2 < o1:
            o1, o2 = o2, o1
        res = filas(con.execute(
            "SELECT tipo, numero, libro, titulo, capitulo, seccion, texto, pagina, orden "
            "FROM vista_articulos WHERE clave = ? AND orden BETWEEN ? AND ? ORDER BY orden LIMIT ?",
            (l["clave"], o1, o2, MAX_RANGO),
        ))
    return {"ley": l["nombre"], "clave": l["clave"], "ultima_reforma": l["ultima_reforma"],
            "truncado": (o2 - o1 + 1) > MAX_RANGO, "articulos": res}


@mcp.tool()
def estructura_ley(ley: str) -> dict[str, Any]:
    """Índice de una ley: sus libros, títulos y capítulos con el rango de artículos de cada uno."""
    with conectar() as con:
        l = resolver_ley(con, ley)
        if isinstance(l, list):
            return _sin_ley(ley, l)
        res = filas(con.execute(
            "WITH g AS (SELECT libro, titulo, capitulo, MIN(orden) AS o1, MAX(orden) AS o2, "
            "COUNT(*) AS articulos FROM articulos WHERE ley_id = ? "
            "GROUP BY libro, titulo, capitulo) "
            "SELECT g.libro, g.titulo, g.capitulo, d.numero AS desde, h.numero AS hasta, g.articulos "
            "FROM g JOIN articulos d ON d.ley_id = ? AND d.orden = g.o1 "
            "JOIN articulos h ON h.ley_id = ? AND h.orden = g.o2 ORDER BY g.o1",
            (l["id"], l["id"], l["id"]),
        ))
    return {"ley": l["nombre"], "clave": l["clave"], "ultima_reforma": l["ultima_reforma"],
            "indice": res}


_SQL_PROHIBIDO = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


@mcp.tool()
def consulta_sql(sql: str) -> dict[str, Any]:
    """Ejecuta una consulta SQL de SOLO LECTURA (SELECT o WITH) para análisis.
    Tablas: leyes, articulos, corridas; vista: vista_articulos; FTS5: articulos_fts.
    Devuelve como máximo 200 filas."""
    limpio = sql.strip().rstrip(";").strip()
    if ";" in limpio:
        return {"error": "Solo se permite una sentencia por consulta."}
    if not re.match(r"^(select|with)\b", limpio, re.IGNORECASE) or _SQL_PROHIBIDO.search(limpio):
        return {"error": "Solo se permiten consultas de lectura (SELECT / WITH)."}
    with conectar() as con:
        try:
            cur = con.execute(limpio)
        except sqlite3.Error as e:
            return {"error": f"SQLite: {e}"}
        columnas = [d[0] for d in cur.description or []]
        datos = cur.fetchmany(MAX_FILAS_SQL + 1)
    return {"columnas": columnas,
            "filas": [list(r) for r in datos[:MAX_FILAS_SQL]],
            "truncado": len(datos) > MAX_FILAS_SQL}


if __name__ == "__main__":
    mcp.run()
