#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{"triples": [[1, 3, 21], [3, 16, 7], [4, 8, 9], [5, 22, 20], [6, 2, 18], [8, 5, 2], [9, 9, 4], [11, 13, 14], [12, 11, 16], [14, 6, 11], [15, 19, 1], [17, 4, 5], [18, 18, 17], [19, 12, 8], [20, 14, 3], [21, 20, 13], [22, 15, 19], [23, 7, 22]]}
EOF
