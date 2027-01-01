#!/usr/bin/env bash
# Runs the NanoBear presets through the real Lumiverse and RisuAI code.
#
# It downloads a fresh copy of each app (shallow clone, so it always tests the
# latest version), copies the test files in, and runs the apps' own test runners.
# Needs: git, bun (https://bun.sh), node 20+ and pnpm. Takes a few minutes the first time.
#
#   scripts/verify/run.sh              both apps
#   scripts/verify/run.sh lumiverse    just one
#   scripts/verify/run.sh risuai
#
# Set WORK=/some/folder to keep the downloads between runs (default: a temp folder).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
WORK="${WORK:-$(mktemp -d)}"
TARGET="${1:-all}"
export NANOBEAR_ROOT="$ROOT"

python3 "$ROOT/scripts/build.py" --check   # the files being tested must match the Nanook source

fetch() { # name url
  if [ -d "$WORK/$1/.git" ]; then git -C "$WORK/$1" pull -q --ff-only; else git clone -q --depth 1 "$2" "$WORK/$1"; fi
  echo "$1 @ $(git -C "$WORK/$1" rev-parse --short HEAD)"
}

if [ "$TARGET" = all ] || [ "$TARGET" = lumiverse ]; then
  fetch Lumiverse https://github.com/prolix-oc/Lumiverse.git
  (cd "$WORK/Lumiverse" && bun install --frozen-lockfile >/dev/null &&
    cp "$HERE/lumiverse.test.ts" src/services/nanobear-verify.test.ts &&
    bun test src/services/nanobear-verify.test.ts)
fi

if [ "$TARGET" = all ] || [ "$TARGET" = risuai ]; then
  fetch RisuAI https://github.com/kwaroran/RisuAI.git
  # --dangerouslyIgnoreUnhandledErrors: RisuAI's modules start background effects while loading in a
  # headless test; they log errors that have nothing to do with the preset. Failed checks still fail the run.
  (cd "$WORK/RisuAI" && pnpm install --frozen-lockfile --ignore-scripts >/dev/null &&
    cp "$HERE/risuai.test.ts" src/ts/process/nanobear-verify.test.ts &&
    npx vitest run src/ts/process/nanobear-verify.test.ts --dangerouslyIgnoreUnhandledErrors --silent --reporter=verbose)
fi
echo "All requested checks passed."
