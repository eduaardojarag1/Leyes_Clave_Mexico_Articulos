"""Pruebas del servidor MCP local contra una base de prueba. Correr: python3 -m pytest pruebas"""
import asyncio
import importlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys

import pytest

AQUI = pathlib.Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def srv(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "prueba.db"
    subprocess.run([sys.executable, str(AQUI / "crear_base_prueba.py"), str(db)], check=True)
    os.environ["LEYES_DB"] = str(db)
    sys.path.insert(0, str(AQUI.parent))
    import servidor_local
    importlib.reload(servidor_local)
    servidor_local.DB_PATH_PRUEBA = db
    return servidor_local


def test_listar(srv):
    r = srv.listar_leyes()
    assert {x["clave"] for x in r} == {"pue-seguridad-privada", "fed-ejemplo-trabajo"}
    assert srv.listar_leyes(ambito="puebla")[0]["articulos"] == 6


def test_articulo_simple_y_ordinal(srv):
    assert srv.obtener_articulo("pue-seguridad-privada", "14")["numero"] == "14"
    assert srv.obtener_articulo("Seguridad Privada", "Artículo 1")["numero"] == "1o."
    assert srv.obtener_articulo("seguridad privada", "1o")["numero"] == "1o."


def test_articulo_bis(srv):
    a = srv.obtener_articulo("trabajo", "74 bis")
    assert a["numero"] == "74 Bis" and "salario doble" in a["texto"]
    assert "Art. 74 Bis" in a["cita"] and "2025-06-01" in a["cita"]


def test_articulo_inexistente_y_ley_ambigua(srv):
    assert "candidatos" in srv.obtener_articulo("trabajo", "74 Ter")
    r = srv.obtener_articulo("PRUEBA", "1")
    assert "candidatas" in r and len(r["candidatas"]) == 2


def test_buscar_sin_acentos_y_frase(srv):
    r = srv.buscar("revalidacion")  # sin acento debe encontrar 'revalidación'
    assert r["resultados"][0]["numero"] == "14 Bis"
    assert srv.buscar("descanso obligatorio", modo="frase", ley="trabajo")["total"] == 2
    assert srv.buscar('autorización" OR (')["total"] >= 1  # entrada rara no rompe FTS


def test_rango_y_estructura(srv):
    r = srv.obtener_rango("seguridad privada", "2", "15")
    assert [a["numero"] for a in r["articulos"]] == ["2", "14", "14 Bis", "15"]
    idx = srv.estructura_ley("seguridad privada")["indice"]
    assert idx[1]["desde"] == "14" and idx[1]["hasta"] == "14 Bis"


def test_sql_solo_lectura(srv):
    assert srv.consulta_sql("SELECT count(*) FROM articulos")["filas"] == [[9]]
    for malo in ["DELETE FROM articulos", "SELECT 1; DROP TABLE leyes",
                 "WITH x AS (SELECT 1) DELETE FROM leyes", "PRAGMA table_info(leyes)"]:
        assert "error" in srv.consulta_sql(malo)
    # aunque se colara algo, la conexión es de solo lectura
    with srv.conectar() as con, pytest.raises(sqlite3.OperationalError):
        con.execute("DELETE FROM articulos")


def test_protocolo_mcp_stdio(srv):
    """Arranca el servidor como lo haría Claude/Gemini/Kimi y llama una herramienta por MCP."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def main():
        params = StdioServerParameters(command=sys.executable,
                                       args=[str(AQUI.parent / "servidor_local.py")],
                                       env={**os.environ})
        async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            nombres = {t.name for t in (await s.list_tools()).tools}
            res = await s.call_tool("obtener_articulo", {"ley": "trabajo", "numero": "74 Bis"})
            return nombres, json.loads(res.content[0].text)

    nombres, art = asyncio.run(main())
    assert nombres == {"listar_leyes", "obtener_articulo", "buscar", "obtener_rango",
                       "estructura_ley", "consulta_sql"}
    assert art["numero"] == "74 Bis"
