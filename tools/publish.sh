#!/usr/bin/env bash
# Build site/public/ and publish it to the gh-pages branch.
#
#   tools/publish.sh              # publish to origin (ai-anant/llm-playbooks)
#   REMOTE=upstream tools/publish.sh
#
# Branch publishing (instead of a Pages Actions workflow) keeps the deploy working
# with a plain `repo`-scoped token and makes the build reproducible offline.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REMOTE="${REMOTE:-origin}"
STAGE="$(mktemp -d /tmp/llm-playbooks-ghp.XXXXXX)"
trap 'rm -rf "$STAGE"' EXIT

cd "$REPO_DIR"
python3 site/build.py

cp -R site/public/. "$STAGE/"
touch "$STAGE/.nojekyll"

cd "$STAGE"
git init -q -b gh-pages
git config user.name "${GIT_AUTHOR_NAME:-llm-playbooks}"
git config user.email "${GIT_AUTHOR_EMAIL:-llm-playbooks@users.noreply.github.com}"
git add -A
git commit -q -m "Publish site build $(date -u +%Y-%m-%dT%H:%M:%SZ)"
git push -qf "$(git -C "$REPO_DIR" remote get-url "$REMOTE")" gh-pages
echo "published to $REMOTE gh-pages"
