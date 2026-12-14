#!/usr/bin/env python3
"""Genera los .sql para importar el corpus en MySQL/MariaDB (phpMyAdmin).

Lee meta/catalogo.json y datos/<jurisdiccion>/<ley>.json y escribe en sql/:
  00_estructura.sql        catalogo_leyes + CREATE TABLE IF NOT EXISTS de cada ley
  <tabla>.sql              datos de cada ley (o <tabla>_1.sql, _2.sql… si pasa de 8 MB)
  todas_las_leyes.sql.gz   todo junto, en orden

Se puede volver a correr: los INSERT usan ON DUPLICATE KEY UPDATE con id = orden y
NO tocan en_palabras_simples ni nota_litigante. Al final se borran las filas con
id mayor al total de artículos (por si la ley perdió artículos).

Uso: python3 scripts/generar_sql.py
     python3 scripts/generar_sql.py --solo puebla/codigo-penal,puebla/ley-de-amnistia
       (solo esas leyes: catálogo, tablas y datos; no toca las demás filas de catalogo_leyes)
"""
import gzip
import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "sql"
LOTE = 200
MAX_BYTES = 8 * 1024 * 1024
COLUMNAS_TEXTO = ("libro", "titulo", "capitulo")


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def tabla_de(ley_id):
    return re.sub(r"[/-]", "_", ley_id)


def q(v):
    """Literal SQL de MySQL (mismo escape que mysqldump)."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    s = str(v)
    s = (s.replace("\\", "\\\\").replace("'", "\\'").replace("\0", "\\0")
          .replace("\n", "\\n").replace("\r", "\\r").replace("\x1a", "\\Z"))
    return f"'{s}'"


def cargar_articulos(ruta):
    """Acepta lista o {"articulos": [...]}, llaves con o sin acento."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if isinstance(datos, dict):
        datos = datos.get("articulos") or datos.get("artículos") or []
    salida = []
    for a in datos:
        a = {sin_acentos(k).lower(): v for k, v in a.items()}
        salida.append({k: a.get(k) for k in ("libro", "titulo", "capitulo", "articulo", "texto")})
    return salida


def estructura(leyes, largos):
    out = ["-- Generado por scripts/generar_sql.py. No editar a mano.",
           "SET NAMES utf8mb4;", "",
           """CREATE TABLE IF NOT EXISTS catalogo_leyes (
  id VARCHAR(120) NOT NULL,
  jurisdiccion VARCHAR(40) NULL,
  nombre VARCHAR(255) NULL,
  nombre_corto VARCHAR(80) NULL,
  materia VARCHAR(60) NULL,
  estado VARCHAR(20) NULL,
  fuente VARCHAR(160) NULL,
  fecha_documento DATE NULL,
  ultima_reforma DATE NULL,
  procesado TINYINT(1) NULL,
  total_articulos INT UNSIGNED NULL,
  tabla VARCHAR(64) NULL,
  archivo_json VARCHAR(160) NULL,
  archivo_md VARCHAR(160) NULL,
  carpeta_pdf VARCHAR(160) NULL,
  actualizado TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;""", ""]
    cols = ["id", "jurisdiccion", "nombre", "nombre_corto", "materia", "estado", "fuente",
            "fecha_documento", "ultima_reforma", "procesado", "total_articulos", "tabla",
            "archivo_json", "archivo_md", "carpeta_pdf"]
    filas = []
    for l in leyes:
        ar = l.get("archivos", {})
        vals = [l["id"], l.get("jurisdiccion"), l.get("nombre"), l.get("nombre_corto"),
                l.get("materia"), l.get("estado"), l.get("fuente"), l.get("fecha_documento"),
                l.get("ultima_reforma"), bool(l.get("procesado")), l.get("total_articulos"),
                tabla_de(l["id"]), ar.get("json"), ar.get("md"), ar.get("pdf")]
        filas.append("(" + ", ".join(q(v) for v in vals) + ")")
    out.append(f"INSERT INTO catalogo_leyes ({', '.join(cols)}) VALUES\n" + ",\n".join(filas)
               + "\nON DUPLICATE KEY UPDATE "
               + ", ".join(f"{c}=VALUES({c})" for c in cols[1:]) + ";")
    out.append("")
    for l in leyes:
        t = tabla_de(l["id"])
        out.append(f"""CREATE TABLE IF NOT EXISTS `{t}` (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  orden INT UNSIGNED NOT NULL,
  libro VARCHAR(255) NULL,
  titulo VARCHAR(255) NULL,
  capitulo VARCHAR(255) NULL,
  articulo VARCHAR(30) NOT NULL,
  texto MEDIUMTEXT NOT NULL,
  fecha_reforma DATE NULL,
  fuente_url VARCHAR(255) NULL,
  en_palabras_simples TEXT NULL,
  nota_litigante TEXT NULL,
  PRIMARY KEY (id),
  KEY idx_articulo (articulo),
  KEY idx_orden (orden),
  FULLTEXT KEY ft_texto (texto)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;""")
        for col in COLUMNAS_TEXTO:
            if largos.get(t, {}).get(col, 0) > 255:
                out.append(f"ALTER TABLE `{t}` MODIFY {col} TEXT NULL;")
        out.append("")
    return "\n".join(out) + "\n"


