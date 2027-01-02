#!/bin/bash
# go.sh OUTDIR THREADS TOOL ...
set -eu
cd "$(dirname "$0")/.."
if (( $# < 3 )); then
    echo "Usage: harness/go.sh OUTDIR THREADS TOOL ..." >&2
    exit 2
fi
out=$1
threads=$2
shift 2
mkdir -p "$out"
pids=()
status=0
wait_batch() {
    for pid in "${pids[@]}"; do
        wait "$pid" || status=1
    done
    pids=()
}
for tool in "$@"; do
    docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges \
        --pids-limit 800 -e "CLI_TIMEOUT=${CLI_TIMEOUT:-60}" -e "SCOPED_USER_UNDO=${SCOPED_USER_UNDO:-0}" \
        -e "FIXTURE_ROOT=${FIXTURE_ROOT:-/tmp/h}" \
        -v "$PWD/harness:/harness:ro" "${IMAGE:-undotest}" \
        python3 -I /harness/run.py "$tool" "$threads" "${ONLY:-}" \
        > "$out/$tool.json" 2> "$out/$tool.err" &
    pids+=("$!")
    if (( ${#pids[@]} == 4 )); then
        wait_batch
    fi
done
if (( ${#pids[@]} )); then
    wait_batch
fi
exit "$status"
