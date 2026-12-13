#!/usr/bin/env bash
# SHT-İHA LLM study - local models through Ollama (no API, no keys). Works on the Mac and on Linux (gtu-dsa).
#
#   bash run_local.sh test                  # offline tests (no model)
#   bash run_local.sh check  gemma4:26b     # 2 calls: does the regulation fit the context window? how fast?
#   bash run_local.sh pilot  gemma4:26b     # 40 questions x 2 conditions  -> results/pilot_<model>.jsonl
#   bash run_local.sh main   gemma4:26b     # 400 questions x 2 conditions -> results/main_<model>.jsonl
#   bash run_local.sh repeat gemma4:26b     # 100 questions x 2 conditions x 3 seeds -> results/repeat_<model>.jsonl
#   bash run_local.sh analyze               # results/summary_main.md (+ graded CSV)
#
# Every run is resumable: stop with Ctrl-C and run the same line again.
# Second Ollama server (e.g. the second GPU on gtu-dsa):  OLLAMA_URL=http://127.0.0.1:11435 bash run_local.sh main <model>
# Planned models: gemma4:26b, qwen3.6:35b, gpt-oss:20b, and (closed book only, 8k context)
# hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q4_K_M
set -euo pipefail
cd "$(dirname "$0")"
STEP="${1:-}"
MODEL="${2:-}"
SAFE="$(echo "$MODEL" | tr '/:' '__')"
OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434}"
export OLLAMA_HOST="${OLLAMA_URL#http://}"          # so the `ollama` CLI talks to the same server
mkdir -p results logs

PY=python3
$PY - <<'PY'
import sys
if sys.version_info < (3, 9):
    sys.exit(f"Python 3.9+ needed (found {sys.version.split()[0]})")
PY

need_model () {
  if [ -z "$MODEL" ]; then echo "give a model, e.g.: bash run_local.sh $STEP gemma4:26b"; exit 1; fi
  if ! command -v ollama >/dev/null 2>&1; then echo "Ollama is not installed (https://ollama.com/download)"; exit 1; fi
  if ! curl -s -m 3 "$OLLAMA_URL/api/version" >/dev/null; then
    if [ "$OLLAMA_URL" = "http://localhost:11434" ]; then
      echo "starting the Ollama server ..."; (ollama serve >logs/ollama_serve.log 2>&1 &); sleep 5
    else
      echo "no Ollama server at $OLLAMA_URL - start it first (see CLAUDE.md)"; exit 1
    fi
  fi
  if ! ollama list | awk '{print $1}' | grep -qx "$MODEL"; then
    FREE_GB=$(df -Pk "$HOME" 2>/dev/null | awk 'NR==2{print int($4/1048576)}')
    if [ -n "$FREE_GB" ] && [ "$FREE_GB" -lt 30 ] && [ "${FORCE_PULL:-0}" != "1" ]; then
      echo "model $MODEL is not on this computer and only ${FREE_GB} GB of disk is free (these models need 14-24 GB"
      echo "plus room for the system). Free some space or remove a model you no longer need (ollama rm <name>)."
      echo "To download anyway: FORCE_PULL=1 bash run_local.sh $STEP $MODEL"
      exit 1
    fi
    echo "model $MODEL is not on this computer; free disk: ${FREE_GB:-?} GB. Downloading it now (Ctrl-C to cancel) ..."
    ollama pull "$MODEL"
  fi
}

run () {  # keep a Mac awake while running (no-op on Linux)
  if command -v caffeinate >/dev/null 2>&1; then caffeinate -dimsu "$@"; else "$@"; fi
}

case "$STEP" in
  check)
    need_model
    run $PY -m shtieval.runner check --model "$MODEL" --base-url "$OLLAMA_URL" 2>&1 | tee -a "logs/check_${SAFE}.log" ;;
  pilot)
    need_model
    run $PY -m shtieval.runner run --model "$MODEL" --base-url "$OLLAMA_URL" --n 40 --out "results/pilot_${SAFE}.jsonl" \
      --every 5 2>&1 | tee -a "logs/pilot_${SAFE}.log"
    $PY -m shtieval.analyze --results "results/pilot_${SAFE}.jsonl" --out "results/summary_pilot_${SAFE}.md" >/dev/null
    echo "summary: results/summary_pilot_${SAFE}.md" ;;
  main)
    need_model
    run $PY -m shtieval.runner run --model "$MODEL" --base-url "$OLLAMA_URL" --out "results/main_${SAFE}.jsonl" \
      --every 20 2>&1 | tee -a "logs/main_${SAFE}.log"
    $PY -m shtieval.analyze --results "results/main_*.jsonl" --out results/summary_main.md >/dev/null
    echo "summary: results/summary_main.md" ;;
  repeat)
    need_model
    run $PY -m shtieval.runner run --model "$MODEL" --base-url "$OLLAMA_URL" --n 100 --reps 3 \
      --out "results/repeat_${SAFE}.jsonl" --every 20 2>&1 | tee -a "logs/repeat_${SAFE}.log"
    $PY -m shtieval.analyze --results "results/repeat_*.jsonl" --out results/summary_repeat.md >/dev/null
    echo "summary: results/summary_repeat.md" ;;
  analyze)
    $PY -m shtieval.analyze --results "results/main_*.jsonl" --out results/summary_main.md >/dev/null
    echo "summary: results/summary_main.md" ;;
  test)
    $PY tests/test_all.py ;;
  *)
    sed -n '2,14p' "$0"; exit 1 ;;
esac
