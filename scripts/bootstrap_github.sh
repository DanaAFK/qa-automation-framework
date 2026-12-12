#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <github-username> [repository-name]"
    echo "Example: $0 octocat qa-automation-framework"
    exit 1
fi

USERNAME="$1"
REPOSITORY="${2:-qa-automation-framework}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "Error: this directory is not a git repository."
    exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
    echo "Error: the working tree is not clean. Commit or stash changes first."
    exit 1
fi

REMOTE_URL="https://github.com/${USERNAME}/${REPOSITORY}.git"

if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "$REMOTE_URL"
else
    git remote add origin "$REMOTE_URL"
fi

echo "Origin set to: $(git remote get-url origin)"
echo "Pushing main and develop..."
git push -u origin main
git push -u origin develop

cat <<'EOF'

Done. Next steps in GitHub:
1. Settings -> Actions -> General -> Workflow permissions: Read and write.
2. Settings -> Pages -> Deploy from a branch: gh-pages / root.
3. Actions -> CI: wait for the first green run.
4. Open Settings -> Branches and protect main with Lint, Tests, Validate containers.
EOF

