#!/bin/sh
# Run the P0 question set on Cursor, one new session per question.
# Usage: run_questions.sh <cursor-agent> <plugin-root> <run-dir> <project-dir> [question ids...]
set -u
AGENT="$1"
PLUGIN_ROOT="$2"
RUN_DIR="$3"
PROJECT_DIR="$4"
shift 4
QUESTIONS="$PLUGIN_ROOT/eval/p0/questions.json"
export KB_HOME="$RUN_DIR/kb-home"
# Cursor sessionStart env does not reach the Shell tool. The query skill uses
# KB_PLUGIN_ROOT when it is set, so the runner exports the plugin under test.
export KB_PLUGIN_ROOT="$PLUGIN_ROOT"
mkdir -p "$RUN_DIR/logs"
for id in "$@"; do
  prompt=$(python3 -c "import json,sys; print(next(q['prompt'] for q in json.load(open(sys.argv[1])) if q['id']==sys.argv[2]))" "$QUESTIONS" "$id")
  if [ -s "$RUN_DIR/logs/$id.stream.jsonl" ] && grep -q '"type":"result"' "$RUN_DIR/logs/$id.stream.jsonl"; then
    echo "$id: already done, skip"
    continue
  fi
  start=$(date +%s)
  ( cd "$PROJECT_DIR" && "$AGENT" -p "$prompt" --force --trust --plugin-dir "$PLUGIN_ROOT" --output-format stream-json \
      > "$RUN_DIR/logs/$id.stream.jsonl" 2> "$RUN_DIR/logs/$id.err" )
  code=$?
  echo "$id: exit=$code seconds=$(( $(date +%s) - start ))"
done
