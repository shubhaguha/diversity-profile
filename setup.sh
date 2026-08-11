#!/usr/bin/env bash
# Creates a local virtual environment in .venv and installs the app dependencies.
# Usage:
#   ./setup.sh          # runtime dependencies only
#   ./setup.sh --dev    # also install notebook/experiment dependencies
set -euo pipefail

cd "$(dirname "$0")"

REQ="requirements.txt"
if [ "${1:-}" = "--dev" ]; then
    REQ="requirements-dev.txt"
fi

# On Linux requirements.txt takes a prebuilt bounter wheel and nothing is
# compiled. Everywhere else its C extension is built from source: it predates
# clang 16 and gcc 14 (which turned these warnings into errors) and relies on GNU
# inline semantics for rotl32 in murmur3.c, which C99 inline emits no symbol for.
# The app itself is pure Python. bounter is a --dev dependency only, for the
# benchmarks in experiments/, and is compiled unless a prebuilt wheel matches:
# its C sources predate compilers that treat these as errors (gcc >= 14,
# clang >= 16), and rotl32 in murmur3.c needs GNU inline semantics to emit a
# symbol at all. A bounter wheel built before these flags existed installs fine
# and then fails at import, and a cached wheel is reused without rebuilding, so
# the cache is bypassed for it.
export CFLAGS="${CFLAGS:-} -fgnu89-inline -Wno-incompatible-function-pointer-types -Wno-int-conversion -Wno-incompatible-pointer-types"

# The bounter lines carry environment markers, so they are handed over as a
# requirements file; passing them as arguments would not parse. Empty for a
# non-dev install, which pip and uv both accept as a no-op.
bounter_req="$(mktemp)"
trap 'rm -f "$bounter_req"' EXIT
grep '^bounter' "$REQ" > "$bounter_req" || true

if command -v uv >/dev/null 2>&1; then
    uv venv --allow-existing --python "$(cat .python-version)" .venv
    uv pip install --python .venv/bin/python --no-cache -r "$bounter_req"
    uv pip install --python .venv/bin/python -r "$REQ"
else
    if ! python3 -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 10) else 1)'; then
        echo "Warning: python3 is not 3.10; the pinned dependency versions may not have wheels for it." >&2
    fi
    python3 -m venv .venv
    .venv/bin/python -m pip install --upgrade pip
    .venv/bin/python -m pip install --no-cache-dir -r "$bounter_req"
    .venv/bin/python -m pip install -r "$REQ"
fi

echo
echo "Done. Start the app with:"
echo "    source .venv/bin/activate && streamlit run diversity_profile.py"
