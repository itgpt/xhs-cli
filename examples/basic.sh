#!/usr/bin/env bash
set -euo pipefail

# Read-only quick tour. Run `xhs-cli login` first.

xhs-cli status
xhs-cli whoami

xhs-cli search notes "旅行" --limit 5
xhs-cli search users "旅行"
xhs-cli search topics "旅行"
xhs-cli feed hot -c travel --limit 5

# Use the short index from the previous listing.
xhs-cli read 1
xhs-cli comments 1 --limit 5
