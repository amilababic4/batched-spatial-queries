#!/usr/bin/env bash
set -euo pipefail

folder="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd -- "$folder/../.." && pwd)"
build="${PSI_BUILD_DIR:-$HOME/prs-psi-next}"
rezim="${1:-demo}"
if [[ "$rezim" != demo && "$rezim" != study ]]; then
  printf 'Upotreba: bash %s [demo|study] [izlazni-direktorij] [direktorij-studije]\n' "$0" >&2
  exit 2
fi
izlaz="${2:-$HOME/psi-${rezim}-$(date +%Y%m%d-%H%M%S-%N)}"
studija="${3:-$folder/rezultati_nove_psi_verzije}"

if [[ "$rezim" == demo && ! -r "$studija/odluka.json" ]]; then
  printf 'Nedostaje odluka.json u %s. Prvo pokreni režim study ili navedi folder studije.\n' "$studija" >&2
  exit 2
fi
cmake -S "$repo" -B "$build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=g++-14 -DP07_PROFILE_MARKERS=OFF
cmake --build "$build" --parallel 2 --target psi_seq_next testovi testovi_psi_seq_opt psi_seq_opt
ctest --test-dir "$build" --output-on-failure
argumenti=()
if [[ "$rezim" == demo ]]; then argumenti+=(--study-dir "$studija"); fi
exec python3 "$folder/psi_studija.py" "$rezim" --binary "$build/psi_seq_next" --out "$izlaz" "${argumenti[@]}"
