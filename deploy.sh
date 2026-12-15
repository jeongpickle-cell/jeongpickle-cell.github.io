#!/usr/bin/env bash
# 사이트를 GitHub에 올리고 배포 상태를 확인한다.
# 사용법: ./deploy.sh "커밋 메시지"
set -euo pipefail
cd "$(dirname "$0")"

REPO="jeongpickle-cell/jeongpickle-cell.github.io"
MSG="${1:-새 글 발행}"

python3 build.py

if [ ! -d .git ]; then
  git init -q
  git branch -M main
  git remote add origin "https://github.com/${REPO}.git"
fi

git add -A
if git diff --cached --quiet; then
  echo "변경 없음"
else
  git -c user.name="jeongpickle-cell" -c user.email="jeongpickle-cell@users.noreply.github.com" \
      commit -q -m "$MSG"
fi

git push -u origin main

echo "--- push 완료, Pages 상태 확인"
sleep 5
gh api "repos/${REPO}/pages" --jq '{status, html_url, build_type, source}' 2>&1 || true
