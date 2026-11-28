#!/usr/bin/env python3
"""Commit gate for this repo: catch encoding damage before it lands.

    python3 scripts/check_docs.py [root]

Checks every tracked text file (.md/.py/.txt/.json) for:
  1. decodes as strict UTF-8 (a non-UTF-8 save raises here)
  2. contains no U+FFFD replacement character (the byte-loss fingerprint:
     "硬数字和现场自检" arriving as "硬数字-?现场自检")
  3. uses LF line endings
  4. ends with exactly one newline
Exit code 1 on any failure, with file:line for each hit.

Why: ASCII code survives any transport, CJK does not. A file that loses bytes
takes the instruction with it ("不要移动三脚架" -> "不要画-??三脚架").
"""
import os
import sys

EXTS = (".md", ".py", ".txt", ".json", ".yml", ".yaml")
SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules"}


def iter_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            if name.endswith(EXTS):
                yield os.path.join(dirpath, name)


def check(path):
    problems = []
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [(exc.start, "not valid UTF-8: %s" % exc.reason)]

    for i, line in enumerate(text.split("\n"), 1):
        if "\ufffd" in line:
            problems.append((i, "U+FFFD replacement char: %r" % line.strip()[:80]))
    if b"\r\n" in raw:
        problems.append((0, "CRLF line endings (expected LF)"))
    if raw and not raw.endswith(b"\n"):
        problems.append((0, "missing trailing newline"))
    if raw.endswith(b"\n\n"):
        problems.append((0, "more than one trailing newline"))
    return problems


def main(argv):
    root = argv[1] if len(argv) > 1 else "."
    bad = 0
    files = 0
    for path in iter_files(root):
        files += 1
        for line, msg in check(path):
            where = "%s:%s" % (os.path.relpath(path, root), line or "-")
            print("FAIL %s  %s" % (where, msg))
            bad += 1
    if bad:
        print("\n%d problem(s) in %d file(s) - fix before committing." % (bad, files))
        return 1
    print("OK: %d file(s) checked, all valid UTF-8 with no replacement chars." % files)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
