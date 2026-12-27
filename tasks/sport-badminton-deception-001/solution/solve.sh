#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"predictions": ["feint", "direct", "direct", "feint", "feint", "feint", "direct", "direct", "feint", "direct"]}' > "$workspace/answer.json"
