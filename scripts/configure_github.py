"""Replace GitHub username placeholders in README.md."""

import re
import sys
from pathlib import Path

PLACEHOLDERS = ("YOUR_GITHUB_USERNAME", "ВАШ_USERNAME")
INVALID_USERNAMES = {
    "your_github_username",
    "ваш_username",
    "username",
    "your-username",
    "<username>",
}
USERNAME_PATTERN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main() -> None:
    if len(sys.argv) != 2:
        fail("Usage: python scripts/configure_github.py <github-username>")

    username = sys.argv[1].strip()
    if not username:
        fail("GitHub username must not be empty")

    if (
        username.casefold() in INVALID_USERNAMES
        or USERNAME_PATTERN.fullmatch(username) is None
    ):
        fail(
            f"Invalid GitHub username: {username!r}. "
            "Use your real username, for example: DanaAFK"
        )

    readme = Path(__file__).resolve().parent.parent / "README.md"
    text = readme.read_text(encoding="utf-8")

    replacements = 0
    for placeholder in PLACEHOLDERS:
        count = text.count(placeholder)
        if count:
            text = text.replace(placeholder, username)
            replacements += count

    if not replacements:
        if f"github.com/{username}/" in text:
            print(f"README.md is already configured for {username}")
        else:
            print("No placeholders found")
        return

    readme.write_text(text, encoding="utf-8")
    print(f"Updated README.md for {username} ({replacements} replacements)")


if __name__ == "__main__":
    main()
