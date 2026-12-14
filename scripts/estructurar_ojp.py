#!/usr/bin/env python3
"""PDF del Orden Jurídico Poblano -> JSON por artículo (formato de datos/<jurisdiccion>/<ley>.json).

Usa `pdftotext` (poppler). El índice CONTENIDO del propio PDF da la lista de artículos
esperada; el texto se separa guiándose por esa lista, y al final se compara.

Quita: encabezados y números de página, notas al pie de reformas ("144 Párrafo reformado…")
y las llamadas a esas notas al final de las líneas ("accesorios.144").
Se detiene en el primer TRANSITORIO(S): los transitorios no se guardan como artículos.

Uso: python3 scripts/estructurar_ojp.py <archivo.pdf> <salida.json>
     (imprime un resumen y avisos de validación; código de salida 1 si no cuadra con el índice)
"""
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter

ORDINALES = ("Bis Ter Quater Quáter Quinquies Sexies Septies Octies Nonies Decies Undecies Duodecies "
             "Terdecies Quaterdecies Quinquiesdecies Sexiesdecies Sedecies Septiesdecies "
             "Octiesdecies Noniesdecies Vicies").split()
ORD_RE = "|".join(sorted(ORDINALES, key=len, reverse=True))
ART_RE = re.compile(
    rf"^(?-i:ART[ÍI]CULO|Art[íi]culo)\s+(\d+)\s*(?:(?:[°º]|o(?![a-z]))\.?)?(?:\s*({ORD_RE})(?![a-záéíóú])|(\s*-\s*|\s*)([A-ZÑ])(?=\d|\s|\.|$))?\s*(.*)$", re.I)
NIVELES = ("LIBRO", "TÍTULO", "CAPÍTULO", "SECCIÓN")
ENC_RE = re.compile(r"^(LIBRO|T[ÍI]TULO|CAP[ÍI]TULO|SECCI[ÓO]N)[\s_]+\S", re.I)
INDICE_RE = re.compile(r"\.{3,}\s*\d+\s*$", re.M)
NOTA_RE = re.compile(
    r"^\d{1,4}\s*(Art[íi]culo|P[áa]rrafo|Fracci[óo]n|Inciso|Apartado|Denominaci[óo]n|T[íi]tulo|"
    r"Cap[íi]tulo|Secci[óo]n|Libro|Se\s|El\s|La\s|Los\s|Las\s|Fe\s|[ÚU]ltimo|Primer|Segund|Tercer|"
    r"Cuart|Quint|Sext|Nota|Reformad|Adicionad|Derogad|Mediante|Por\s|Numeral|Definici|Rubro|"
    r"Ep[íi]grafe|Encabezado|Texto|Lo\s|Sub|Disposici|Precepto|Anexo|Tabla|Cuota|Tarifa)", re.I)
NOTA_LINEA_RE = re.compile(r"(reformad|adicionad|derogad|publicad|[Ff]e de erratas)")
FIN_RE = re.compile(r"^(ART[ÍI]CULOS?\s+)?TRANSITORIOS?\b")
FRACCION_RE = re.compile(r"^([IVXLC]+\.|[a-zñ]\)|\d+\.\s|[A-Z]\.\s|[IVXLC]+\s*[-–]\s)")


def norm_id(num, ordinal, letra=None):
    if letra:
        return f"{int(num)}-{letra.upper()}"
    return f"{int(num)} {ordinal.capitalize().replace('á', 'a')}" if ordinal else str(int(num))


def es_mayusculas(s):
    letras = [c for c in s if c.isalpha()]
    return bool(letras) and all(not c.islower() for c in letras)


def limpiar_encabezado(s):
    s = s.replace("_", " ")
    s = re.sub(r"\s*\d{1,4}$", "", s)          # llamada a nota al pie
    return re.sub(r"\s+", " ", s).strip()


def extraer(pdf):
    raw = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, "-"], capture_output=True, check=True).stdout
    return unicodedata.normalize("NFC", raw.decode("utf-8"))


