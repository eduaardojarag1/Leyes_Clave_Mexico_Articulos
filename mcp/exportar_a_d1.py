#!/usr/bin/env python3
"""
Convierte b_leyes.db (SQLite) en un archivo .sql listo para Cloudflare D1.

D1 también es SQLite, así que el esquema es el mismo; solo hay que regenerar el índice
FTS5 dentro de D1 (las tablas internas articulos_fts_* no se copian).

El archivo es idempotente: borra y vuelve a crear todo, así que sirve para cada
sincronización completa.

Uso:
    python3 exportar_a_d1.py /root/bases/b_leyes.db d1_carga.sql
    npx wrangler d1 execute leyes --remote --file d1_carga.sql
"""
import pathlib
import sqlite3
import sys

AQUI = pathlib.Path(__file__).resolve().parent
TABLAS = ["corridas", "leyes", "articulos"]  # en orden de dependencias


def literal(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, bytes):
        return "X'" + v.hex() + "'"
    return "'" + str(v).replace("'", "''") + "'"


def main(origen: str, destino: str) -> None:
    con = sqlite3.connect(f"file:{origen}?mode=ro", uri=True)
    esquema = (AQUI / "esquema.sql").read_text(encoding="utf-8")
    # Separar los triggers del resto: se crean al final, después de llenar el FTS de un golpe.
    corte = esquema.index("CREATE TRIGGER")
    fin_triggers = esquema.index("CREATE VIEW")
    esquema_base = esquema[:corte] + esquema[fin_triggers:]
    triggers = esquema[corte:fin_triggers]

    conteo = {}
    with open(destino, "w", encoding="utf-8") as f:
        f.write("-- Generado por exportar_a_d1.py desde b_leyes.db\n")
        for t in ("art_ai", "art_ad", "art_au"):
            f.write(f"DROP TRIGGER IF EXISTS {t};\n")
        f.write("DROP VIEW IF EXISTS vista_articulos;\n")
        f.write("DROP TABLE IF EXISTS articulos_fts;\n")
        for t in reversed(TABLAS):
            f.write(f"DROP TABLE IF EXISTS {t};\n")
        f.write(esquema_base + "\n")
        for t in TABLAS:
            cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
            n = 0
            for fila in con.execute(f"SELECT {', '.join(cols)} FROM {t} ORDER BY id"):
                f.write(f"INSERT INTO {t} ({', '.join(cols)}) VALUES "
                        f"({', '.join(literal(v) for v in fila)});\n")
                n += 1
            conteo[t] = n
        f.write("INSERT INTO articulos_fts(articulos_fts) VALUES('rebuild');\n")
        f.write(triggers)
    con.close()
    print(f"{destino}: " + ", ".join(f"{t}={n}" for t, n in conteo.items()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
