"""LaTeX Log Audit — undefined references and citations in a build log.

pdflatex exits 0 when a ``\\ref`` or ``\\cite`` key is undefined; the PDF shows
"??" or a bold key, and only the log says so. Pass the log paths as hook
``args`` (or set ``latex_log.logs``); a log that does not exist passes, since
there is no build to judge.

Usage:
    python -m doc_checks.check_latex_log paper/main.log
"""

from __future__ import annotations

import argparse
import re
import sys

from doc_checks import CheckResult, get_config, repo_root

REPO_ROOT = repo_root()

_cfg = get_config().get("latex_log", {})
LOGS: list[str] = _cfg.get("logs", [])

# "LaTeX Warning: Reference `fig:a' on page 3 undefined", "Package natbib Warning: Citation `x' on page 1 undefined".
_UNDEFINED = re.compile(r"(?:Reference|Citation) [`'].+?' on page \S+ undefined|There were undefined (?:references|citations)")
# TeX wraps log lines at 79 bytes (max_print_line), splitting long warnings. The log is read as
# latin-1 so one character is one byte, even for a UTF-8 key like "Müller2020".
_WRAP = 79


def unwrap(text: str) -> str:
    """Join lines that TeX wrapped at exactly 79 bytes (latin-1 characters)."""
    out: list[str] = []
    for line in text.splitlines():
        if out and len(out[-1]) % _WRAP == 0 and out[-1]:
            out[-1] += line
        else:
            out.append(line)
    return "\n".join(out)


def undefined(text: str) -> list[str]:
    return sorted({m.group(0) for m in _UNDEFINED.finditer(unwrap(text))})


def run(files: list[str] | None = None) -> CheckResult:
    logs = files or LOGS
    if not logs:
        return CheckResult(passed=True, message="No log configured (pass log paths as hook args).")
    details: list[str] = []
    missing: list[str] = []
    for raw in logs:
        path = REPO_ROOT / raw
        if not path.is_file():
            missing.append(raw)
            continue
        details += [f"{raw}: {w}" for w in undefined(path.read_bytes().decode("latin-1"))]
    if not details:
        note = f"; not found (no build to judge): {', '.join(missing)}" if missing else ""
        checked = len(logs) - len(missing)
        return CheckResult(passed=True, message=f"No undefined references or citations in {checked} log(s){note}.")
    return CheckResult(
        passed=False,
        message=f"{len(details)} undefined reference(s) or citation(s) in the last build.",
        details=[*details, "Fix the key or rebuild (bibtex/biber, then LaTeX twice)."],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail on undefined references or citations in LaTeX logs.")
    parser.add_argument("logs", nargs="*", help="Log files (default: latex_log.logs from config)")
    args = parser.parse_args()
    result = run(files=args.logs or None)
    status = "PASS ✅" if result.passed else "FAIL ❌"
    print(f"[LaTeX Log Audit] {status}: {result.message}")
    for line in result.details:
        print(f"  {line}")
    sys.exit(0 if result.passed else 1)


if __name__ == "__main__":
    main()
