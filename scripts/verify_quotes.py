#!/usr/bin/env python3
"""Verbatim quote verification gate.

Concept credit: the idea of a *mechanical* gate that refuses to let a
report ship unless every quoted span is found verbatim in the cited
source lines comes from imozuru (https://github.com/MaryCache/imozuru,
MIT License), whose report.py / digest.py check extracts against the
saved sources. This implementation was written from scratch for this
project; only the concept is borrowed.

Usage:
    verify_quotes.py [--nfkc] <sources_dir> <quotes.json>

    --nfkc   apply Unicode NFKC normalization before matching instead of
             NFC (off by default; see "Matching rules" below). The quotes
             file itself is read as UTF-8 with an optional BOM
             (utf-8-sig), so a BOM-prefixed quotes.json is accepted.

quotes.json format:
    {
      "quotes": [
        {"file": "paper.txt", "line": 12, "end": 14,
         "text": "the exact quoted text"},
        {"file": "blog.md", "line": 3,
         "text": "first fragment…second fragment"}
      ]
    }

    - "file": path of the source, relative to <sources_dir>.
      Absolute paths and ".." components are rejected.
    - "line": 1-based number of the first quoted line.
    - "end":  optional, 1-based last quoted line (defaults to "line").
    - "text": the quote as it will appear in the report. A "…" (U+2026)
      inside the text splits it into fragments that must appear in
      order inside the window (use it when the middle of a long quote
      is omitted).

Matching rules:
    - The checked window is source lines [line - 2, end + 2], clamped
      to the file (a small tolerance for line-number drift).
    - Both the window and the quote are normalized before comparison:
      Unicode NFC, and every run of whitespace (including newlines)
      collapsed to a single space. Nothing else is rewritten — wording,
      punctuation and figures must match exactly.
    - The default normalization is NFC only: full-width digits
      (e.g. "１２３") and half-width kana are NOT treated as equal to
      their half-width / full-width counterparts. Pass --nfkc to apply
      NFKC normalization before matching, which does equate them; it is
      off by default because it can also equate characters you meant to
      keep distinct.
    - Only "…" (U+2026) works as an omission marker that splits a quote
      into fragments. "..." (three ASCII periods) has no special
      meaning and is matched literally.

Exit codes:
    0  every quote verified
    1  at least one quote did not match
    2  usage / input error (bad JSON, missing file, bad line range,
       or an empty quotes list — an empty list never passes silently)
"""

import json
import re
import sys
import unicodedata
from pathlib import Path, PureWindowsPath

TOLERANCE = 2  # lines of slack on each side of the cited range
NFKC = False   # set by the --nfkc flag in main()


def norm(s: str) -> str:
    """Normalize for comparison: NFC (or NFKC with --nfkc) + collapse
    all whitespace runs."""
    form = "NFKC" if NFKC else "NFC"
    return re.sub(r"\s+", " ", unicodedata.normalize(form, s)).strip()


def load_source(src_dir: Path, rel: str) -> list[str] | None:
    """Read a source file as a list of lines, or None if not allowed/found."""
    rel_path = Path(rel)
    if rel_path.is_absolute() or PureWindowsPath(rel).is_absolute():
        return None
    if ".." in rel_path.parts:
        return None
    path = (src_dir / rel_path).resolve()
    if not path.is_relative_to(src_dir.resolve()) or not path.is_file():
        return None
    # Split on "\n" only, so line numbers match grep / editor displays
    # (str.splitlines() also breaks on \f, \v, U+2028, ...).
    return path.read_text(encoding="utf-8", errors="replace").split("\n")


def check_quote(src_dir: Path, q: dict) -> tuple[bool, str]:
    """Return (ok, detail) for one quote entry."""
    if not isinstance(q, dict):
        return False, "entry is not an object"
    file, line, text = q.get("file"), q.get("line"), q.get("text")
    end = q.get("end", line)
    if not isinstance(file, str) or not isinstance(text, str):
        return False, "missing 'file' or 'text'"
    if not all(type(n) is int for n in (line, end)):
        return False, "'line'/'end' must be integers"
    lines = load_source(src_dir, file)
    if lines is None:
        return False, f"source not found or not allowed: {file}"
    if not 1 <= line <= end <= len(lines):
        return False, f"line range {line}-{end} outside 1-{len(lines)}"
    start = max(1, line - TOLERANCE)
    stop = min(len(lines), end + TOLERANCE)
    window = norm(" ".join(lines[start - 1:stop]))
    pieces = [norm(p) for p in text.split("…")]
    pieces = [p for p in pieces if p]
    if not pieces:
        return False, "empty quote text"
    pos = 0
    for piece in pieces:
        at = window.find(piece, pos)
        if at < 0:
            return False, f"fragment not found in lines {start}-{stop}: {piece[:60]}"
        pos = at + len(piece)
    return True, f"found in lines {start}-{stop}"


def main(argv: list[str]) -> int:
    global NFKC
    args = argv[1:]
    if "--nfkc" in args:
        NFKC = True
        args = [a for a in args if a != "--nfkc"]
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    src_dir = Path(args[0]).expanduser()
    if not src_dir.is_dir():
        print(f"sources_dir is not a directory: {src_dir}", file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(args[1]).read_text(encoding="utf-8-sig"))
        quotes = data["quotes"]
        if not isinstance(quotes, list):
            raise ValueError("'quotes' must be a list")
    except (OSError, ValueError, KeyError) as e:
        print(f"cannot read quotes file: {e}", file=sys.stderr)
        return 2
    if not quotes:
        print("quotes list is empty: nothing to verify is an input error, "
              "not a pass (check that quotes.json was actually written)",
              file=sys.stderr)
        return 2

    failures = 0
    for i, q in enumerate(quotes, 1):
        ok, detail = check_quote(src_dir, q)
        label = f"[{i}] {q.get('file')}:{q.get('line')}"
        if ok:
            print(f"OK   {label} ({detail})")
        else:
            failures += 1
            print(f"FAIL {label} ({detail})")
    print(f"-- {len(quotes) - failures}/{len(quotes)} quotes verified")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
