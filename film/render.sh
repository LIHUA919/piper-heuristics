#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONNOUSERSITE=1
unset PYTHONPATH
export PIPER_ROOT="$root"
job="${1:-all}"
case "$job" in
  all|check|placed|active|arrange|markers|earbud|cube|social|breakdown) ;;
  *) echo "Unknown clip $job" >&2; exit 2 ;;
esac
mkdir -p film/build film/traces film/preview
out="$(mktemp -d "$root/film/build/export.XXXXXXXX")"
export FILM_OUT="$out" SOCIAL_OUT="$out" FILM_THREADS=3 FILM_CACHE=0
echo "Output directory $out"
python3.12 -m venv film/.venv
py="$root/film/.venv/bin/python"
"$py" -m pip install --disable-pip-version-check -r requirements.txt -c evidence/versions.txt -r film/requirements.txt
"$py" verify.py
"$py" film/fetch.py
c++ -std=c++17 -O3 -ffast-math -fPIC -shared -pthread film/raster.cpp -o film/build/raster.so
"$py" film/capture.py
case "$job" in
  check) "$py" film/smoke.py ;;
  all)
    "$py" film/episodes.py
    "$py" film/social.py
    "$py" film/breakdown.py
    "$py" film/posters.py ;;
  social) "$py" film/social.py ;;
  breakdown) "$py" film/breakdown.py ;;
  *) "$py" film/episodes.py "$job" ;;
esac
