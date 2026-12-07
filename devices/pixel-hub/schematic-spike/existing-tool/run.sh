#!/bin/bash
# usage: run.sh <variant> <outdir>   (needs SKiDL venv python in $PY). Retries seeds until SKiDL's router succeeds.
export PYTHONHASHSEED=0
PY=${PY:-/private/tmp/claude-501/s/503750853450/scratchpad/spike-existing-tool/v/bin/python}
H=$(cd "$(dirname "$0")" && pwd)/hub.py
for sd in 1 2 3 4 5 6 7 8 9 10; do
  if SEED=$sd $PY -W ignore $H "$1" "$2" --sch >"$2.log" 2>&1 && ! grep -q RoutingFailure "$2.log"; then echo "$1: ok with SEED=$sd"; exit 0; fi
  echo "$1: seed $sd routing failure"
done; exit 1
