#!/usr/bin/env bash
# Reference oracle for art-canadian-smocking-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "relief_N",
    "clip_02": "relief_F",
    "clip_03": "relief_Q",
    "clip_04": "relief_C",
    "clip_05": "relief_K",
    "clip_06": "relief_H",
    "clip_07": "relief_R",
    "clip_08": "relief_B",
    "clip_09": "relief_M",
    "clip_10": "relief_E"
  }
}
EOF
