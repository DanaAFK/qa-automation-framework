"""Check relative links in README, CHANGELOG and docs."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [
    ROOT / "README.md",
    ROOT / "CHANGELOG.md",
    *sorted((ROOT / "docs").rglob("*.md")),
]

missing: list[str] = []
checked = 0

for markdown in FILES:
    text = markdown.read_text(encoding="utf-8")
    for link in re.findall(r"\]\(([^)]+)\)", text):
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = (markdown.parent / link.split("#", maxsplit=1)[0]).resolve()
        checked += 1
        if not target.exists():
            missing.append(f"{markdown.relative_to(ROOT)} -> {link}")

if missing:
    print("Missing relative links:")
    for item in missing:
        print(f"  - {item}")
    sys.exit(1)

print(f"Documentation links OK ({checked} checked in {len(FILES)} files)")
