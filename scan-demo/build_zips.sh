#!/usr/bin/env bash
set -euo pipefail

# Agent Registry requires SKILL.md directly at the root of the ZIP archive.
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${ROOT_DIR}/scan-demo/dist"
mkdir -p "${OUT_DIR}"

rm -f "${OUT_DIR}/safe-skill.zip" "${OUT_DIR}/risky-skill.zip"

(cd "${ROOT_DIR}/.agents/skills/data-analysis-guard" && zip -r "${OUT_DIR}/safe-skill.zip" .)

if [[ -d "${ROOT_DIR}/scan-demo/risky-skill-sample" ]]; then
  (cd "${ROOT_DIR}/scan-demo/risky-skill-sample" && zip -r "${OUT_DIR}/risky-skill.zip" .)
fi

echo "Built ZIP packages:"
ls -lh "${OUT_DIR}"/*.zip
