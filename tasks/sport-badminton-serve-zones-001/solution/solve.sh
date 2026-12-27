#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"zones":[4,4,1,4,1,1,1,1,4,3,3,4,1,4,1,1,4,5,1,4]}' > "$workspace/answer.json"
