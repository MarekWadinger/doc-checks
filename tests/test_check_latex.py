"""Tests for the LaTeX checks (``check_latex_cites``, ``check_chktex``, ``check_latex_log``)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from doc_checks import check_chktex as ck
from doc_checks import check_latex_cites as lc
from doc_checks import check_latex_log as ll

NATBIB = ["cite", "citep", "parencite", "autocite"]


# --------------------------------------------------------------------------- #
# find_problems
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("line", "command"),
    [
        (r"as shown before \citep{a}.", r"\citep"),
        (r"the rule}\citep{a}", r"\citep"),
        (r"numeric styles \cite{a}", r"\cite"),
        (r"biblatex \parencite{a}", r"\parencite"),
        (r"starred \citep*{a}", r"\citep"),
    ],
)
def test_parenthetical_without_tilde_is_flagged(line: str, command: str) -> None:
    assert lc.find_problems(line, NATBIB) == [(1, f"needs ~ before {command}")]


@pytest.mark.parametrize(
    "line",
    [
        r"as shown before~\citep{a}.",
        r"\citet{a} show that",
        r"as \citet{a} show",
        r"(IEC 62682, 3.1.65; \citealp{a})",
        r"see \citealt{a}",
        r"\citep{a} at line start",
        r"commented out % before \citep{a}",
        r"(e.g.,~\citep[p.~3][]{a,b})",
    ],
)
def test_clean_lines_pass(line: str) -> None:
    assert lc.find_problems(line, NATBIB) == []


def test_spaces_inside_keys_are_flagged_with_optional_args() -> None:
    problems = lc.find_problems(r"x~\citep[see][p.~2]{a, b}", NATBIB)
    assert problems == [(1, r"space inside citation keys: \citep[see][p.~2]{a, b}")]


def test_escaped_percent_is_not_a_comment() -> None:
    assert lc.find_problems(r"5\% of units \citep{a}", NATBIB) == [(1, r"needs ~ before \citep")]


def test_hard_wrapped_citation_at_line_start_is_flagged() -> None:
    # The newline is a space, so LaTeX can break before the citation.
    assert lc.find_problems("as shown before\n\\citep{a}.", NATBIB) == [(2, r"needs ~ before \citep")]


@pytest.mark.parametrize(
    "text",
    [
        "\n\\citep{a} after a blank line",
        "as shown before%\n\\citep{a}",
        "\\citep{a} on the first line",
        "  \\citep{a} indented at a paragraph start",
    ],
)
def test_line_start_without_a_preceding_space_passes(text: str) -> None:
    assert lc.find_problems(text, NATBIB) == []


def test_comment_after_double_backslash_is_ignored() -> None:
    assert lc.find_problems(r"a & b \\% see \citep{a}", NATBIB) == []


def test_empty_command_list_checks_only_key_lists() -> None:
    assert lc.find_problems(r"word \emph{x} and \citep{a, b}", []) == [(1, r"space inside citation keys: \citep{a, b}")]


def test_tilde_commands_are_configurable() -> None:
    # natbib author-year: \cite is textual, so a repo drops it from the list.
    assert lc.find_problems(r"as \cite{a} show", ["citep"]) == []


# --------------------------------------------------------------------------- #
# run (cites)
# --------------------------------------------------------------------------- #
@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for mod in (lc, ck, ll):
        monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
    return tmp_path


def test_run_reports_file_and_line(repo: Path) -> None:
    (repo / "main.tex").write_text("ok~\\citep{a}\nbad \\citep{b}\n")
    result = lc.run(["main.tex"])
    assert not result.passed
    assert result.details[0] == r"main.tex:2: needs ~ before \citep"


def test_run_ignores_non_tex_and_excluded(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(lc, "EXCLUDE_GLOBS", ["vendor/**"])
    (repo / "vendor").mkdir()
    (repo / "vendor" / "x.tex").write_text("bad \\citep{b}\n")
    (repo / "notes.md").write_text("bad \\citep{b}\n")
    assert lc.run(["vendor/x.tex", "notes.md"]).passed


# --------------------------------------------------------------------------- #
# chktex
# --------------------------------------------------------------------------- #
def test_chktex_missing_skips(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ck.shutil, "which", lambda _: None)
    monkeypatch.setattr(ck, "REQUIRE_CHKTEX", False)
    assert ck.run(["main.tex"]).passed


def test_chktex_missing_fails_when_required(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ck.shutil, "which", lambda _: None)
    monkeypatch.setattr(ck, "REQUIRE_CHKTEX", True)
    assert not ck.run(["main.tex"]).passed


@pytest.mark.skipif(shutil.which("chktex") is None, reason="chktex not installed")
def test_chktex_reports_warning_and_honours_chktexrc(repo: Path) -> None:
    (repo / "main.tex").write_text("See Table \\ref{t}.\n")  # W2: no ~ before \ref
    result = ck.run(["main.tex"])
    assert not result.passed
    assert result.details[0].startswith("main.tex:1:") and " W2 " in result.details[0]
    (repo / ".chktexrc").write_text("CmdLine { -n2 }\n")
    assert ck.run(["main.tex"]).passed


@pytest.mark.skipif(shutil.which("chktex") is None, reason="chktex not installed")
def test_chktex_broken_rc_fails(repo: Path) -> None:
    (repo / "main.tex").write_text("Clean text.\n")
    (repo / ".chktexrc").write_text("CmdLine { -n2 \n")
    result = ck.run(["main.tex"])
    assert not result.passed
    assert "chktex failed" in result.details[0]


@pytest.mark.skipif(shutil.which("chktex") is None, reason="chktex not installed")
def test_chktex_does_not_follow_input_into_excluded_files(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ck, "EXCLUDE_GLOBS", ["tables/**"])
    (repo / "tables").mkdir()
    (repo / "tables" / "t.tex").write_text("See Table \\ref{t}.\n")  # would warn W2
    (repo / "main.tex").write_text("\\input{tables/t}\n")
    assert ck.run(["main.tex", "tables/t.tex"]).passed


# --------------------------------------------------------------------------- #
# latex log
# --------------------------------------------------------------------------- #
def test_log_flags_undefined_reference_and_wrapped_citation(repo: Path) -> None:
    head = "Package natbib Warning: Citation `Qiu2012WindSCADAAlarms' on page 1 undefined o"
    assert len(head) == 79  # TeX wraps here
    (repo / "main.log").write_text(
        f"LaTeX Warning: Reference `fig:a' on page 3 undefined on input line 5.\n{head}\nn input line 86.\n"
    )
    result = ll.run(["main.log"])
    assert not result.passed
    assert result.details[:2] == [
        "main.log: Citation `Qiu2012WindSCADAAlarms' on page 1 undefined",
        "main.log: Reference `fig:a' on page 3 undefined",
    ]


def test_log_wrapped_non_ascii_key_is_joined(repo: Path) -> None:
    # TeX wraps at 79 bytes; "ü" is two bytes in UTF-8, so the line is 78 characters.
    head = "Package natbib Warning: Citation `M\u00fcller2020WindTurbineSCADAAlarms' on page 1 "
    assert len(head.encode()) == 79
    (repo / "main.log").write_bytes(f"{head}\nundefined on input line 3.\n".encode())
    result = ll.run(["main.log"])
    assert not result.passed


def test_log_summary_line_is_flagged(repo: Path) -> None:
    (repo / "main.log").write_text("LaTeX Warning: There were undefined references.\n")
    assert not ll.run(["main.log"]).passed


def test_log_missing_or_clean_passes_and_names_missing(repo: Path) -> None:
    (repo / "main.log").write_text("Output written on main.pdf (20 pages).\n")
    result = ll.run(["main.log", "absent.log"])
    assert result.passed
    assert "absent.log" in result.message


def test_log_unconfigured_passes(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ll, "LOGS", [])
    assert ll.run(None).passed
