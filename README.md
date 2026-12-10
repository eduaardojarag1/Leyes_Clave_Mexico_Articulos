# Leyes Clave México — Artículos

Corpus legal estructurado y versionado de leyes mexicanas vigentes, basado en la Cámara de Diputados, el Periódico Oficial del Estado de Puebla y fuentes verificables. Proyecto de **Factor Clave Analytics**.

## ¿Qué es esto?

No es un archivo de PDFs: es una **base de datos legal versionada**. Cada ley existe en tres capas:

| Capa | Carpeta | ¿Para quién? | ¿Se edita? |
|------|---------|--------------|------------|
| Fuente oficial | `fuentes/` | Evidencia (PDF del Periódico Oficial) | **Nunca** |
| Texto limpio | `texto/` | Lectura humana, diffs de reformas | Solo con nueva versión oficial |
| Datos estructurados | `datos/` | Máquinas: RAG, búsquedas, análisis | Se regenera desde `texto/` |

## Estructura

```
├── fuentes/          PDFs originales oficiales (inmutables)
│   └── puebla/<ley>/
├── texto/            Markdown limpio por ley
│   └── puebla/<ley>.md
├── datos/            JSON por artículo: {libro, título, capítulo, artículo, texto}
│   └── puebla/<ley>.json
├── meta/
│   ├── catalogo.json Catálogo maestro (vigencia, materia, reformas)
│   └── reformas/     Un JSON por reforma detectada
├── scripts/          Pipeline: PDF → texto → JSON + validadores
└── mcp/              Servidor MCP: conecta la base a Claude, Gemini, Kimi… (ver mcp/README.md)
```

## Consultarla desde cualquier IA (MCP)

`mcp/` expone `b_leyes.db` como servidor MCP de solo lectura: local por stdio o en la nube con Cloudflare Workers + D1. Instrucciones en [`mcp/README.md`](mcp/README.md).

## Nomenclatura

- IDs en minúsculas con guiones: `puebla/codigo-civil`
- Jurisdicciones: `puebla/`, `federal/` (cuando se agreguen)
- Los tags de git marcan cortes de vigencia: `corte-2026-12` = la ley tal como estaba en esa fecha

## Flujo ante una reforma

1. Bajar el PDF oficial nuevo a `fuentes/<jurisdiccion>/<ley>/` (sin borrar el anterior)
2. Actualizar `texto/<ley>.md` — el diff de git muestra exactamente qué cambió
3. Regenerar `datos/<ley>.json` con el script
4. Registrar la reforma en `meta/reformas/` y actualizar `meta/catalogo.json`
5. Commit + tag de corte

## Estado del corpus

Ver `meta/catalogo.json` para la lista completa con vigencias y fechas.
