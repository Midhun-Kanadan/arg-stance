"""Pure logic for the topic-swap validation sheets (no Streamlit imports, so it can be unit-tested).

A sheet has one row per pair: a claim, its original topic T with the gold stance under T, and an
alternative topic T' with the stance the claim should take under T'. The annotator answers three
checks per pair; the pair is valid ("y") only if all three pass, otherwise invalid ("n") with the
failed checks as the reason in `comment`.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field

import pandas as pd

REQUIRED_COLUMNS = ["pair_id", "claim", "T", "stance_T", "T_prime", "stance_T_prime"]
VALID_COLUMN = "valid (y/n)"
COMMENT_COLUMN = "comment"

# Each check: session key suffix, the reason code written to `comment` when it fails, and the
# extra output column that records the answer (so a downloaded file can be resumed exactly).
CHECKS = [
    ("stance", "stance", "check_opposite_stance"),
    ("natural", "unnatural", "check_natural_topic"),
    ("negation", "negation", "check_no_negation"),
]
CHECK_KEYS = [c[0] for c in CHECKS]
REASON_CODES = {c[1] for c in CHECKS}
YES, NO = "yes", "no"


@dataclass
class Answer:
    """The annotator's answers for one pair. A check is YES (passes), NO (fails) or None (open)."""

    checks: dict[str, str | None] = field(default_factory=lambda: dict.fromkeys(CHECK_KEYS))
    note: str = ""

    def is_complete(self) -> bool:
        """True when the decision is determined: any check failed, or all three passed."""
        values = list(self.checks.values())
        return NO in values or all(v == YES for v in values)

    def decision(self) -> str:
        """'y' if all checks pass, 'n' if any fails, '' while the decision is still open."""
        values = list(self.checks.values())
        if NO in values:
            return "n"
        if all(v == YES for v in values):
            return "y"
        return ""

    def comment(self) -> str:
        """Failed reason codes (in check order) followed by the free-text note, joined by '; '."""
        parts = [reason for key, reason, _ in CHECKS if self.checks[key] == NO]
        if self.note.strip():
            parts.append(self.note.strip())
        return "; ".join(parts)


class SheetError(ValueError):
    """Raised when an uploaded file is not a validation sheet."""


def read_sheet(raw: bytes) -> pd.DataFrame:
    """Read an uploaded CSV as strings and check that it has the columns of a validation sheet."""
    try:
        df = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise SheetError(f"The file could not be read as a UTF-8 CSV file ({exc}).") from exc
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise SheetError("The file is missing these columns: " + ", ".join(missing) + ".")
    if df.empty:
        raise SheetError("The file has no rows.")
    if df["pair_id"].duplicated().any():
        raise SheetError("The column pair_id contains duplicates.")
    for col in (VALID_COLUMN, COMMENT_COLUMN):
        if col not in df.columns:
            df[col] = ""
    return df


def answers_from_sheet(df: pd.DataFrame) -> tuple[dict[str, Answer], list[str]]:
    """Restore answers from a (partly) filled sheet.

    Uses the check columns when present (files downloaded from this app). Otherwise derives them:
    'y' means all checks passed; 'n' marks the checks named by reason codes in `comment`.
    Returns the answers and the pair ids of 'n' rows whose failed check could not be recovered.
    """
    answers: dict[str, Answer] = {}
    unresolved: list[str] = []
    has_check_cols = all(col in df.columns for _, _, col in CHECKS)
    for _, row in df.iterrows():
        ans = Answer()
        tokens = [t.strip() for t in str(row[COMMENT_COLUMN]).split(";") if t.strip()]
        ans.note = "; ".join(t for t in tokens if t not in REASON_CODES)
        valid = str(row[VALID_COLUMN]).strip().lower()
        if has_check_cols:
            for key, _, col in CHECKS:
                value = str(row[col]).strip().lower()
                ans.checks[key] = value if value in (YES, NO) else None
        elif valid == "y":
            ans.checks = dict.fromkeys(CHECK_KEYS, YES)
        elif valid == "n":
            failed = {key for key, reason, _ in CHECKS if reason in tokens}
            if failed:
                for key in CHECK_KEYS:
                    ans.checks[key] = NO if key in failed else None
            else:
                unresolved.append(str(row["pair_id"]))
        answers[str(row["pair_id"])] = ans
    return answers, unresolved


def sheet_with_answers(df: pd.DataFrame, answers: dict[str, Answer]) -> pd.DataFrame:
    """Return a copy of the sheet with `valid (y/n)`, `comment` and the three check columns filled."""
    out = df.copy()
    for key, _, col in CHECKS:
        out[col] = [answers[str(pid)].checks[key] or "" for pid in out["pair_id"]]
    out[VALID_COLUMN] = [answers[str(pid)].decision() for pid in out["pair_id"]]
    out[COMMENT_COLUMN] = [answers[str(pid)].comment() for pid in out["pair_id"]]
    return out


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a sheet as UTF-8 CSV (no index), the format of the original sheets."""
    return df.to_csv(index=False, lineterminator="\n").encode("utf-8")
