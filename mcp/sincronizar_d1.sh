#!/usr/bin/env bash
# Sube b_leyes.db completa a Cloudflare D1 (reemplaza lo que haya).
# Córrelo en el Debian después de cada corrida de carga, o por cron.
#   ./sincronizar_d1.sh                       (usa /root/bases/b_leyes.db)
#   LEYES_DB=/otra/ruta.db ./sincronizar_d1.sh
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
DB="${LEYES_DB:-/root/bases/b_leyes.db}"
SQL="$(mktemp --suffix=.sql)"
trap 'rm -f "$SQL"' EXIT

sqlite3 "$DB" "PRAGMA integrity_check;" | grep -qx ok || { echo "La base no pasa integrity_check" >&2; exit 1; }
python3 "$AQUI/exportar_a_d1.py" "$DB" "$SQL"
cd "$AQUI/worker"
npx wrangler d1 execute leyes --remote --file "$SQL" -y
npx wrangler d1 execute leyes --remote --command \
  "SELECT (SELECT count(*) FROM leyes) AS leyes, (SELECT count(*) FROM articulos) AS articulos"
