#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
printf '%s\n' '{"predictions": ["clear", "clear", "smash", "clear", "smash", "clear", "clear", "smash", "clear", "clear", "smash", "smash", "clear", "smash", "clear", "smash", "clear", "clear", "smash", "smash", "smash", "smash"]}' > "$workspace/answer.json"
