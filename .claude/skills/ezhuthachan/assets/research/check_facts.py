#!/usr/bin/env python3
"""Check every code fact against the session's checkout.

For each code fact, every piece of its Quote must appear within the lines its
Source cites, give or take SLACK lines. A fact with a Check line (an absence
claim) has its command run again from $S/src, and the command must print
nothing. Runtime and human facts are skipped. Prints one line per fact that
fails or needs a hand check, then a summary. Exits 1 if any fact fails.

This proves the quote is at the lines. It does not prove the claim says only
what the quote shows; read that yourself.

Usage: check_facts.py SESSION_DIR [FACTS_FILE ...] [--slack N]
       (no facts file: SESSION_DIR/facts.md)

What it reads (see "Recording facts" in references/research.md):

  Source: care@ddfd840 care/emr/api/viewsets/encounter.py:135-146, 154; care/emr/resources/base.py:13
  Source: care_fe@5e02f9a src/pages/Encounters/EncounterShow.tsx:100-107; en.json:3618
  Quote: `class StatusChoices(str, Enum):` / `planned = "planned"` ... `unknown = "unknown"`
  Check: `grep -rn "set_facility_identifier" care_fe/src`

- A repository is a folder in $S/src (care, care_fe, docs, a plugin; a folder
  named care_abdm@develop counts as care_abdm). Files after a ";" keep the last
  repository named. Paths are inside the repository; a path written from
  $S/src (care_fe/src/...) also works.
- Older facts are read leniently: a bare file name resolves to the file in the
  folder of the file before it, or to the only file in the checkout with that
  name; "en.json" is care_fe/public/locale/en.json; notes in brackets in a
  Source are ignored; a quote in a code block is read as it stands; a Check
  that fails to run from $S/src is tried again inside each repository.
- Quote pieces: the text in backticks if there is any, otherwise the whole
  quote; either is split into lines, on " / " and on "...". Each piece must be
  somewhere in the cited lines. Whitespace and curly quotes are normalised.
- A Check command runs only if it is a plain grep, rg or git grep with no pipe
  or redirection; anything else is listed for a hand check.
"""
import glob
import os
import re
import shlex
import subprocess
import sys

SLACK = 3       # lines of slack either side of each cited range
MIN_PIECE = 3   # quote pieces shorter than this are not checked

args = sys.argv[1:]
if "--slack" in args:
    i = args.index("--slack")
    SLACK = int(args[i + 1])
    del args[i:i + 2]
if not args or args[0] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if args else 2)

S = os.path.abspath(os.path.expanduser(args[0]))
SRC = os.path.join(S, "src")
FACT_FILES = args[1:] or [os.path.join(S, "facts.md")]
REPOS = sorted(d for d in os.listdir(SRC) if os.path.isdir(os.path.join(SRC, d))) if os.path.isdir(SRC) else []

FACT_ID = re.compile(r"^## ([A-Z]+\d+)(?:\s+\(.*\))?\s*$")  # "## E12", "## E12 (corrected)"
FIELD = re.compile(r"^([A-Z][a-z]+(?: [a-z]+)?):\s?(.*)$")
REPO_AT = re.compile(r"(?<![\w/.-])([A-Za-z0-9_.-]+)@[0-9a-f]{6,40}\b")
PATH_LINES = re.compile(
    r"(?<![\w/.$@-])([\w./$@\[\]+-]*[\w$\]]\.[A-Za-z0-9]+):"
    r"(\d+(?:\s*-\s*\d+)?(?:\s*(?:,|and)\s*\d+(?:\s*-\s*\d+)?)*)"
)
LOCALE = ("care_fe", "public/locale/en.json")


def norm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip()


