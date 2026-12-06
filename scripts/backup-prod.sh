#!/usr/bin/env bash
set -euo pipefail

BACKUP_ROOT="${1:-/var/backups/docueval}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
TARGET_DIR="${BACKUP_ROOT}/${TIMESTAMP}"

mkdir -p "${TARGET_DIR}"

echo "[1/2] Backing up docueval_data persistent Docker volume..."
docker run --rm \
  -v docueval_docueval_data:/source:ro \
  -v "${TARGET_DIR}":/backup \
  alpine tar czf /backup/docueval_data.tar.gz -C /source .

echo "[2/2] Retaining last 7 backups..."
ls -1dt "${BACKUP_ROOT}"/*/ 2>/dev/null | tail -n +8 | xargs -r rm -rf

echo "[OK] Backup created at ${TARGET_DIR}/docueval_data.tar.gz"
