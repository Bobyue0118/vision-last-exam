#!/usr/bin/env bash
# Reference oracle for art-damascus-forging-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "patch_K",
    "clip_02": "patch_E",
    "clip_03": "patch_N",
    "clip_04": "patch_B",
    "clip_05": "patch_Q",
    "clip_06": "patch_H",
    "clip_07": "patch_C",
    "clip_08": "patch_P",
    "clip_09": "patch_G",
    "clip_10": "patch_L"
  }
}
EOF
