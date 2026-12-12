"""Check that relative links in README.md point to existing files."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"

text = README.read_text(encoding="utf-8")
links = re.findall(r"\]\(([^)]+)\)", text)
missing: list[str] = []

for link in links:
    if link.startswith(("http://", "https://", "#", "mailto:")):
        continue
    target = (ROOT / link.split("#", maxsplit=1)[0]).resolve()
    if not target.exists():
        missing.append(link)

if missing:
    print("Missing relative links:")
    for link in missing:
        print(f"  - {link}")
    sys.exit(1)

print(f"README links OK ({len(links)} checked)")