def parse(path):
    """Yield (id, fields) for every '## E12' block; '## Path:' and other headings are skipped."""
    fid, fields, cur, fence = None, {}, None, False
    with open(path, errors="replace") as fh:
        lines = fh.read().splitlines()
    for line in lines + ["## END0"]:
        if line.startswith("## ") and not fence:
            if fid:
                yield fid, fields
            m = FACT_ID.match(line)
            fid, fields, cur = (m.group(1) if m else None), {}, None
            continue
        if fid is None:
            continue
        if line.strip().startswith("```"):
            fence = not fence
            if cur == "Quote":
                fields["fenced"] = True  # backticks inside a code block are code, not piece marks
                if not fence:
                    cur = None  # text after the code block is a note, not quote
            continue
        m = None if fence else FIELD.match(line)
        if m:
            cur = m.group(1)
            joiner = "\n" if cur == "Quote" else "; "  # a fact can repeat Source and Quote
            fields[cur] = (fields[cur] + joiner if cur in fields else "") + m.group(2)
        elif cur == "Quote" and (line.strip() or fence):
            fields["Quote"] += "\n" + line
        elif not line.strip() and not (cur == "Quote" and not fields["Quote"].strip()):
            cur = None  # a blank line ends a field, except between "Quote:" and its code block


_files = {}


def files_of(repo):
    """Every tracked file of a repository, relative to its root."""
    if repo not in _files:
        root = os.path.join(SRC, repo)
        try:
            out = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True, timeout=60)
            names = out.stdout.splitlines() if out.returncode == 0 else []
        except (OSError, subprocess.TimeoutExpired):
            names = []
        if not names:
            for d, subdirs, fs in os.walk(root):
                subdirs[:] = [x for x in subdirs if x not in (".git", "node_modules", ".venv", "build", "dist")]
                names += [os.path.relpath(os.path.join(d, f), root) for f in fs]
        _files[repo] = names
    return _files[repo]


def folders(repo):
    """Checkout folders for a repository name: care_fe, or care_abdm@develop for care_abdm."""
    if repo in REPOS:
        return [repo]
    return [d for d in REPOS if d.startswith(repo + "@")] if repo else []


def resolve(repo, path, prev_dir):
    """Return (checkout folder, absolute path) or (None, reason)."""
    if path == "en.json":
        return LOCALE[0], os.path.join(SRC, *LOCALE)
    mine = folders(repo)
    tries = [(r, os.path.join(SRC, r, path)) for r in mine]
    if prev_dir:
        tries.append((prev_dir[0], os.path.join(prev_dir[1], path)))
    first = path.split("/", 1)
    if len(first) == 2 and first[0] in REPOS:
        tries.append((first[0], os.path.join(SRC, path)))
    tries += [(r, os.path.join(SRC, r, path)) for r in REPOS if r not in mine]
    for r, p in tries:
        if os.path.isfile(p):
            return r, p
    for r in mine + [x for x in REPOS if x not in mine]:
        hits = [f for f in files_of(r) if f == path or f.endswith("/" + path)]
        if len(hits) == 1:
            return r, os.path.join(SRC, r, hits[0])
        if len(hits) > 1:
            return None, f"{len(hits)} files match {path}; give the full path"
    return None, f"no file {path}"


def window(source):
    """(cited lines joined, failure, reason for a hand check); the text is '' when nothing is cited."""
    text = re.sub(r"\([^)]*\)", " ", source).replace("\u2013", "-")
    tokens = sorted(
        [(m.start(), "repo", m.group(1)) for m in REPO_AT.finditer(text)]
        + [(m.start(), "path", m.group(1), m.group(2)) for m in PATH_LINES.finditer(text)]
    )
    repo, prev_dir, chunks = None, None, []
    for tok in tokens:
        if tok[1] == "repo":
            repo = tok[2]
            continue
        if repo and not folders(repo):
            return "", None, f"no checkout of {repo} in {SRC}"
        r, p = resolve(repo, tok[2], prev_dir)
        if r is None:
            return "", p, None
        repo, prev_dir = r.split("@")[0], (r, os.path.dirname(p))
        with open(p, errors="replace") as fh:
            lines = fh.read().splitlines()
        for a, b in re.findall(r"(\d+)(?:\s*-\s*(\d+))?", tok[3]):
            a, b = int(a), int(b or a)
            if a < 1 or b < a or b > len(lines):
                return "", f"lines {a}-{b} are outside {os.path.relpath(p, SRC)} ({len(lines)} lines)", None
            chunks.append("\n".join(lines[max(0, a - 1 - SLACK):b + SLACK]))
    return "\n".join(chunks), None, None


