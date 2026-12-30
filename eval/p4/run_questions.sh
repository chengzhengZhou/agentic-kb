#!/bin/sh
# Run the P0 question set on CodeBuddy, one new session per question.
# Usage: run_questions.sh <plugin-root> <run-dir> <project-dir> [question ids...]
set -u
PLUGIN_ROOT="$1"
RUN_DIR="$2"
PROJECT_DIR="$3"
shift 3
QUESTIONS="$PLUGIN_ROOT/eval/p0/questions.json"
export KB_HOME="$RUN_DIR/kb-home"
mkdir -p "$RUN_DIR/logs"
for id in "$@"; do
  prompt=$(python3 -c "import json,sys; print(next(q['prompt'] for q in json.load(open(sys.argv[1])) if q['id']==sys.argv[2]))" "$QUESTIONS" "$id")
  if [ -s "$RUN_DIR/logs/$id.stream.jsonl" ] && grep -q '"type":"result"' "$RUN_DIR/logs/$id.stream.jsonl"; then
    echo "$id: already done, skip"
    continue
  fi
  start=$(date +%s)
  ( cd "$PROJECT_DIR" && codebuddy -p "$prompt" -y --plugin-dir "$PLUGIN_ROOT" --output-format stream-json --verbose \
      > "$RUN_DIR/logs/$id.stream.jsonl" 2> "$RUN_DIR/logs/$id.err" )
  code=$?
  echo "$id: exit=$code seconds=$(( $(date +%s) - start ))"
done
