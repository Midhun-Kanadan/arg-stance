"""Tests for the CSV logic and a headless run of the app (synthetic fixture, no study data)."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from annotation_logic import (
    NO,
    YES,
    Answer,
    SheetError,
    answers_from_sheet,
    read_sheet,
    sheet_with_answers,
    to_csv_bytes,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "sample_sheet.csv"


def test_decision_rules() -> None:
    a = Answer()
    assert a.decision() == "" and not a.is_complete()
    a.checks = {"stance": YES, "natural": YES, "negation": None}
    assert a.decision() == ""
    a.checks["negation"] = YES
    assert a.decision() == "y" and a.comment() == ""
    a.checks["natural"] = NO
    a.checks["stance"] = NO
    a.note = " odd wording "
    assert a.decision() == "n" and a.is_complete()
    assert a.comment() == "stance; unnatural; odd wording"
    b = Answer(checks={"stance": None, "natural": NO, "negation": None})
    assert b.decision() == "n" and b.comment() == "unnatural"


def test_read_sheet_keeps_text_exactly() -> None:
    df = read_sheet(FIXTURE.read_bytes())
    assert list(df["pair_id"]) == ["X001", "X002", "X003"]
    assert df.loc[1, "claim"] == 'Prices rose by 2–3% after the "reform" ($5 per item)'
    assert (df["valid (y/n)"] == "").all()


def test_read_sheet_rejects_wrong_files() -> None:
    with pytest.raises(SheetError, match="missing"):
        read_sheet(b"a,b\n1,2\n")
    with pytest.raises(SheetError):
        read_sheet(b"")
    dup = FIXTURE.read_text(encoding="utf-8") + FIXTURE.read_text(encoding="utf-8").splitlines()[1] + "\n"
    with pytest.raises(SheetError, match="duplicates"):
        read_sheet(dup.encode("utf-8"))


def test_round_trip_through_download() -> None:
    df = read_sheet(FIXTURE.read_bytes())
    answers, _ = answers_from_sheet(df)
    answers["X001"].checks = dict.fromkeys(answers["X001"].checks, YES)
    answers["X002"].checks = {"stance": NO, "natural": YES, "negation": NO}
    answers["X002"].note = "see claim"
    out = sheet_with_answers(df, answers)
    raw = to_csv_bytes(out)
    again = read_sheet(raw)
    assert list(again.columns[:9]) == list(df.columns)  # original columns first, unchanged
    assert list(again["valid (y/n)"]) == ["y", "n", ""]
    assert again.loc[1, "comment"] == "stance; negation; see claim"
    restored, unresolved = answers_from_sheet(again)
    assert not unresolved
    assert restored["X002"].checks == answers["X002"].checks
    assert restored["X002"].note == "see claim"
    assert again.loc[1, "claim"] == df.loc[1, "claim"]


def test_resume_from_sheet_without_check_columns() -> None:
    df = read_sheet(FIXTURE.read_bytes())
    df["valid (y/n)"] = ["y", "n", "n"]
    df["comment"] = ["", "unnatural; strange", "something else"]
    answers, unresolved = answers_from_sheet(df)
    assert answers["X001"].decision() == "y"
    assert answers["X002"].checks["natural"] == NO and answers["X002"].note == "strange"
    assert unresolved == ["X003"] and answers["X003"].decision() == ""


def _app_with_fixture() -> AppTest:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30)
    df = read_sheet(FIXTURE.read_bytes())
    answers, _ = answers_from_sheet(df)
    at.session_state["sheet"] = df
    at.session_state["answers"] = answers
    at.session_state["file_name"] = "sample_sheet.csv"
    at.session_state["item"] = 0
    return at.run()


def test_app_without_file_shows_guidelines() -> None:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "Validating topic-swap pairs"
    assert any(h.value == "Guidelines" for h in at.header)
    assert len(at.expander) == 4  # practice items with hidden answers
    assert any(s.value == "5. Practice" for s in at.subheader)


def test_app_annotate_and_navigate() -> None:
    at = _app_with_fixture()
    assert not at.exception
    assert "Smoking causes lung cancer" in at.markdown[0].value or any(
        "Smoking causes lung cancer" in m.value for m in at.markdown
    )
    assert any('I am **against** "This house would subsidize tobacco farming", because Smoking '
               "causes lung cancer" in m.value for m in at.markdown)
    for key in ("stance", "natural", "negation"):
        at.button_group(key=f"chk_{key}_X001").set_value(YES).run()
    assert not at.exception
    assert at.session_state["answers"]["X001"].decision() == "y"
    assert any(s.value == "All three checks pass." for s in at.success)

    at.button(key="next_bottom").click().run()
    assert at.session_state["item"] == 1
    at.button_group(key="chk_natural_X002").set_value(NO).run()
    assert at.session_state["answers"]["X002"].decision() == "n"

    at.button(key="prev_top").click().run()  # back to item 1: answers are restored
    assert at.button_group(key="chk_stance_X001").value == YES
    assert at.session_state["answers"]["X002"].decision() == "n"