def pieces(quote, fenced=False):
    quote = quote.strip().replace("\\`", "\0")  # \` is a backtick inside a piece
    ticked = [] if fenced else re.findall(r"`([^`]+)`", quote)
    parts = ticked if ticked else [quote]
    out = []
    for part in parts:
        for piece in re.split(r"\n| / |\.\.\.|\u2026", part.replace("\0", "`")):
            piece = re.sub(r"^\(\d+\)\s*|^\d+:(?=\S)", "", norm(piece)).strip(" .\u2026")  # "(191) raise" or "191:raise"
            if len(piece) >= MIN_PIECE:
                out.append(piece)
    return out


def run_check(check):
    """None if the check passes, otherwise a reason. ('hand', reason) when it cannot be run."""
    m = re.search(r"`([^`]+)`", check)
    if not m:
        return ("hand", "Check has no command in backticks")
    try:
        argv = shlex.split(m.group(1))
    except ValueError as e:
        return ("hand", f"Check command does not parse: {e}")
    argv = [a for a in argv if a not in ("2>/dev/null",)]
    plain = argv and (argv[0] in ("grep", "rg") or argv[:2] == ["git", "grep"])
    if not plain or any(a in ("|", "||", "&&", ";", ">", ">>", "<") for a in argv):
        return ("hand", "Check is not a plain grep; run it by hand")
    out = None
    for cwd in [SRC] + [os.path.join(SRC, r) for r in REPOS]:  # $S/src first; older facts ran in a repository
        run = []
        for a in argv:  # expand path globs such as care_fe/src/pages/*.tsx, as a shell would
            hits = sorted(glob.glob(os.path.join(cwd, a))) if "/" in a and re.search(r"[*?[]", a) else []
            run += [os.path.relpath(h, cwd) for h in hits] or [a]
        try:
            out = subprocess.run(run, cwd=cwd, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            return ("hand", f"Check did not run: {e}")
        if out.returncode <= 1:
            break
    if out.returncode > 1:
        why = (out.stderr.strip().splitlines() or ["exit " + str(out.returncode)])[0]
        return ("hand", f"Check did not run from {SRC}: {why}")
    found = out.stdout.strip().splitlines()
    if found:
        return f"Check printed {len(found)} line(s), first: {found[0][:100]}"
    return None


ok = failed = hand = skipped = 0
for ff in FACT_FILES:
    for fid, f in parse(ff):
        kind = f.get("Kind", "code").strip().split(" ")[0].lower()
        if not kind.startswith("code"):
            skipped += 1
            continue
        problems, manual = [], []
        if "Check" in f:
            r = run_check(f["Check"])
            if isinstance(r, tuple):
                manual.append(r[1])
            elif r:
                problems.append(r)
        quote = f.get("Quote", "").strip()
        if quote:
            w, why, cannot = window(f.get("Source", ""))
            if why:
                problems.append(why)
            elif cannot:
                manual.append(cannot)
            elif not w:
                manual.append("Source cites no path:lines")
            else:
                hay = norm(w)
                want = pieces(quote, f.get("fenced"))
                missing = [p for p in want if p not in hay]
                if not want:
                    manual.append("Quote has no piece to check")
                elif missing:
                    problems.append("not at the cited lines: " + " | ".join(m[:70] for m in missing[:2]))
        elif "Check" not in f:
            manual.append("no Quote and no Check")
        if problems:
            failed += 1
            print(f"FAIL  {fid}: {'; '.join(problems)}")
        elif manual:
            hand += 1
            print(f"HAND  {fid}: {'; '.join(manual)}")
        else:
            ok += 1

total = ok + failed + hand
print(f"{total} code facts: {ok} match, {failed} fail, {hand} to check by hand"
      f" ({skipped} runtime or human facts skipped)")
sys.exit(1 if failed else 0)