def reformas(paginas):
    """Fechas de la tabla REFORMAS (primeras páginas) -> la más reciente, ISO."""
    meses = dict(ene=1, feb=2, mar=3, abr=4, may=5, jun=6, jul=7, ago=8, sep=9, oct=10, nov=11, dic=12)
    fechas = []
    for p in paginas:
        if "CONTENIDO" in p:
            break
        for d, m, a in re.findall(r"\b(\d{1,2})/([a-z]{3})/(\d{4})\b", p, re.I):
            if m.lower() in meses:
                fechas.append(f"{a}-{meses[m.lower()]:02d}-{int(d):02d}")
    return max(fechas) if fechas else None


def indice(paginas):
    arts = []
    for p in paginas:
        for ln in p.splitlines():
            ln = ln.strip()
            if INDICE_RE.search(ln):
                m = ART_RE.match(re.sub(r"\.{3,}.*$", "", ln).strip())
                if m:
                    arts.append(norm_id(m.group(1), m.group(2), m.group(4)))
    return arts


def lineas_cuerpo(paginas, titulo_pag, notas):
    """Líneas del cuerpo sin encabezados, números de página ni notas al pie.
    Las notas al pie se guardan en `notas` ({"144": "Párrafo reformado…"})."""
    salida = []
    ultima = None

    def nota(x):
        nonlocal ultima
        m = re.match(r"(\d{1,4})\s*(.*)", x)
        if m and NOTA_RE.match(x):
            ultima = m.group(1)
            notas[ultima] = m.group(2)
        elif ultima:
            notas[ultima] += " " + x

    for p in paginas:
        bloques, actual = [], []
        for ln in p.split("\n"):
            if ln.strip():
                actual.append(ln.strip())
            elif actual:
                bloques.append(actual)
                actual = []
        if actual:
            bloques.append(actual)
        en_notas = False
        for b in bloques:
            b = [x for x in b if not re.fullmatch(r"\d{1,4}", x) and not re.search(r"\.{5,}", x)
                 and x not in titulo_pag and x != "Orden Jurídico Poblano"]
            if not b:
                continue
            if NOTA_RE.match(b[0]) and salida:
                en_notas = True
            if en_notas:
                for x in b:
                    nota(x)
                continue
            # Notas al pie que quedaron pegadas al texto, sin renglón en blanco.
            for x in b:
                if NOTA_RE.match(x) and NOTA_LINEA_RE.search(x):
                    nota(x)
                else:
                    ultima = None
                    salida.append(x)
    return salida


