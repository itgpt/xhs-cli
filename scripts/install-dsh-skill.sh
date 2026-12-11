#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DSH_HOME="${DSH_HOME:-$HOME/.dsh}"
DEST="$DSH_HOME/skills/xhs-cli"

mkdir -p "$DEST/scripts"
cp "$ROOT/SKILL.md" "$DEST/SKILL.md"

cat > "$DEST/scripts/xhs-cli" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
if command -v xhs-cli >/dev/null 2>&1; then
  exec xhs-cli "$@"
fi
if [ -x "$HOME/.local/bin/xhs-cli" ]; then
  exec "$HOME/.local/bin/xhs-cli" "$@"
fi
if command -v xhs >/dev/null 2>&1; then
  exec xhs "$@"
fi
echo "xhs-cli not found; install with: pipx install /home/hyh/code/xhs-cli" >&2
exit 127
EOF
chmod +x "$DEST/scripts/xhs-cli"

# Remove the previous skill name to avoid duplicate triggers.
rm -rf "$DSH_HOME/skills/spider-xhs-cli"

echo "Installed dsh skill: $DEST"
echo "Verify: $DEST/scripts/xhs-cli --version"
echo "If dsh does not see it immediately, reload skills or restart the dsh profile."
