#!/usr/bin/env bash
# ============================================================================
#  indexnow.sh — AVISAR A BING/YANDEX DE LO QUE ACABA DE CAMBIAR
# ============================================================================
#  Palabra de 👑 Pedro, 28-12-2026: «enciéndelo» (la pieza estaba en la FICHA
#  como propuesta desde el 20-11: «avisa a los buscadores de las páginas nuevas;
#  no necesita cuenta ni dinero, sí su sí porque manda datos a terceros»).
#
#  QUÉ HACE: manda a https://api.indexnow.org/indexnow la lista de URL que
#  cambiaron en el último commit (las que están en `sitio/`), con la clave que
#  ya vive en el repo. Responde 200/202 si lo acepta.
#  Uso:  bash indexnow.sh                 → lo que cambió en el último commit
#        bash indexnow.sh URL [URL...]    → esas URL a mano
#        bash indexnow.sh --seco          → enseña qué mandaría, sin mandarlo
#  NO es crítico: si falla, lo dice y sale 0 (no tumba una publicación).
# ============================================================================
set -uo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
BASE="https://taller.dantehef.dev"
SECO=0; URLS=()
for a in "$@"; do
  case "$a" in
    --seco) SECO=1 ;;
    *) URLS+=("$a") ;;
  esac
done

CLAVE_FIC=$(ls "$AQUI"/sitio/*.txt 2>/dev/null | head -1)
[ -n "${CLAVE_FIC:-}" ] || { echo "   · IndexNow: no encuentro la clave en sitio/ (no aviso)"; exit 0; }
CLAVE="$(tr -d '[:space:]' < "$CLAVE_FIC")"

if [ "${#URLS[@]}" -eq 0 ]; then
  # las páginas de `sitio/` que cambiaron en el último commit
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    rel="${f#sitio/}"
    case "$rel" in
      index.html) URLS+=("$BASE/") ;;
      *.html)     URLS+=("$BASE/$rel") ;;
    esac
  done < <(git -C "$AQUI" diff --name-only HEAD^ HEAD -- sitio 2>/dev/null | sort)
fi
if [ "${#URLS[@]}" -eq 0 ]; then
  echo "   · IndexNow: ninguna página cambiada en el último commit (no aviso)"
  exit 0
fi

JSON="$(python3 - "$CLAVE" "$BASE/$CLAVE.txt" "${URLS[@]}" <<'PY'
import json,sys
clave,keyloc=sys.argv[1],sys.argv[2]
print(json.dumps({"host":"taller.dantehef.dev","key":clave,"keyLocation":keyloc,
                  "urlList":sys.argv[3:]},ensure_ascii=False))
PY
)"
if [ "$SECO" = 1 ]; then
  echo "   · IndexNow (seco) mandaría ${#URLS[@]} URL:"; printf '       %s\n' "${URLS[@]}"; exit 0
fi
COD=$(printf '%s' "$JSON" | curl -sS -m 30 -o /dev/null -w '%{http_code}' \
  -X POST "https://api.indexnow.org/indexnow" \
  -H "Content-Type: application/json; charset=utf-8" --data-binary @- 2>/dev/null || echo 000)
case "$COD" in
  200|202) echo "   ✅ IndexNow: avisado de ${#URLS[@]} URL ($COD)" ;;
  *)       echo "   ⚠️  IndexNow contestó $COD (no es crítico; la publicación sigue)" ;;
esac
exit 0
