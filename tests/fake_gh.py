#!/usr/bin/env python3
"""A stand-in for `gh`, for the tests: one PR whose body lives in $FAKE_GH/body.md.

It rewrites attachment references the way gh 2.107 does (internal/attachments/references.go):
a reference counts only if it parses as Markdown, so a bare destination with a space or an
unbalanced parenthesis is not one, and the file is appended to the end of the body instead.
Files whose content is b"FAIL" don't upload.
"""
import json
import os
import re
import sys
from pathlib import Path

STATE = Path(os.environ["FAKE_GH"])
BODY = STATE / "body.md"
REF = re.compile(r"!\[((?:\\.|[^\]\\])*)\]\((<[^<>\n]*>|(?:[^\s()]|\([^\s()]*\))+)\)")


def flag(args, *names):
    return next((args[i + 1] for i, a in enumerate(args) if a in names), None)


def main():
    a = sys.argv[1:]
    with open(STATE / "calls.jsonl", "a") as f:
        f.write(json.dumps(a) + "\n")
    if a[:3] == ["pr", "edit", "--help"]:
        print("--attach file")
    elif a[:2] == ["repo", "view"]:
        if (STATE / "no-git").exists():
            sys.exit("failed to run git: fatal: not a git repository (or any of the parent directories): .git")
        print("octo/app")
    elif a[:2] == ["pr", "view"]:
        print(BODY.read_text() if "body" in a else "7")
    elif a[:2] == ["pr", "edit"]:
        body_file = Path(flag(a, "--body-file"))
        body, failed = body_file.read_text(), []
        attach = [a[i + 1] for i, x in enumerate(a) if x == "--attach"]
        for n, name in enumerate(attach):
            path = Path(name)
            if not path.is_file():
                sys.exit(f"{name}: no such file or directory")
            if path.read_bytes() == b"FAIL":
                failed.append(name)
                continue
            url, hits = f"https://github.com/user-attachments/assets/{n}", 0

            def swap(m):
                nonlocal hits
                dest = m[2][1:-1] if m[2].startswith("<") else m[2]
                if os.path.abspath(body_file.parent / dest) != os.path.abspath(path):
                    return m[0]
                hits += 1
                return url if path.suffix in (".mp4", ".mov", ".webm") else f"![{m[1]}]({url})"

            body = REF.sub(swap, body)
            if not hits:
                body += f"\n\n![{path.stem}]({url})"
        BODY.write_text(body)
        print("https://github.com/octo/app/pull/7")
        if failed:
            sys.exit(f"failed to upload {', '.join(failed)}: HTTP 422")
    else:
        sys.exit(f"fake gh: unexpected {a}")


main()