def estructurar(pdf):
    texto = extraer(pdf)
    paginas = texto.split("\f")
    esperados = indice(paginas)
    # Encabezado de página: la línea que más se repite (aparte de "Orden Jurídico Poblano").
    cuenta = Counter(ln.strip() for p in paginas for ln in p.splitlines()[:6] if ln.strip())
    titulo_pag = {ln for ln, n in cuenta.items() if n >= max(3, len(paginas) // 4) and not re.fullmatch(r"\d+", ln)}
    # El cuerpo empieza después de la última página con renglones del índice.
    ultima_indice = max((i for i, p in enumerate(paginas) if INDICE_RE.search(p)), default=-1)
    notas = {}
    lineas = lineas_cuerpo(paginas[ultima_indice + 1:], titulo_pag, notas)

    largos = sorted(len(x) for x in lineas)
    ancho = largos[int(len(largos) * 0.9)] if largos else 70
    pend = list(esperados)
    arts, actual = [], None
    jer = {n: None for n in NIVELES}
    enc_activo = None  # nivel cuyo nombre se sigue completando
    i = 0
    while i < len(lineas):
        ln = lineas[i]
        if FIN_RE.match(ln) and arts:
            break
        m = ART_RE.match(ln)
        if m:
            aid = norm_id(m.group(1), m.group(2), m.group(4))
            resto0 = m.group(5) or ""
            if m.group(4) and "-" not in m.group(3) and pend and aid not in pend[:8]:
                # "Artículo 12 A los…": la letra es texto, no parte del número.
                aid, resto0 = norm_id(m.group(1), None), m.group(4) + resto0
            if re.match(r"[a-zñáéíóú]", resto0.lstrip(" .-")):
                m = None  # "Artículo 81 de esta Ley…": es una cita, no un encabezado
        if m:
            llamada = None
            if pend and aid not in pend[:8] and not m.group(2) and not m.group(4):
                # "Artículo 515" = artículo 5 + llamada a la nota 15: probar cortes del número.
                num = m.group(1)
                for k in range(len(num) - 1, 0, -1):
                    if num[:k] in pend[:8]:
                        aid, llamada = num[:k], num[k:]
                        break
            vistos = {a["articulo"] for a in arts}
            if esperados and not pend and aid in vistos:
                break  # ya están todos los del índice: esto es un transitorio
            ok = (aid in pend[:8]) if pend else (aid not in vistos)
            if ok:
                if pend:
                    pend = pend[pend.index(aid) + 1:]
                resto = re.sub(r"^[\s.\-–—:]+", "", resto0)
                mn = re.match(r"^(\d{1,4})\s*(?=[A-ZÁÉÍÓÚ]|$)", resto)  # llamada a nota tras el número
                if mn:
                    llamada, resto = mn.group(1), resto[mn.end():]
                actual = {"libro": jer["LIBRO"], "titulo": jer["TÍTULO"],
                          "capitulo": jer["CAPÍTULO"] if not jer["SECCIÓN"] else f'{jer["CAPÍTULO"] or ""} {jer["SECCIÓN"]}'.strip(),
                          "articulo": aid, "lineas": [resto] if resto else [], "llamada": llamada}
                arts.append(actual)
                enc_activo = None
                i += 1
                continue
        e = ENC_RE.match(ln)
        if e and es_mayusculas(ln) and len(ln) < 160:
            nivel = sin_acento(e.group(1).upper())
            jer[nivel] = limpiar_encabezado(ln)
            for n in NIVELES[NIVELES.index(nivel) + 1:]:
                jer[n] = None
            enc_activo = nivel
            i += 1
            continue
        if enc_activo and es_mayusculas(ln) and len(ln) < 160:
            jer[enc_activo] = limpiar_encabezado(f"{jer[enc_activo]} {ln}")
            i += 1
            continue
        enc_activo = None
        if actual is not None:
            actual["lineas"].append(ln)
        i += 1

    for a in arts:
        a["texto"] = unir(a.pop("lineas"), ancho)
        # Como en el resto del corpus: la nota de reforma del artículo va al final, "Nota: …".
        llamada = a.pop("llamada")
        if llamada and llamada in notas:
            a["texto"] = (a["texto"] + "\nNota: " + re.sub(r"\s+", " ", notas[llamada]).strip()).strip()
        if a["capitulo"] == "":
            a["capitulo"] = None
    return arts, esperados, reformas(paginas)


def sin_acento(s):
    return {"TITULO": "TÍTULO", "CAPITULO": "CAPÍTULO", "SECCION": "SECCIÓN"}.get(
        "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"), s)


def unir(lineas, ancho):
    parrafos, prev = [], None
    for ln in lineas:
        ln = re.sub(r"([.;:,)]\s?|\b[yoe])\d{1,4}$", lambda m: m.group(1).rstrip(), ln)  # llamada a nota al final del renglón
        if prev is None:
            parrafos.append(ln)
        elif FRACCION_RE.match(ln) or (re.search(r"[.:;]$", prev) and len(prev) < ancho * 0.8):
            parrafos.append(ln)
        else:
            parrafos[-1] = parrafos[-1] + " " + ln
        prev = ln
    return "\n".join(re.sub(r"\s+", " ", p).strip() for p in parrafos).strip()


def main():
    pdf, salida = sys.argv[1], sys.argv[2]
    arts, esperados, ult = estructurar(pdf)
    ids = [a["articulo"] for a in arts]
    faltan = [x for x in esperados if x not in ids]
    sobran = [x for x in ids if esperados and x not in esperados]
    vacios = [a["articulo"] for a in arts if not a["texto"]]
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(arts, f, ensure_ascii=False, indent=1)
    print(json.dumps({"pdf": pdf.rsplit("/", 1)[-1], "articulos": len(arts), "indice": len(esperados),
                      "ultima_reforma": ult, "faltan": faltan[:15], "n_faltan": len(faltan),
                      "sobran": sobran[:15], "vacios": vacios[:15]}, ensure_ascii=False))
    sys.exit(1 if faltan or sobran or vacios or not arts else 0)


if __name__ == "__main__":
    main()
