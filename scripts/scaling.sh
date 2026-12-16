#!/usr/bin/env bash
# Estudio de scaling. Uso:
#   ./scripts/scaling.sh
#   CONFIGS="1x1 1x4 1x8 2x4 4x4" N=512 STEPS=200 ./scripts/scaling.sh
# Variables: N, STEPS, OUT, CONFIGS (lista PxT) o P_VALUES/T_VALUES.
set -euo pipefail
cd "$(dirname "$0")/.."

N="${N:-512}"
STEPS="${STEPS:-200}"
OUT="${OUT:--1}"
CONFIGS="${CONFIGS:-}"
P_VALUES="${P_VALUES:-1 2 4 8}"
T_VALUES="${T_VALUES:-1 2 4 8}"

mkdir -p results
CSV="results/scaling_$(date +%Y%m%d_%H%M%S).csv"
echo "P,T,threads,time_loop_s,compute_max_s,comm_max_s,mass0,mass1" > "$CSV"

run_case() {
    local P="$1" T="$2"
    local total=$((P * T))
    echo "== N=$N steps=$STEPS P=$P T=$T (threads totales: $total) =="
    local out
    out=$(OMP_NUM_THREADS="$T" mpirun -np "$P" --bind-to none \
          ./build/gas "$N" "$STEPS" "$T" "$OUT" 2>&1)
    echo "$out"
    local tl cm cc m0 m1
    tl=$(sed -n 's/.*time_loop=\([0-9.]*\).*/\1/p' <<<"$out")
    cm=$(sed -n 's/.*compute_max=\([0-9.]*\).*/\1/p' <<<"$out")
    cc=$(sed -n 's/.*comm_max=\([0-9.]*\).*/\1/p' <<<"$out")
    m0=$(sed -n 's/.*mass0=\([0-9]*\).*/\1/p' <<<"$out")
    m1=$(sed -n 's/.*mass1=\([0-9]*\).*/\1/p' <<<"$out" | head -1)
    echo "$P,$T,$total,$tl,$cm,$cc,$m0,$m1" >> "$CSV"
}

if [[ -n "$CONFIGS" ]]; then
    for cfg in $CONFIGS; do
        if [[ "$cfg" =~ ^([0-9]+)x([0-9]+)$ ]]; then
            run_case "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}"
        else
            echo "Configuración inválida: $cfg (usar PxT, ej. 2x4)" >&2
            exit 1
        fi
    done
else
    for P in $P_VALUES; do
        for T in $T_VALUES; do
            run_case "$P" "$T"
        done
    done
fi

echo "CSV: $CSV"
