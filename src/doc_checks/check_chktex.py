"""ChkTeX Audit — runs ``chktex`` on ``.tex`` files with the repo's ``.chktexrc``.

Any warning fails the check. Silence a false positive on its own line with
``% chktex N``, or repo-wide in ``.chktexrc`` when every hit is a false
positive.

Gracefully skips when ``chktex`` is not installed (it ships with TeX Live, which
most CI runners lack); set ``chktex.require_chktex: true`` or
``DOC_CHECK_CHKTEX_REQUIRE=1`` to fail instead.

Usage:
    python -m doc_checks.check_chktex [files...]
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys

from doc_checks import CheckResult, get_config, repo_root
from doc_checks.check_latex_cites import iter_files

REPO_ROOT = repo_root()

_cfg = get_config().get("chktex", {})
SCAN_GLOBS: list[str] = _cfg.get("scan_globs", ["**/*.tex"])
EXCLUDE_GLOBS: list[str] = _cfg.get("exclude_globs", [])
REQUIRE_CHKTEX: bool = bool(_cfg.get("require_chktex", False)) or os.environ.get("DOC_CHECK_CHKTEX_REQUIRE", "") not in {"", "0"}

# `-v0` output: "file:line:col:number:message", e.g. "main.tex:12:5:36:You should put a space ...".
_WARNING = re.compile(r"^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+):(?P<num>\d+):(?P<msg>.*)$")


def chktex_warnings(chktex: str, path: str) -> list[str]:
    """chktex's warnings for one file, run from the repo root so `.chktexrc` resolves.

    `-I0` stops chktex following `\\input`: every file is passed on its own, so following
    would report included files twice and ignore their excludes.
    """
    cmd = [chktex, "-q", "-v0", "-I0"]
    rc = REPO_ROOT / ".chktexrc"
    if rc.is_file():
        cmd += ["-l", str(rc)]
    try:
        result = subprocess.run([*cmd, path], capture_output=True, text=True, cwd=REPO_ROOT, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        return [f"{path}: chktex timed out (120s)"]
    # Exit 0 = clean, 2/3 = warnings/errors found, 1 = chktex itself failed (e.g. a broken .chktexrc).
    if result.returncode == 1 or "ERROR" in result.stderr:
        return [f"{path}: chktex failed: {result.stderr.strip() or 'exit 1'}"]
    out: list[str] = []
    for line in result.stdout.splitlines():
        m = _WARNING.match(line)
        if m:
            out.append(f"{m['file']}:{m['line']}:{m['col']}: W{m['num']} {m['msg'].strip()}")
    return out


def run(files: list[str] | None = None) -> CheckResult:
    chktex = shutil.which("chktex")
    if chktex is None:
        if REQUIRE_CHKTEX:
            return CheckResult(
                passed=False,
                message="`chktex` not found on PATH (required by config / DOC_CHECK_CHKTEX_REQUIRE).",
                details=["Install TeX Live, or `tlmgr install chktex`."],
            )
        return CheckResult(
            passed=True,
            message="`chktex` not installed — skipped (set DOC_CHECK_CHKTEX_REQUIRE=1 to fail).",
        )
    paths = iter_files(SCAN_GLOBS, EXCLUDE_GLOBS, files, suffix=".tex", root=REPO_ROOT)
    details: list[str] = []
    for path in paths:
        details += chktex_warnings(chktex, str(path.relative_to(REPO_ROOT)))
    if not details:
        return CheckResult(passed=True, message=f"chktex is clean on {len(paths)} .tex file(s).")
    return CheckResult(
        passed=False,
        message=f"{len(details)} chktex warning(s).",
        details=[*details, "Fix the text, or silence a false positive on its line with `% chktex N`."],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run chktex with the repo's .chktexrc.")
    parser.add_argument("files", nargs="*", help="Restrict scan to these files (default: configured globs)")
    args = parser.parse_args()
    result = run(files=args.files or None)
    status = "PASS ✅" if result.passed else "FAIL ❌"
    print(f"[ChkTeX Audit] {status}: {result.message}")
    for line in result.details:
        print(f"  {line}")
    sys.exit(0 if result.passed else 1)


if __name__ == "__main__":
    main()
