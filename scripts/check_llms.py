"""Check the files that AI agents read, after `npm run build`.

    python3 -I scripts/check_llms.py [build-dir]

It fails when:
- /llms.txt or /llms-full.txt is missing;
- a link in llms.txt, or in any page's Markdown copy, points at a Markdown
  file on this site that the build did not make (an agent would get a 404);
- a page in llms.txt has no description, or only a heading word such as
  "Overview" for one;
- the Markdown still carries heading anchors or base64 images, which
  plugins/llms-txt/clean-markdown.js removes.
"""

import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

SITE = "https://docs.ohc.network"
LINK = re.compile(re.escape(SITE) + r"(/[^\s)\"'>]*?\.md)(?=[#?)\s\"'>]|$)")
ENTRY = re.compile(r"^- \[([^\]]+)\]\(([^)]+)\)(?::\s*(.*))?$")
WEAK = {"", "overview", "definition"}


def main(argv):
    build = Path(argv[0] if argv else "build")
    errors = []

    llms, full = build / "llms.txt", build / "llms-full.txt"
    for f in (llms, full):
        if not f.is_file():
            errors.append(f"{f} is missing")
    if errors:
        return report(errors)

    pages = [p for p in build.rglob("*.md") if build / "ml" not in p.parents]
    sources = [llms, *pages]

    broken = {}
    for src in sources:
        text = src.read_text(encoding="utf-8")
        for match in LINK.finditer(text):
            path = urlsplit(match.group(1)).path
            if not (build / path.lstrip("/")).is_file():
                broken.setdefault(path, set()).add(str(src.relative_to(build)))
        if "Direct link to" in text:
            errors.append(f"{src.relative_to(build)}: heading anchors left in the Markdown")
        if "data:image/" in text:
            errors.append(f"{src.relative_to(build)}: a base64 image left in the Markdown")
    for path, where in sorted(broken.items()):
        errors.append(f"{SITE}{path} does not exist; linked from {', '.join(sorted(where)[:3])}")

    entries = 0
    for line in llms.read_text(encoding="utf-8").splitlines():
        m = ENTRY.match(line)
        # The home page is llms.txt's own root link, which never has one.
        if not m or not m.group(2).startswith(SITE) or m.group(2) == f"{SITE}/index.md":
            continue
        entries += 1
        if (m.group(3) or "").strip().lower() in WEAK:
            errors.append(f"llms.txt: {m.group(1)} ({m.group(2)}) has no real description")
    if entries < 100:
        errors.append(f"llms.txt lists only {entries} pages")

    if not errors:
        print(f"llms.txt: {entries} pages; {len(pages)} Markdown pages; every link resolves.")
    return report(errors)


def report(errors):
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
