#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <github-username> [repository-name]"
    echo "Example: $0 octocat qa-automation-framework"
    exit 1
fi

USERNAME="$1"
REPOSITORY="${2:-qa-automation-framework}"

case "$USERNAME" in
    YOUR_GITHUB_USERNAME|ВАШ_USERNAME|your_username|username|your-username)
        echo "Error: replace the placeholder with your real GitHub username."
        echo "Example: $0 DanaAFK qa-automation-framework"
        exit 1
        ;;
esac

if [[ ! "$USERNAME" =~ ^[A-Za-z0-9]([A-Za-z0-9-]{0,37}[A-Za-z0-9])?$ ]]; then
    echo "Error: invalid GitHub username: $USERNAME"
    echo "Use your real username, for example: DanaAFK"
    exit 1
fi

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

REPOSITORY_URL="https://github.com/${USERNAME}/${REPOSITORY}"
REMOTE_URL="${REPOSITORY_URL}.git"

HTTP_STATUS="$(curl -s -o /dev/null -w '%{http_code}' "$REPOSITORY_URL" || true)"
if [[ "$HTTP_STATUS" == "404" ]]; then
    echo "Error: repository not found: $REPOSITORY_URL"
    echo
    echo "Create it first:"
    echo "  1. Open https://github.com/new"
    echo "  2. Repository name: $REPOSITORY"
    echo "  3. Visibility: Public"
    echo "  4. Do not add README, .gitignore or a license."
    echo "  5. Click Create repository, then run this command again."
    exit 1
fi

if [[ "$HTTP_STATUS" != "200" ]]; then
    echo "Warning: could not confirm the repository (HTTP ${HTTP_STATUS:-unknown})."
    echo "Continuing; the push will show the exact error if something is wrong."
fi

if git remote get-url origin >/dev/null 2>&1; then
    git remote set-url origin "$REMOTE_URL"
else
    git remote add origin "$REMOTE_URL"
fi

echo "Origin set to: $(git remote get-url origin)"
echo "Pushing main and develop..."

if ! git push -u origin main develop; then
    echo
    echo "Push failed. Authenticate to GitHub first:"
    echo "  PyCharm: Git -> GitHub -> Log In"
    echo "  or:     brew install gh && gh auth login"
    echo "  or:     create a personal access token and use it as the password"
    exit 1
fi

cat <<'EOF'

Done. Next steps in GitHub:
1. Settings -> Actions -> General -> Workflow permissions: Read and write.
2. Settings -> Pages -> Deploy from a branch: gh-pages / root.
3. Actions -> CI: wait for the first green run.
4. Open Settings -> Branches and protect main with Lint, Tests, Validate containers.
EOF
