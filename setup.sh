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

# bounter 1.2.0 ships no wheels, so its C extension is compiled here. It predates
# clang 16 (which turned these warnings into errors) and relies on GNU inline
# semantics for rotl32 in murmur3.c, which C99 inline does not emit a symbol for.
export CFLAGS="${CFLAGS:-} -fgnu89-inline -Wno-incompatible-function-pointer-types -Wno-int-conversion -Wno-incompatible-pointer-types"

# bounter is built from source first, with the compiler cache bypassed, so a
# wheel built without the flags above can never be reused from a previous run.
if command -v uv >/dev/null 2>&1; then
    uv venv --allow-existing --python "$(cat .python-version)" .venv
    uv pip install --python .venv/bin/python --no-cache "$(grep '^bounter' requirements.txt)"
    uv pip install --python .venv/bin/python -r "$REQ"
else
    if ! python3 -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3, 10) else 1)'; then
        echo "Warning: python3 is not 3.10; the pinned dependency versions may not have wheels for it." >&2
    fi
    python3 -m venv .venv
    .venv/bin/python -m pip install --upgrade pip
    .venv/bin/python -m pip install --no-cache-dir "$(grep '^bounter' requirements.txt)"
    .venv/bin/python -m pip install -r "$REQ"
fi

echo
echo "Done. Start the app with:"
echo "    source .venv/bin/activate && streamlit run diversity_profile.py"
