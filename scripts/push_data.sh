#!/usr/bin/env bash
# Push generated data to the data repo.
# Called by cron after the collector runs.

set -euo pipefail

DATA_DIR="/home/user/documents/code/python/trending-linux-packages-data"
SOURCE_DIR="/home/user/documents/code/python/trending-linux-packages"

# Generate latest data
echo "=== Running collector ==="
cd "$SOURCE_DIR"
OUTPUT_DIR="$DATA_DIR" python3 src/collector.py

# Commit and push
echo "=== Pushing to data repo ==="
cd "$DATA_DIR"
git add -A
if git diff --cached --quiet; then
    echo "No changes to commit."
else
    git commit -m "chore: auto-update trending packages data"
    git push origin main --force
    echo "Pushed successfully."
fi
