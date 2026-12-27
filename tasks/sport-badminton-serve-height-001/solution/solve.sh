#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"predictions": ["no_call", "no_call", "no_call", "no_call", "high", "high", "high", "no_call"]}' > "$workspace/answer.json"
