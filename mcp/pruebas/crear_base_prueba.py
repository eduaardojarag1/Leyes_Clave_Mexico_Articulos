#!/usr/bin/env python3
"""Crea una base de PRUEBA con el mismo esquema que b_leyes.db y textos ficticios.
Uso: python3 crear_base_prueba.py /ruta/salida.db"""
import pathlib
import sqlite3
import sys

AQUI = pathlib.Path(__file__).resolve().parent
salida = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else AQUI / "prueba.db")
salida.unlink(missing_ok=True)
con = sqlite3.connect(salida)
con.executescript((AQUI.parent / "esquema.sql").read_text(encoding="utf-8"))

leyes = [
    ("pue-seguridad-privada", "Ley de Seguridad Privada del Estado de Puebla (PRUEBA)", "Puebla",
     "administrativa", "Orden Juridico Poblano", "https://ojp.puebla.gob.mx/", "2024-12-31"),
    ("fed-ejemplo-trabajo", "Ley Federal de Ejemplo del Trabajo (PRUEBA)", "Federal",
     "laboral", "Camara de Diputados", "https://www.diputados.gob.mx/", "2025-06-01"),
]
for clave, nombre, ambito, materia, fuente, url, reforma in leyes:
    con.execute("INSERT INTO leyes (clave,nombre,ambito,materia,fuente,url_fuente,ultima_reforma) "
                "VALUES (?,?,?,?,?,?,?)", (clave, nombre, ambito, materia, fuente, url, reforma))

arts = [
    # ley_id, orden, tipo, numero, numero_int, libro, titulo, capitulo, texto, pagina
    (1, 1, "articulo", "1o.", 1, None, "Título Primero", "Capítulo I Disposiciones Generales",
     "Las disposiciones de esta Ley son de orden público y regulan la prestación de servicios de seguridad privada.", 1),
    (1, 2, "articulo", "2", 2, None, "Título Primero", "Capítulo I Disposiciones Generales",
     "Para efectos de esta Ley se entiende por prestador a la persona física o moral autorizada.", 1),
    (1, 3, "articulo", "14", 14, None, "Título Segundo", "Capítulo II De las Autorizaciones",
     "La autorización para prestar servicios de seguridad privada tendrá vigencia de un año y podrá revalidarse.", 4),
    (1, 4, "articulo", "14 Bis", 14, None, "Título Segundo", "Capítulo II De las Autorizaciones",
     "La revalidación deberá solicitarse treinta días hábiles antes del vencimiento de la autorización.", 4),
    (1, 5, "articulo", "15", 15, None, "Título Segundo", "Capítulo III De las Sanciones",
     "Las infracciones a esta Ley se sancionarán con multa, suspensión o revocación de la autorización.", 5),
    (1, 6, "transitorio", "Primero", None, None, None, "Transitorios",
     "La presente Ley entrará en vigor al día siguiente de su publicación en el Periódico Oficial.", 9),
    (2, 1, "articulo", "1o.", 1, "Libro Primero", "Título Primero", "Capítulo Único",
     "Esta Ley rige las relaciones de trabajo y la jornada laboral máxima.", 1),
    (2, 2, "articulo", "74", 74, "Libro Primero", "Título Tercero", "Capítulo II Días de descanso",
     "Son días de descanso obligatorio el primero de enero y el dieciséis de septiembre.", 20),
    (2, 3, "articulo", "74 Bis", 74, "Libro Primero", "Título Tercero", "Capítulo II Días de descanso",
     "El trabajador que labore en día de descanso obligatorio recibirá salario doble por el servicio prestado.", 20),
]
con.executemany("INSERT INTO articulos (ley_id,orden,tipo,numero,numero_int,libro,titulo,capitulo,texto,pagina) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)", arts)
con.commit()
con.close()
print(salida)
