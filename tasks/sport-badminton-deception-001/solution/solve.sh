#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"predictions": ["feint", "feint", "direct", "direct", "direct", "direct", "feint", "direct", "feint", "feint"]}' > "$workspace/answer.json"
