#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"predictions": ["tails", "heads", "tails", "tails", "heads", "heads", "heads", "tails", "tails"]}' > "$workspace/answer.json"
