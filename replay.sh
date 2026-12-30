#!/usr/bin/env bash
# Run from anywhere. Keep the saved plan, logs and simulator untouched.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
cd "$root"
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
unset PYTHONPATH
out="$(mktemp -d "${TMPDIR:-/tmp}/piper-replay.XXXXXXXX")"
echo "Replay directory $out"
echo "Running 5 tasks with 4 CPU workers. Each result appears after 500 trials."
saved="$root/evidence/holdout-fresh"
py="$root/.venv/bin/python"
compatible() {
  "$1" -c 'import sys,mujoco,numpy;sys.exit(not (sys.version_info[:2]==(3,12) and mujoco.__version__=="4.2.0" and numpy.__version__=="2.5.5"))' >/dev/null 2>&1
}
if ! compatible "$py"; then
  py=python3.12
  if ! compatible "$py"; then
    python3.12 -m venv "$out/.venv"
    py="$out/.venv/bin/python"
    "$py" -m pip install --disable-pip-version-check -r requirements.txt -c "$root/evidence/versions.txt"
  fi
fi
"$py" eval/holdout.py --replay "$saved/plan.json" --out "$out/results" --jobs 4
"$py" "$root/verify.py" "$out/results"
diff -qr "$saved" "$out/results"
echo "All replay files match the saved holdout byte for byte."
