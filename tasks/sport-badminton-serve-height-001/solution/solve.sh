#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"predictions": ["high", "no_call", "high", "high", "no_call", "high", "no_call", "no_call", "high"]}' > "$workspace/answer.json"
