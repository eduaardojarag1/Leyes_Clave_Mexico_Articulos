# Scripts del pipeline

Herramientas para convertir `fuentes/` (PDF) → `texto/` (Markdown) → `datos/` (JSON por artículo).

Pipeline previsto:

1. `extraer_texto.py` — PDF → Markdown limpio con encabezados por libro/título/capítulo
2. `estructurar.py` — Markdown → JSON por artículo
3. `validar.py` — verifica conteo de artículos, jerarquía y JSON bien formado (corre también en CI)
