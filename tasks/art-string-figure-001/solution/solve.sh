#!/usr/bin/env bash
# Reference oracle for art-string-figure-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "figure_K",
    "clip_02": "figure_E",
    "clip_03": "figure_N",
    "clip_04": "figure_B",
    "clip_05": "figure_Q",
    "clip_06": "figure_H",
    "clip_07": "figure_C",
    "clip_08": "figure_P",
    "clip_09": "figure_G",
    "clip_10": "figure_L"
  }
}
EOF
