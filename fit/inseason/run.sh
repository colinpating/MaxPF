#!/usr/bin/env bash
# Run from the repository root. Use a different scratch directory per variant.
set -euo pipefail
: "${RAW:?local nflverse cache}" "${WORK:?external scratch directory}" "${T:?weekly trade panels}"
: "${SFQB:?paired peer books}" "${Y:?young QB calibration cache}" "${LATEST:?matching MaxPF roster snapshot}"
case "$(realpath "$WORK")/" in "$PWD"/*) echo "Keep scratch panels outside git"; exit 2;; esac
mkdir -p "$WORK"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
if (( ${SCHEDULE_ONLY:-0} + ${INSEASON_SHAPE:-0} + ${INSEASON_LOCAL:-0} + ${INSEASON_RETURNS:-0} > 1 )); then
    echo "Choose one diagnostic per directory"
    exit 2
fi
for step in baseline events model; do
    python -m "fit.inseason.$step"
    python -m "fit.inseason.$step" --today
done
python -m fit.inseason.folds
python -m fit.inseason.prices
python -m fit.inseason.report
if [[ ${SCHEDULE_ONLY:-0} != 1 ]]; then
    python -m fit.inseason.checkpoints
    python -m fit.inseason.shadow "$LATEST"
fi
python -m fit.inseason.clock
if [[ ${INSEASON_LOCAL:-0} == 1 || ${INSEASON_RETURNS:-0} == 1 ]]; then
    : "${ROLE_WORK:?reconciled decisions}" "${SHAPE_WORK:?broad shape decisions}"
    python -m fit.inseason.support
fi
