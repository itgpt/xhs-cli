#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-4.2.0}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

(
  cd "$WORK"
  npm pack "crypto-js@$VERSION" --silent
  tar -xzf crypto-js-*.tgz
)

DEST="$ROOT/src/xhs_utils/node_modules/crypto-js"
rm -rf "$DEST"
mkdir -p "$DEST"
cp -r "$WORK/package/." "$DEST/"

printf 'Bundled crypto-js %s into %s\n' "$VERSION" "$DEST"
