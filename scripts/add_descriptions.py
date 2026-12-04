"""Give every docs page a `description:` in its front matter.

The description is the page's summary for search engines (meta description,
og:description) and for AI agents (each link in /llms.txt). Without one,
Docusaurus falls back to the first line of the page, which for most Care pages
is a heading such as "Definition" or "Overview".

This script drafts a description from the page's own words: the first sentence
of the first paragraph of prose, with Markdown removed. It never overwrites a
description that is already there, so hand-written descriptions are safe.

    python3 -I scripts/add_descriptions.py            # write descriptions
    python3 -I scripts/add_descriptions.py --check    # list pages without one (exit 1)
    python3 -I scripts/add_descriptions.py --dry-run  # print what it would write
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC_DIRS = [
    "versioned_docs/version-3.1",
    "versioned_docs/version-3.0",
    "deployments",
    "deployment",
    "contributing",
]
MAX_LEN = 220
ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "Dr.", "No.")


def split_front_matter(text):
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return None, text
    return text[4:end], text[end + 5 :]


def prose_paragraphs(body):
    """Yield paragraphs of plain prose, skipping headings, lists, tables, code,
    admonitions, JSX/HTML blocks, images and MDX imports."""
    lines = body.split("\n")
    i = 0
    para = []
    in_fence = False
    in_admonition = 0
    jsx_depth = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        i += 1
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            para = []
            continue
        if in_fence:
            continue
        if s.startswith(":::"):
            in_admonition = 0 if (in_admonition and s == ":::") else 1
            para = []
            continue
        if in_admonition:
            continue
        if jsx_depth or (s.startswith("<") and not s.startswith("<br")) or s.startswith("{/*"):
            # Skip a JSX/HTML block until a blank line closes it.
            jsx_depth = 0 if not s else 1
            para = []
            continue
        if not s:
            if para:
                yield " ".join(para)
            para = []
            continue
        if re.match(r"^(#|\||[-*+] |\d+\. |>|!\[|import |export |→|<!--)", s):
            if para:
                yield " ".join(para)
            para = []
            continue
        para.append(s)
    if para:
        yield " ".join(para)


def plain_text(md):
    codes = []

    def keep_code(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    t = re.sub(r"`([^`]+)`", keep_code, md)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"__(.+?)__", r"\1", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
    t = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"\1", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], t)
    t = t.replace("\\", "")
    return re.sub(r"\s+", " ", t).strip()


def sentences(text):
    protected = text
    for abbr in ABBREVIATIONS:
        protected = protected.replace(abbr, abbr.replace(".", "\x01"))
    parts = re.split(r"(?:(?<=[.!?])|(?<=[.!?][\"”’']))\s+(?=[A-Z0-9\"“'(])", protected)
    return [p.replace("\x01", ".").strip() for p in parts if p.strip()]


INTRO = re.compile(r"^This (flow|page|guide|playbook) (describes|explains|shows|covers) how ")
DISCLAIMER = re.compile(r"^Note:|applies to deployments in ")


def candidates(body):
    # Concept and flow pages open with a "## Definition" or "## Overview"
    # section; anything above it (a banner, a note) is not the summary.
    m = re.search(r"^## (Overview|Definition)\s*$", body, re.M)
    start = body[m.end():] if m else body
    for para in prose_paragraphs(start):
        text = plain_text(para)
        if len(text) >= 20 and not DISCLAIMER.search(text):
            yield text


def describe(body):
    paras = []
    for text in candidates(body):
        paras.append(text)
        if len(paras) == 3:
            break
    if not paras:
        return None
    # A flow says what it covers in its "This flow describes how…" sentence,
    # which can come after a line of context.
    text = next((p for p in paras if INTRO.match(p)), paras[0])
    sents = sentences(text)
    desc = sents[0]
    for nxt in sents[1:]:
        if len(desc) >= 70 or nxt.endswith(":") or len(desc) + 1 + len(nxt) > MAX_LEN:
            break
        desc = f"{desc} {nxt}"
    desc = re.sub(r" \((see|See) [^)]*\)", "", desc)
    desc = INTRO.sub("How ", desc)
    desc = re.sub(r"^How you (?=[a-z])", "How to ", desc)
    if len(desc) > 240 and 0 < desc.find(": ") < 240:
        desc = desc[: desc.find(": ")] + "."
    if desc.endswith(":"):
        desc = desc[:-1] + "."
    return desc


def doc_files():
    for d in DOC_DIRS:
        for p in sorted((ROOT / d).rglob("*")):
            if p.suffix in (".md", ".mdx") and p.is_file():
                yield p


def main(argv):
    check = "--check" in argv
    dry = "--dry-run" in argv
    missing, written, failed = [], 0, []
    for path in doc_files():
        text = path.read_text(encoding="utf-8")
        fm, body = split_front_matter(text)
        if fm is not None and re.search(r"^description:", fm, re.M):
            continue
        rel = path.relative_to(ROOT)
        if check:
            missing.append(rel)
            continue
        desc = describe(body)
        if not desc:
            failed.append(rel)
            continue
        line = "description: " + json.dumps(desc, ensure_ascii=False)
        if dry:
            print(f"{rel}\t{len(desc)}\t{desc}")
            continue
        new = f"---\n{fm}\n{line}\n---\n{body}" if fm is not None else f"---\n{line}\n---\n\n{text}"
        path.write_text(new, encoding="utf-8")
        written += 1
    if check:
        for rel in missing:
            print(f"{rel}: no description in front matter")
        if missing:
            print(f"\n{len(missing)} page(s) have no description. Add one with:\n"
                  "  python3 -I scripts/add_descriptions.py\n"
                  "then read and improve what it wrote.")
            return 1
        return 0
    for rel in failed:
        print(f"{rel}: could not find a sentence to use; write its description by hand", file=sys.stderr)
    if not dry:
        print(f"Wrote {written} description(s).")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
