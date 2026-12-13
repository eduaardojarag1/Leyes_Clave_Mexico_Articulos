#!/usr/bin/env python3
"""Exporta leyes de b_leyes.db a datos/<jurisdiccion>/<ley>.json.

Formato de salida: lista de objetos {"libro","titulo","capitulo","articulo","texto"}
en el orden en que aparecen en la ley (artículos y transitorios).

El texto se copia tal cual de la base: no se corrige nada. Al final imprime avisos
(textos vacíos, números repetidos, saltos en la numeración) para revisarlos a mano.

Uso:
    python3 scripts/exportar_b_leyes.py                 # las leyes del MAPA
    python3 scripts/exportar_b_leyes.py --db otra.db
La base se abre en solo lectura.
"""
import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DB_DEFECTO = "/root/bases/b_leyes.db"

# id del catálogo -> clave en b_leyes.db
MAPA = {
    "puebla/codigo-civil": "ccpue",
    "puebla/codigo-procedimientos-civiles": "cpcpue",
    "puebla/ley-organica-poder-judicial": "lopjpue",
    "puebla/ley-aranceles-abogados": "laranpue",
}


def avisos_de(filas):
    """filas: lista de (tipo, numero, numero_int, texto). Devuelve lista de avisos."""
    avisos = []
    vacios = [n for t, n, ni, tx in filas if not (tx or "").strip()]
    if vacios:
        avisos.append(f"texto vacío: {', '.join(vacios)}")
    repetidos = [n for n, c in Counter(n for t, n, ni, tx in filas).items() if c > 1]
    if repetidos:
        avisos.append(f"número repetido: {', '.join(repetidos)}")
    nums = sorted({ni for t, n, ni, tx in filas if t == "articulo" and ni is not None})
    if nums:
        faltan = sorted(set(range(nums[0], nums[-1] + 1)) - set(nums))
        if faltan:
            avisos.append(f"salto en numeración (faltan): {', '.join(map(str, faltan))}")
    return avisos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB_DEFECTO)
    args = ap.parse_args()

    con = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    resumen = {}
    for ley_id, clave in MAPA.items():
        fila = con.execute("SELECT id, url_fuente, ultima_reforma, sha256 FROM leyes WHERE clave=?",
                           (clave,)).fetchone()
        if not fila:
            print(f"!! {ley_id}: clave {clave} no está en {args.db}")
            continue
        lid, url, reforma, sha = fila
        rows = con.execute(
            "SELECT tipo, numero, numero_int, libro, titulo, capitulo, texto "
            "FROM articulos WHERE ley_id=? ORDER BY orden", (lid,)).fetchall()
        datos = [{"libro": r[3], "titulo": r[4], "capitulo": r[5], "articulo": r[1], "texto": r[6]}
                 for r in rows]
        destino = RAIZ / "datos" / f"{ley_id}.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        av = avisos_de([(r[0], r[1], r[2], r[6]) for r in rows])
        resumen[ley_id] = {
            "clave_b_leyes": clave, "total": len(datos),
            "articulos": sum(r[0] == "articulo" for r in rows),
            "transitorios": sum(r[0] == "transitorio" for r in rows),
            "url_fuente": url, "ultima_reforma": reforma, "sha256_pdf": sha, "avisos": av,
        }
        print(f"{ley_id}: {len(datos)} registros -> {destino.relative_to(RAIZ)}")
        for a in av:
            print(f"   aviso: {a}")
    print(json.dumps(resumen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
