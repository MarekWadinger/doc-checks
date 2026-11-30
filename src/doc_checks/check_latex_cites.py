"""LaTeX Cite Audit — citation spacing in ``.tex`` files.

Two rules, both silent in the PDF until a line breaks in the wrong place:

* A parenthetical citation needs a non-breaking space: ``text~\\citep{a}``,
  not ``text \\citep{a}``. Textual citations (``\\citet``, ``\\textcite``) are
  the subject of the sentence and take none; ``\\citealp``/``\\citealt`` sit
  inside parentheses and take none either. Which commands count as
  parenthetical is configurable (``latex_cites.tilde_commands``).
* No whitespace inside a key list: ``\\citep{a,b}``, not ``\\citep{a, b}``.

Unlike jonasbb/pre-commit-latex-hooks, which matches only ``\\cite``, this
covers natbib and biblatex commands.

Usage:
    python -m doc_checks.check_latex_cites [files...]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from pydantic import TypeAdapter

from doc_checks import CheckResult, get_config, repo_root

REPO_ROOT = repo_root()

_cfg = get_config().get("latex_cites", {})
SCAN_GLOBS: list[str] = _cfg.get("scan_globs", ["**/*.tex"])
EXCLUDE_GLOBS: list[str] = _cfg.get("exclude_globs", [])
# Validated so a scalar (`tilde_commands: citep`) fails with the key name instead of silently matching nothing.
TILDE_COMMANDS: list[str] = TypeAdapter(list[str]).validate_python(
    _cfg.get("tilde_commands", ["cite", "citep", "parencite", "autocite"])
)

# A % after an even number of backslashes starts a comment: "a \% b % note" -> "a \% b ", "x \\% note" -> "x \\".
_COMMENT = re.compile(r"((?:^|[^\\])(?:\\\\)*)%.*")
# Any cite-like command with optional [..] args and its key list: \citep[e.g.,][]{a, b} -> "a, b".
_KEYS = re.compile(r"\\[A-Za-z]*cite[A-Za-z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}")


def _tilde_patterns(commands: list[str]) -> tuple[re.Pattern[str], re.Pattern[str]]:
    names = "|".join(map(re.escape, commands))
    # Mid-line: "word \citep" and "}\citep" both allow a break; leading indentation does not count.
    mid = re.compile(r"(?:(?<=\S)[ \t]+|\})\\(?:" + names + r")\b")
    # Line start: the newline before it is a space unless the previous line is blank or ends in a comment.
    start = re.compile(r"^[ \t]*\\(?:" + names + r")\b")
    return mid, start


def _strip_comment(line: str) -> str:
    return _COMMENT.sub(r"\1", line)


def iter_files(
    scan_globs: list[str], exclude_globs: list[str], files: list[str] | None, *, suffix: str, root: Path
) -> list[Path]:
    """Hook-supplied files, or the configured globs; either way minus the excludes."""
    if files:
        candidates = [(root / f).resolve() for f in files]
    else:
        candidates = sorted({p for g in scan_globs for p in root.glob(g)})
    out: list[Path] = []
    for path in candidates:
        if not path.is_file() or path.suffix.lower() != suffix:
            continue
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if not any(rel.full_match(pat) for pat in exclude_globs):
            out.append(path)
    return out


def find_problems(text: str, commands: list[str]) -> list[tuple[int, str]]:
    """(line, message) for every citation-spacing problem in ``text``."""
    problems: list[tuple[int, str]] = []
    mid, start = _tilde_patterns(commands) if commands else (None, None)
    breaks_before = False  # whether the previous line's newline acts as a space
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw)
        if mid and start:
            hits = [m.group(0) for m in mid.finditer(line)]
            if breaks_before and (m := start.match(line)):
                hits.insert(0, m.group(0))
            problems += [(lineno, f"needs ~ before {h.lstrip(' \t}')}") for h in hits]
        breaks_before = bool(line.strip()) and line == raw
        for m in _KEYS.finditer(line):
            if re.search(r"\s", m.group(1)):
                problems.append((lineno, f"space inside citation keys: {m.group(0)}"))
    return problems


def run(files: list[str] | None = None) -> CheckResult:
    paths = iter_files(SCAN_GLOBS, EXCLUDE_GLOBS, files, suffix=".tex", root=REPO_ROOT)
    details: list[str] = []
    for path in paths:
        try:
            text = path.read_text()
        except (OSError, UnicodeDecodeError):
            continue
        rel = path.relative_to(REPO_ROOT)
        details += [f"{rel}:{line}: {msg}" for line, msg in find_problems(text, TILDE_COMMANDS)]
    if not details:
        return CheckResult(passed=True, message=f"Citation spacing is clean in {len(paths)} .tex file(s).")
    return CheckResult(
        passed=False,
        message=f"{len(details)} citation-spacing problem(s).",
        details=[*details, "Fix: text~\\citep{a,b}; \\citet and \\citealp take no ~."],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Check citation spacing in LaTeX files.")
    parser.add_argument("files", nargs="*", help="Restrict scan to these files (default: configured globs)")
    args = parser.parse_args()
    result = run(files=args.files or None)
    status = "PASS ✅" if result.passed else "FAIL ❌"
    print(f"[LaTeX Cite Audit] {status}: {result.message}")
    for line in result.details:
        print(f"  {line}")
    sys.exit(0 if result.passed else 1)


if __name__ == "__main__":
    main()
