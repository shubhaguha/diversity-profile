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
# A bounter wheel built before these flags existed is still importable-looking
# but fails at import with a missing rotl32, and a cached wheel is reused without
# rebuilding — so the cache is bypassed wherever bounter is actually compiled.
export CFLAGS="${CFLAGS:-} -fgnu89-inline -Wno-incompatible-function-pointer-types -Wno-int-conversion -Wno-incompatible-pointer-types"

# The bounter lines carry environment markers, so they are handed over as a
# requirements file; passing them as arguments would not parse.
bounter_req="$(mktemp)"
trap 'rm -f "$bounter_req"' EXIT
grep '^bounter' requirements.txt > "$bounter_req"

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