def sql_ley(ley, arts):
    """Devuelve lista de textos (partes) para una ley."""
    t = tabla_de(ley["id"])
    reforma, url = ley.get("ultima_reforma"), ley.get("url_fuente")
    cols = "id, orden, libro, titulo, capitulo, articulo, texto, fecha_reforma, fuente_url"
    upd = ", ".join(f"{c}=VALUES({c})" for c in
                    ("orden", "libro", "titulo", "capitulo", "articulo", "texto",
                     "fecha_reforma", "fuente_url"))
    lotes = []
    for i in range(0, len(arts), LOTE):
        filas = []
        for n, a in enumerate(arts[i:i + LOTE], start=i + 1):
            filas.append("(" + ", ".join(q(v) for v in (
                n, n, a["libro"], a["titulo"], a["capitulo"], a["articulo"], a["texto"],
                reforma, url)) + ")")
        lotes.append(f"INSERT INTO `{t}` ({cols}) VALUES\n" + ",\n".join(filas)
                     + f"\nON DUPLICATE KEY UPDATE {upd};\n")
    cab = f"-- {ley['nombre']} ({ley['id']}): {len(arts)} artículos\nSET NAMES utf8mb4;\nSTART TRANSACTION;\n"
    fin = f"DELETE FROM `{t}` WHERE id > {len(arts)};\nCOMMIT;\n"
    # Repartir lotes en partes de hasta MAX_BYTES
    partes, actual = [], []
    tam = len(cab.encode()) + len(fin.encode())
    for lo in lotes:
        b = len(lo.encode())
        if actual and tam + b > MAX_BYTES:
            partes.append(actual)
            actual, tam = [], len(cab.encode()) + len(fin.encode())
        actual.append(lo)
        tam += b
    partes.append(actual)
    textos = []
    for k, p in enumerate(partes):
        ultimo = k == len(partes) - 1
        textos.append(cab + "".join(p) + (fin if ultimo else "COMMIT;\n"))
    return textos


def main():
    catalogo = json.loads((RAIZ / "meta" / "catalogo.json").read_text(encoding="utf-8"))
    leyes = catalogo["leyes"]
    if "--solo" in sys.argv:
        solo = set(sys.argv[sys.argv.index("--solo") + 1].split(","))
        faltan = solo - {l["id"] for l in leyes}
        if faltan:
            sys.exit(f"No están en el catálogo: {', '.join(sorted(faltan))}")
        leyes = [l for l in leyes if l["id"] in solo]
    SALIDA.mkdir(exist_ok=True)
    for viejo in SALIDA.glob("*.sql*"):
        viejo.unlink()

    datos, largos, avisos = {}, {}, []
    for l in leyes:
        ruta = RAIZ / l.get("archivos", {}).get("json", f"datos/{l['id']}.json")
        if not ruta.exists():
            if l.get("procesado"):
                avisos.append(f"{l['id']}: procesado=true pero no existe {ruta.relative_to(RAIZ)}; solo se crea la tabla")
            continue
        arts = cargar_articulos(ruta)
        t = tabla_de(l["id"])
        largos[t] = {c: max((len(a[c] or "") for a in arts), default=0) for c in COLUMNAS_TEXTO}
        for a in arts:
            if len(a["articulo"] or "") > 30:
                avisos.append(f"{l['id']}: articulo '{a['articulo']}' pasa de 30 caracteres")
        if l.get("total_articulos") not in (None, len(arts)):
            avisos.append(f"{l['id']}: catálogo dice {l['total_articulos']} y el JSON trae {len(arts)}")
        datos[l["id"]] = arts

    est = estructura(leyes, largos)
    (SALIDA / "00_estructura.sql").write_text(est, encoding="utf-8")
    todo = [est]
    generados = {}
    for l in leyes:
        if l["id"] not in datos:
            continue
        t = tabla_de(l["id"])
        partes = sql_ley(l, datos[l["id"]])
        nombres = [f"{t}.sql"] if len(partes) == 1 else [f"{t}_{i}.sql" for i in range(1, len(partes) + 1)]
        for nom, txt in zip(nombres, partes):
            (SALIDA / nom).write_text(txt, encoding="utf-8")
            todo.append(txt)
        generados[l["id"]] = (len(datos[l["id"]]), nombres)
    with gzip.open(SALIDA / "todas_las_leyes.sql.gz", "wt", encoding="utf-8") as g:
        g.write("\n".join(todo))

    for ley_id, (n, noms) in generados.items():
        print(f"{ley_id}: {n} artículos -> {', '.join(noms)}")
    for a in avisos:
        print(f"aviso: {a}", file=sys.stderr)


if __name__ == "__main__":
    main()
