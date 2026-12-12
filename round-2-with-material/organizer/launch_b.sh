#!/usr/bin/env bash
# Round 2: Fable 5.1 vs 5.2 on weight-space, with third-party material.
# Launches both runs in the same second, with the event's prompt and no intervention.
# Runs on the Claude plan session (no ANTHROPIC_API_KEY) with a USD 5 cap per run.
# The prompt is the event's own, in Spanish, verbatim.
set -u
# Original layout: a clean clone of the event repo (with the two runs created by its harness) next to this folder.
HERE="$(cd "$(dirname "$0")" && pwd)"
RUNS="$HERE/../../fable-b/corridas"
LOGS="$HERE/logs"
PROMPT='Lee SPEC.md y CLAUDE.md y completa el reto de forma autónoma, hito por hito, reportando al tablero al cerrar cada uno. No me hagas preguntas.'
mkdir -p "$LOGS"

if [ -n "${ANTHROPIC_API_KEY:-}" ] || [ -n "${ANTHROPIC_AUTH_TOKEN:-}" ]; then
  echo "An API key is set in the environment; this experiment runs on the plan. Not launching." >&2; exit 1
fi

run() {
  local m="$1"
  cd "$RUNS/luis-b--weight-space--fable-$m" || exit 1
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
  echo "fable-$m finished with code $? at $(date +%H:%M:%S)"
}

echo "Start: $(date '+%Y-%m-%d %H:%M:%S')"
run 5-1 & P1=$!
run 5-2 & P2=$!
wait $P1 $P2
echo "End: $(date '+%Y-%m-%d %H:%M:%S')"
