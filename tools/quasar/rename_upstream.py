#!/usr/bin/env python3
"""Turns a Strata source tree into a Quasar one: the name in the code, the docs and the file names.

    python tools/quasar/rename_upstream.py DIR            # DIR is a checkout of Strata; the files are changed in place
    python tools/quasar/rename_upstream.py DIR --dry-run  # only prints how many files would change

Quasar is a fork of Strata and takes over its changes. Each upstream version goes through this script first and is committed on
the branch `upstream`; the merge into Quasar's branch then compares renamed files with renamed files (docs/UPSTREAM.md).
The result depends on the input tree alone.

What keeps the old name, because it is stored in files or belongs to others: the `.strata` model format with its magic and
metadata keys, the markers inside prepared packs, storage keys of the web pages, links to other projects' repositories and
model pages, licences, notices, and recorded measurements.

Needs Python 3.12 or newer (the tokenizer reads the code inside f-strings).
"""
from __future__ import annotations

import io
import re
import subprocess
import sys
import tokenize
from pathlib import Path

KEEP_PATHS = re.compile(
    r"^(LICENSE|notices/|docs/bench-results/|docs/history/|terminal/bench/prompts/|engine/tests/qwen4/data/|tools/quasar/)"
)
KEEP_CONTENT = re.compile(r"(^|/)(LICENSE|COPYING|NOTICE|UPSTREAM)[^/]*$|/fixtures/rcall_specimens\.json$")   # their folders still move

KEEP_TEXT = re.compile(
    r"""https?://(?:www\.)?(?:github\.com|raw\.githubusercontent\.com|api\.github\.com(?:/repos)?|huggingface\.co|hf\.co|img\.shields\.io|ghcr\.io)/[^\s"'<>)`\]]*
      | \b(?:Niko1221|niko1221|nentor|NentoR|zacharyblasczyk)/strata[\w./#-]*
      | (?-i:\bstrata-engine/[A-Z][\w.-]*)                                  # model repositories
      | (?-i:\b[A-Z][\w.]*(?:-[\w.]+)+-Strata\b(?:-[\w.]+)*)                # their names
      | (?-i:STRATA(?=\\x00|\\0))                                           # the magic of the model format
      | \bstrata\.(?:ple|mtp|embd)\.[a-z_0-9]+                        # metadata keys in model files
      | (?-i:\bstrata\.[a-z][a-z.-]*(?:\.v\d+|/\d+)\b)                # versioned ids of stored data
      | (?<=["'`])strata-draft-costs\b
      | \#\ strata\ (?:pack\ index|native\ experts)
      | \bstrata_file\b
      | \.strata-(?:prepared|drafter-source|copied|pack-fixed|q4s-pack-fixed|drafter-retry)\b
      | \.strata\b(?![\w(])(?!\.(?!gguf|json|status|tmp|part|bak)\w)  # the file extension
    """,
    re.IGNORECASE | re.VERBOSE,
)
NAME = re.compile("strata", re.IGNORECASE)
FORMS = {"strata": "quasar", "Strata": "Quasar", "STRATA": "QUASAR"}
PROJECT = re.compile(r"Niko1221/Strata/(releases|issues)(?!/(?:tag/|download/v)?\d)")   # not a link to one of Strata's own issues
PROJECT_FILES = re.compile(r"^(terminal/(setup\.py|strata_cli/|strata_control/|serve/(?!test_))|app/(desktop/src-tauri/tauri\.conf\.json|host/server/))")


def swap(text: str) -> str:
    return NAME.sub(lambda m: FORMS.get(m.group(), "quasar"), text)


def rename_text(text: str) -> str:
    out, at = [], 0
    for m in KEEP_TEXT.finditer(text):
        if not NAME.search(m.group()):
            continue
        out += [swap(text[at:m.start()]), m.group()]
        at = m.end()
    return "".join(out) + swap(text[at:])


def rename_python(text: str) -> str:
    """Identifiers always change, also an attribute spelled `.strata`; the rest follows the rules for text."""
    lines = re.findall(r'[^\n]*\n|[^\n]+', text)   # as tokenize counts them: str.splitlines also breaks at U+2028
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    out, at = [], 0
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return rename_text(text)
    for t in tokens:
        if t.type == tokenize.NAME and NAME.search(t.string):
            a = starts[t.start[0] - 1] + t.start[1]
            out += [rename_text(text[at:a]), swap(t.string)]
            at = a + len(t.string)
    return "".join(out) + rename_text(text[at:])


def rename_path(path: str) -> str:
    return "/".join(rename_text(part) for part in path.split("/"))


def main() -> int:
    if len(sys.argv) < 2 or sys.version_info < (3, 12):
        sys.exit(__doc__)
    root, dry = Path(sys.argv[1]), "--dry-run" in sys.argv
    files = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    changed = moved = 0
    for name in filter(None, files):
        if KEEP_PATHS.search(name):
            continue
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        raw = path.read_bytes()
        new = raw
        if b"\0" not in raw[:65536] and not KEEP_CONTENT.search(name):
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            if text is not None:
                if PROJECT_FILES.search(name):
                    text = PROJECT.sub(r"MMadmer/Quasar/\1", text)
                # "\r\n" survives: the tokenizer sees it as part of the line end
                new = (rename_python(text) if name.endswith(".py") else rename_text(text)).encode("utf-8")
        target = rename_path(name)
        changed += new != raw
        moved += target != name
        if dry:
            continue
        if new != raw:
            path.write_bytes(new)
        if target != name:
            (root / target).parent.mkdir(parents=True, exist_ok=True)
            path.rename(root / target)
    if not dry:
        for folder in sorted((p for p in root.rglob("*") if p.is_dir() and ".git" not in p.parts), key=lambda p: -len(p.parts)):
            if not any(folder.iterdir()):
                folder.rmdir()
    print(f"{changed} files changed, {moved} files renamed{' (dry run)' if dry else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
