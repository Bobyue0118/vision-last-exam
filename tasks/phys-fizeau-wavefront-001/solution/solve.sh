#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat <<'EOF' > "$workspace/answer.json"
{
  "mirrors": {
    "mirror_01": {
      "aberration": "astigmatism_90",
      "pv_nm": 506.27,
      "defect_xy": [
        156.4,
        342.7
      ]
    },
    "mirror_02": {
      "aberration": "coma_x",
      "pv_nm": 383.03,
      "defect_xy": [
        358.2,
        162.6
      ]
    },
    "mirror_03": {
      "aberration": "defocus_pos",
      "pv_nm": 426.04,
      "defect_xy": [
        164.8,
        158.3
      ]
    },
    "mirror_04": {
      "aberration": "trefoil_x",
      "pv_nm": 549.54,
      "defect_xy": [
        362.5,
        336.8
      ]
    },
    "mirror_05": {
      "aberration": "defocus_neg",
      "pv_nm": 366.26,
      "defect_xy": [
        142.6,
        308.9
      ]
    },
    "mirror_06": {
      "aberration": "astigmatism_0",
      "pv_nm": 530.78,
      "defect_xy": [
        334.3,
        148.2
      ]
    }
  }
}
EOF
