#!/usr/bin/env python3
"""No commit of this public repository names an AI as its co-author.

Reads every commit a revision holds (default: HEAD) and exits 1 when a message has a
"Co-Authored-By" line with the name of an AI, naming the commit and the line. A human
co-author is welcome (one called Claude writes the initial). The history on main has no
such line, so the whole of it is read: a commit that comes in with a merge is found too.
"""

import re
import subprocess
import sys

AI = re.compile(
    r"^[ \t]*co-authored-by[ \t]*:.*\b(?:claude|anthropic|copilot|openai|chatgpt|codex|gemini"
    r"|cursor[ -]?agent|devin[ -]ai|google-labs-jules|aider|codeium|windsurf|grok|opencode|cline"
    r"|junie|qwen|amazon[ -]q|ampcode)\b.*$",
    re.IGNORECASE | re.MULTILINE)


def found(revision):
    """Yields "<commit> <subject>: <line>" for each such line."""
    log = subprocess.run(
        ["git", "log", "-z", "--format=%h %s%n%B", revision, "--"],
        check=True, stdout=subprocess.PIPE).stdout.decode("utf-8", "replace")
    for commit in filter(None, log.split("\0")):
        about, _, message = commit.partition("\n")
        for line in AI.finditer(message):
            yield f"{about}: {line[0].strip()}"


def main():
    if subprocess.run(["git", "rev-parse", "--is-shallow-repository"], check=True,
                      stdout=subprocess.PIPE).stdout.strip() != b"false":
        print("shallow clone: the history is not here (actions/checkout: fetch-depth: 0)")
        return 2
    lines = list(found(sys.argv[1] if len(sys.argv) > 1 else "HEAD"))
    for line in lines:
        print(f"AI as co-author: {line}")
    if not lines:
        print("no commit names an AI as its co-author")
    return 1 if lines else 0


if __name__ == "__main__":
    sys.exit(main())
