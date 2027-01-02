#!/bin/bash
# replay.sh OUTDIR [TOOL ...]
set -eu
cd "$(dirname "$0")/.."
out=${1:?Usage: harness/replay.sh OUTDIR [TOOL ...]}
shift
if (( $# == 0 )); then
    set -- bashback bashback+opts cau homebound takeback turnback undoturn unwreck
fi
mkdir -p "$out"
for tool in "$@"; do
    docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
        --pids-limit 800 -v "$PWD/harness:/harness:ro" -v "$PWD/recordings:/recordings:ro" \
        "${IMAGE:-undotest}" python3 /harness/replay_codex.py "$tool" /recordings \
        > "$out/$tool.json" 2> "$out/$tool.err"
done
