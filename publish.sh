#!/usr/bin/env bash
# Publish this folder to GitHub Pages. Safe to run after each data update.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="${PENDING_CONFIRM_REPO:-jobao123/pending-confirm}"
BRANCH="${PENDING_CONFIRM_BRANCH:-main}"
cd "$DIR"

if ! gh auth status -h github.com >/dev/null 2>&1; then
  echo "GitHub CLI 未登录。先在本机执行: gh auth login --hostname github.com --git-protocol https --skip-ssh-key" >&2
  exit 1
fi

if [[ -f export.py && -f questions-source.json ]]; then
  python3 export.py
fi

if [[ ! -d .git ]]; then
  git init -b "$BRANCH"
  git remote add origin "https://github.com/${REPO}.git" 2>/dev/null || git remote set-url origin "https://github.com/${REPO}.git"
fi

# keep only site files in this repo
git add index.html _headers README.md publish.sh data.json export.py .nojekyll .gitignore
git add -u
if git diff --cached --quiet; then
  echo "没有要发布的改动。"
  exit 0
fi
git -c user.name="dr eggbot v2" -c user.email="eggbot@local" commit -m "pending-confirm: $(date +%Y-%m-%dT%H:%M:%S%z)"
git push -u origin "$BRANCH"

# ensure Pages is on (idempotent)
gh api -X POST "repos/${REPO}/pages" -f "build_type=legacy" -f "source[branch]=${BRANCH}" -f "source[path]=/" >/dev/null 2>&1 || true
echo "Page: https://jobao123.github.io/pending-confirm/"
echo "Data: https://jobao123.github.io/pending-confirm/data.json"
