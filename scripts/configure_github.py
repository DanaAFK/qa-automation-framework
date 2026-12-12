"""Replace GitHub username placeholders in README.md."""

import sys
from pathlib import Path

if len(sys.argv) != 2:
    print("Usage: python scripts/configure_github.py <github-username>")
    sys.exit(1)

username = sys.argv[1].strip()
if not username:
    print("GitHub username must not be empty")
    sys.exit(1)

readme = Path(__file__).resolve().parent.parent / "README.md"
text = readme.read_text(encoding="utf-8")
updated = text.replace("YOUR_GITHUB_USERNAME", username)

if updated == text:
    print("No placeholders found")
else:
    readme.write_text(updated, encoding="utf-8")
    print(f"Updated README.md for {username}")
