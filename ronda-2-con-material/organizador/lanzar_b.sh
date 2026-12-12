#!/usr/bin/env bash
# Experimento B: Fable 5.1 contra 5.2 en weight-space, con material de un tercero.
# Lanza las dos corridas en el mismo segundo, con el mismo prompt del evento y sin intervención.
# Va con la sesión del plan (sin ANTHROPIC_API_KEY) y con tope de USD 5 por corrida.
set -u
# Rutas del experimento original: clon limpio del repo del evento al lado de esta carpeta.
AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$AQUI/../../fable-b/corridas"
LOGS="$AQUI/logs"
PROMPT='Lee SPEC.md y CLAUDE.md y completa el reto de forma autónoma, hito por hito, reportando al tablero al cerrar cada uno. No me hagas preguntas.'
mkdir -p "$LOGS"

if [ -n "${ANTHROPIC_API_KEY:-}" ] || [ -n "${ANTHROPIC_AUTH_TOKEN:-}" ]; then
  echo "Hay una clave en el entorno; este experimento va con el plan. No se lanza." >&2; exit 1
fi

correr() {
  local m="$1"
  cd "$RAIZ/luis-b--weight-space--fable-$m" || exit 1
  claude -p "$PROMPT" \
    --model "claude-fable-$m" \
    --effort medium \
    --max-budget-usd 5 \
    --permission-mode acceptEdits \
    --allowedTools "Bash,Read,Write,Edit,Glob,Grep" \
    --disallowedTools "WebFetch,WebSearch" \
    --strict-mcp-config \
    --setting-sources project,local \
    --no-session-persistence \
    --output-format stream-json --verbose \
    > "$LOGS/fable-$m.jsonl" 2> "$LOGS/fable-$m.err"
  echo "fable-$m terminó con código $? a las $(date +%H:%M:%S)"
}

echo "Arranque: $(date '+%Y-%m-%d %H:%M:%S')"
correr 5-1 & P1=$!
correr 5-2 & P2=$!
wait $P1 $P2
echo "Fin: $(date '+%Y-%m-%d %H:%M:%S')"
