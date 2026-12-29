#!/usr/bin/env bash
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{"replays": [
  {"frames":[35,88,24,56,84,47,34,8,77,63],"call":"out"},
  {"frames":[20,87,25,4,86,50,22,1,17,18],"call":"in"},
  {"frames":[70,19,71,54,42,60,55,2,68,58],"call":"in"},
  {"frames":[65,9,100,80,61,21,52,57,67,28],"call":"out"},
  {"frames":[15,26,72,51,11,59,31,46,95,92],"call":"in"},
  {"frames":[48,91,16,78,39,10,89,29,83,73],"call":"out"},
  {"frames":[99,96,82,45,74,3,98,76,14,6],"call":"in"},
  {"frames":[97,38,69,49,37,44,53,94,33,30],"call":"in"},
  {"frames":[93,27,75,36,12,5,43,64,7,62],"call":"in"},
  {"frames":[85,13,40,66,81,32,23,79,90,41],"call":"out"}
]}
EOF
