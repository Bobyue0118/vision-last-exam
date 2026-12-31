#!/usr/bin/env bash
# Reference oracle for art-kumihimo-marudai-001.
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"

cat <<'EOF' > "$workspace/answer.json"
{
  "matches": {
    "clip_01": "cord_M",
    "clip_02": "cord_D",
    "clip_03": "cord_P",
    "clip_04": "cord_A",
    "clip_05": "cord_K",
    "clip_06": "cord_G",
    "clip_07": "cord_R",
    "clip_08": "cord_I",
    "clip_09": "cord_C",
    "clip_10": "cord_N"
  }
}
EOF
