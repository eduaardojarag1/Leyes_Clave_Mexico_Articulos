# MCP de Leyes Clave México

Conecta tu base `b_leyes.db` a **cualquier IA que hable MCP** (Claude Code, claude.ai, Claude Desktop, Gemini CLI, Kimi CLI…). La IA consulta tu base **solo cuando se lo pides**. Cita el texto exacto del artículo en vez de "recordarlo".

```
                    ┌── Opción A: LOCAL (stdio) ── servidor_local.py ──► /root/bases/b_leyes.db
 Tu IA con MCP ─────┤        (en tu Debian; gratis; datos siempre al día)
                    └── Opción B: NUBE (HTTP) ──── Worker Cloudflare ──► D1 (copia de b_leyes.db)
                             (desde claude.ai, celular, cualquier lugar)   ▲
                                                                           └─ sincronizar_d1.sh
```

Las dos opciones dan **las mismas 6 herramientas**, todas de **solo lectura**:

| Herramienta | Para qué |
|---|---|
| `listar_leyes` | Catálogo: clave, ámbito, materia, última reforma, nº de artículos |
| `obtener_articulo` | Texto exacto de un artículo + cita lista (`'14'`, `'74 Bis'`, `'1o.'`, `'Artículo 14'`) |
| `buscar` | Búsqueda de texto completo (FTS5, ignora acentos), con fragmento resaltado |
| `obtener_rango` | Varios artículos seguidos (leer un capítulo) |
| `estructura_ley` | Índice: libros, títulos y capítulos con su rango de artículos |
| `consulta_sql` | SELECT libre para análisis (máx. 200 filas; escrituras bloqueadas) |

---

## Opción A — Local en tu Debian (empieza aquí)

```bash
cd ~/Leyes_Clave_Mexico_Articulos/mcp
pip install "mcp>=1.2"            # sirve la 1.x o la 2.x
LEYES_DB=/root/bases/b_leyes.db python3 servidor_local.py   # debe quedarse esperando: Ctrl+C
```

La base se abre en modo `mode=ro` + `PRAGMA query_only`: aunque una IA lo intentara, **no puede modificarla**.

### Conectarlo a cada IA

**Claude Code**
```bash
claude mcp add leyes --scope user -e LEYES_DB=/root/bases/b_leyes.db \
  -- python3 /root/Leyes_Clave_Mexico_Articulos/mcp/servidor_local.py
claude mcp list        # debe salir "leyes: ✓ Connected"
```

**Gemini CLI**: en `~/.gemini/settings.json`:
```json
{
  "mcpServers": {
    "leyes": {
      "command": "python3",
      "args": ["/root/Leyes_Clave_Mexico_Articulos/mcp/servidor_local.py"],
      "env": { "LEYES_DB": "/root/bases/b_leyes.db" }
    }
  }
}
```
Dentro de Gemini, `/mcp` muestra si conectó.

**Kimi CLI / Claude Desktop / otros**: usan el mismo bloque `mcpServers` de arriba en su archivo de configuración MCP. En Kimi, revisa `kimi mcp --help` o su documentación para saber dónde va el archivo en tu versión.

> Ajusta las rutas si clonaste el repo en otro lugar.

---

## Opción B — En la nube (Cloudflare Workers + D1)

Para usarlo desde **claude.ai**, el celular o cualquier máquina, sin que tu Debian esté prendido. A tu volumen entra en el plan gratuito de Cloudflare.

### 1. Crear la base D1 y desplegar (una sola vez)
```bash
cd ~/Leyes_Clave_Mexico_Articulos/mcp/worker
npm install
npx wrangler login
npx wrangler d1 create leyes        # copia el database_id a wrangler.toml
openssl rand -hex 32                # este es tu token; guárdalo en tu gestor de contraseñas
npx wrangler secret put MCP_TOKEN   # pega el token
npx wrangler deploy                 # te da https://leyes-mexico-mcp.<tu-cuenta>.workers.dev
```

### 2. Subir tus datos (y cada vez que cargues leyes nuevas)
```bash
cd ~/Leyes_Clave_Mexico_Articulos/mcp
./sincronizar_d1.sh                 # exporta b_leyes.db → D1 y muestra el conteo
```
Puedes encadenarlo al final de tu script de carga, o ponerlo en cron.

### 3. Conectarlo a cada IA

Tu URL MCP es: `https://leyes-mexico-mcp.<tu-cuenta>.workers.dev/mcp/<TOKEN>`

| IA | Cómo |
|---|---|
| **claude.ai / Claude Desktop / app móvil** | Configuración → Conectores → *Agregar conector personalizado* → pega la URL |
| **Claude Code** | `claude mcp add --transport http leyes --scope user "<URL>"` |
| **Gemini CLI** | en `mcpServers`: `"leyes": { "httpUrl": "<URL>" }` |
| **Kimi CLI y otros** | Agrégalo como servidor MCP de tipo HTTP / *streamable-http* con la URL |

Los clientes que permiten encabezados también aceptan `POST /mcp` con `Authorization: Bearer <TOKEN>`.

> 🔐 **La URL con el token es una contraseña.** No la pegues en chats ni la subas a GitHub. Si se filtra: `npx wrangler secret put MCP_TOKEN` con uno nuevo y vuelve a conectar tus IAs.

---

## Cómo pedirle cosas a tu IA

- "Usa **leyes** y dame el texto exacto del artículo 14 de la Ley de Seguridad Privada, con su cita."
- "Busca en **leyes** todo lo que diga sobre revalidación de autorizaciones y hazme una tabla en Excel."
- "Con **leyes**, arma un Word que resuma el Capítulo II de esa ley citando cada artículo."
- "Usa `consulta_sql` para decirme cuántos artículos tiene cada ley y cuál tiene la reforma más reciente."

## Pruebas

```bash
# Servidor local (crea su propia base de prueba con tu mismo esquema)
python3 -m pytest pruebas -q

# Worker: carga la base de prueba en D1 local, levanta el Worker y pruébalo
python3 pruebas/crear_base_prueba.py /tmp/prueba.db
python3 exportar_a_d1.py /tmp/prueba.db /tmp/d1.sql
cd worker && npx wrangler d1 execute leyes --local --file /tmp/d1.sql
echo 'MCP_TOKEN=token-de-prueba-local-123456789' > .dev.vars
npx wrangler dev &   # y en otra terminal:
npm test
```

## Archivos

| Archivo | Qué es |
|---|---|
| `esquema.sql` | Esquema de `b_leyes.db` (tablas, FTS5, triggers, vista) |
| `servidor_local.py` | Servidor MCP por stdio (Opción A) |
| `exportar_a_d1.py` | SQLite → `.sql` idempotente para D1 (reconstruye el índice FTS5) |
| `sincronizar_d1.sh` | Exporta y sube a D1 en un paso |
| `worker/` | Servidor MCP remoto (Opción B): `src/index.js` protocolo + auth, `src/herramientas.js` consultas |
| `pruebas/` | Base de prueba ficticia + pruebas del servidor local |
