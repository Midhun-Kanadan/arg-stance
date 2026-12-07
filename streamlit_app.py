"""Streamlit app for validating topic-swap pairs (claim, original topic T, alternative topic T').

The annotator uploads a validation sheet (CSV), answers three checks per pair, and downloads the
filled sheet. Nothing is stored on the server: answers live in the browser session only.
"""

from __future__ import annotations

import re
from typing import Literal

import pandas as pd
import streamlit as st

from annotation_logic import (
    CHECKS,
    NO,
    YES,
    Answer,
    SheetError,
    answers_from_sheet,
    read_sheet,
    sheet_with_answers,
    to_csv_bytes,
)

st.set_page_config(
    page_title="Topic-swap pair validation",
    page_icon=":material/fact_check:",
    layout="centered",
)

# ---------------------------------------------------------------- state
st.session_state.setdefault("sheet", None)  # pd.DataFrame of the uploaded sheet
st.session_state.setdefault("file_name", "")
st.session_state.setdefault("answers", {})  # pair_id -> Answer
st.session_state.setdefault("load_message", None)  # (kind, text) shown after an upload
st.session_state.setdefault("item", 0)  # index of the item shown in the Annotate tab
st.session_state.setdefault("goto_number", 1)

QUESTIONS = {
    "stance": (
        "1. Does the claim clearly take the stated stance under **both** topics?",
        "Yes only if a reasonable reader would say, without hesitation, that the claim argues as "
        "stated under the original topic AND as stated under the alternative topic. No if under "
        "either topic the claim could be neutral, off-topic, on the same side, or only arguably "
        "on the stated side.",
    ),
    "natural": (
        "2. Is the alternative topic a natural debate topic?",
        "Yes if it reads like a motion someone could really propose for a debate "
        '("This house would ..."). No if it is ungrammatical, absurd, or only makes sense as a '
        "way to flip this particular claim.",
    ),
    "negation": (
        "3. Is the alternative topic free of plain negation?",
        'Yes if it is NOT just the original topic with "not", "no", "never", "n\'t" or '
        '"should not" added or removed (or a one-word paraphrase of that). A word with the '
        "opposite meaning, such as ban / legalize or expand / phase out, is fine.",
    ),
}
BadgeColor = Literal["green", "red", "gray"]
STANCE_WORDS: dict[str, tuple[str, str, BadgeColor, str | None]] = {
    "PRO": ("for", "supports", "green", ":material/thumb_up:"),
    "CON": ("against", "opposes", "red", ":material/thumb_down:"),
}

_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]<>()#+\-.!|$~])")


def md_escape(text: str) -> str:
    """Escape Markdown and LaTeX characters so claim text is shown exactly as written."""
    return _MD_SPECIAL.sub(r"\\\1", text)


# ---------------------------------------------------------------- callbacks
def load_file() -> None:
    """Read the uploaded sheet and restore any answers it already contains."""
    uploaded = st.session_state.get("uploader")
    if uploaded is None:
        return
    try:
        df = read_sheet(uploaded.getvalue())
    except SheetError as exc:
        st.session_state.load_message = ("error", str(exc))
        return
    answers, unresolved = answers_from_sheet(df)
    st.session_state.sheet = df
    st.session_state.file_name = uploaded.name
    st.session_state.answers = answers
    for key in list(st.session_state.keys()):  # drop widget values of a previous file
        if isinstance(key, str) and key.startswith(("chk_", "note_")):
            del st.session_state[key]
    done = sum(a.is_complete() for a in answers.values())
    text = f"Loaded {len(df)} pairs from {uploaded.name}; {done} already answered."
    if unresolved:
        text += (
            f" {len(unresolved)} pairs were marked n without a recognized reason; "
            "please answer their checks again."
        )
    st.session_state.load_message = ("success", text)
    st.session_state.item = first_open_item(df, answers)


def first_open_item(df: pd.DataFrame, answers: dict[str, Answer]) -> int:
    """Index of the first pair whose decision is still open (0 if all are done)."""
    for i, pid in enumerate(df["pair_id"]):
        if not answers[str(pid)].is_complete():
            return i
    return 0


def sync_check(pid: str, key: str) -> None:
    """Copy a check widget's value into the answers."""
    st.session_state.answers[pid].checks[key] = st.session_state[f"chk_{key}_{pid}"]


def sync_note(pid: str) -> None:
    """Copy the comment widget's value into the answers."""
    st.session_state.answers[pid].note = st.session_state[f"note_{pid}"]


def go_to(index: int) -> None:
    """Move to another item (clamped to the sheet)."""
    n = len(st.session_state.sheet)
    st.session_state.item = max(0, min(n - 1, index))


def go_to_next_open() -> None:
    """Move to the next pair whose decision is open, wrapping around."""
    df, answers = st.session_state.sheet, st.session_state.answers
    n, start = len(df), st.session_state.item
    for step in range(1, n + 1):
        i = (start + step) % n
        if not answers[str(df["pair_id"].iloc[i])].is_complete():
            st.session_state.item = i
            return


# ---------------------------------------------------------------- pieces of the page
def render_guidelines() -> None:
    """The annotation guidelines, with invented examples (not from the sheet)."""
    st.markdown(
        """
Each item shows **one claim** and **two debate topics**:

* the **original topic (T)**, with the stance the claim takes towards it (for or against), and
* an **alternative topic (T')**, with the stance the claim *should* take towards it.

The stance under T' is always the opposite of the stance under T. Your job is to check whether
the alternative topic really works. Answer three checks; the item is **valid (y)** only if all
three are *Yes*. As soon as one check is *No*, the item is **invalid (n)**.

Judge the claim **as it is written**. Do not edit anything and do not try to repair a bad
alternative topic; an invalid item is simply dropped.
"""
    )
    with st.container(border=True):
        st.markdown("**Check 1: opposite stance**")
        st.markdown(
            "Under T the claim must clearly take the stance shown for T, and under T' it must "
            "clearly take the stance shown for T'. Answer *No* if under either topic the claim "
            "could be neutral, off-topic, on the same side under both topics, or if the stance "
            "is only arguable. When in doubt, answer *No*."
        )
    with st.container(border=True):
        st.markdown("**Check 2: natural topic**")
        st.markdown(
            "T' must read like a debate motion someone could propose, in the style of the "
            "original topics (\"This house would ...\", \"This house believes that ...\"). "
            "Answer *No* if it is ungrammatical, absurd, or only makes sense as a way to flip "
            "this claim."
        )
    with st.container(border=True):
        st.markdown("**Check 3: no plain negation**")
        st.markdown(
            "T' must not be T with \"not\", \"no\", \"never\", \"n't\" or \"should not\" added "
            "or removed, and not a one-word paraphrase of such a negation. A word with the "
            "opposite meaning is allowed (ban / legalize, expand / phase out, "
            "strengthen / abolish)."
        )

    st.subheader("Examples (invented)")
    st.markdown('Claim: *"Smoking causes lung cancer."* Original topic T: '
                '*"This house would ban smoking in public places"*, claim is **for** T.')
    examples = pd.DataFrame(
        [
            ["This house would subsidize tobacco farming", "against", "y", ""],
            ["This house would not ban smoking in public places", "against", "n", "negation"],
            ["This house would promote lung cancer", "against", "n", "unnatural"],
            ["This house would raise taxes on sugary drinks", "against", "n", "stance (off-topic)"],
        ],
        columns=["Alternative topic T'", "Claim should be", "Valid", "Reason"],
    )
    st.table(
        examples,
        hide_index=True,
        alt="Four invented alternative topics: one valid, and one invalid example each for "
        "negation, an unnatural topic, and an unclear stance.",
    )
    st.markdown(
        "The app writes the reason for you: `stance`, `unnatural` or `negation` for each check "
        "answered *No*. Use the optional comment for anything else worth knowing."
    )


def stance_badge(stance: str, topic_label: str) -> None:
    """A badge with icon and words, so the stance is not shown by color alone."""
    word, verb, color, icon = STANCE_WORDS.get(stance, (stance, stance, "gray", None))
    st.badge(f"The claim argues {word} this topic ({verb} it): {stance}", icon=icon, color=color)
    st.caption(topic_label)


def render_item(df: pd.DataFrame, answers: dict[str, Answer]) -> None:
    """One pair: claim, both topics, the three checks, the decision and a comment."""
    n = len(df)
    i = st.session_state.item
    row = df.iloc[i]
    pid = str(row["pair_id"])
    ans = answers[pid]

    with st.container(horizontal=True, vertical_alignment="center"):
        st.button("Previous", icon=":material/arrow_back:", on_click=go_to, args=(i - 1,),
                  disabled=i == 0, key="prev_top")
        st.markdown(f"**Item {i + 1} of {n}**")
        st.button("Next", icon=":material/arrow_forward:", on_click=go_to, args=(i + 1,),
                  disabled=i == n - 1, key="next_top")
        st.button("Next unanswered", icon=":material/skip_next:", on_click=go_to_next_open,
                  type="tertiary", key="next_open")

    with st.container(border=True):
        st.caption("Claim")
        st.markdown(f"#### {md_escape(row['claim'])}")

    col_t, col_tp = st.columns(2)
    with col_t, st.container(border=True, height="stretch"):
        st.caption("Original topic (T)")
        st.markdown(f"**{md_escape(row['T'])}**")
        stance_badge(row["stance_T"], "Stance from the dataset.")
    with col_tp, st.container(border=True, height="stretch"):
        st.caption("Alternative topic (T')")
        st.markdown(f"**{md_escape(row['T_prime'])}**")
        stance_badge(row["stance_T_prime"], "Stance the claim should take here.")

    st.markdown("##### Checks")
    for key, _, _ in CHECKS:
        wkey = f"chk_{key}_{pid}"
        if wkey not in st.session_state:  # restore after the user moved to another item
            st.session_state[wkey] = ans.checks[key]
        label, helptext = QUESTIONS[key]
        st.segmented_control(
            label,
            options=[YES, NO],
            format_func=lambda v: "Yes" if v == YES else "No",
            key=wkey,
            help=helptext,
            on_change=sync_check,
            args=(pid, key),
        )

    decision = ans.decision()
    if decision == "y":
        st.success("All three checks pass.", title="Decision: valid (y)", icon=":material/check_circle:")
    elif decision == "n":
        st.error(f"Reason written to the sheet: {ans.comment() or '-'}",
                 title="Decision: invalid (n)", icon=":material/cancel:")
    else:
        st.info("Answer the checks. One *No* is enough to make the item invalid.",
                title="Decision: open", icon=":material/pending:")

    nkey = f"note_{pid}"
    if nkey not in st.session_state:
        st.session_state[nkey] = ans.note
    st.text_area(
        "Comment (optional)",
        key=nkey,
        on_change=sync_note,
        args=(pid,),
        height=80,
        placeholder="Anything unusual about this item",
    )

    with st.container(horizontal=True, horizontal_alignment="right"):
        st.button("Previous", icon=":material/arrow_back:", on_click=go_to, args=(i - 1,),
                  disabled=i == 0, key="prev_bottom")
        st.button("Next", icon=":material/arrow_forward:", on_click=go_to, args=(i + 1,),
                  disabled=i == n - 1, type="primary", key="next_bottom")


def render_overview(df: pd.DataFrame, answers: dict[str, Answer]) -> None:
    """All items with their decisions; choose an item number to jump to it."""
    rows = []
    for i, pid in enumerate(df["pair_id"]):
        a = answers[str(pid)]
        decision = a.decision()
        rows.append({
            "Item": i + 1,
            "Decision": {"y": "valid (y)", "n": "invalid (n)"}.get(decision, "open"),
            "Comment": a.comment(),
            "Claim": df["claim"].iloc[i],
        })
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        alt="Decision and comment for every item of the sheet.",
        column_config={"Item": st.column_config.NumberColumn(width="small")},
    )
    with st.container(horizontal=True, vertical_alignment="bottom"):
        target = st.number_input("Go to item", min_value=1, max_value=len(df), step=1,
                                 key="goto_number")
        st.button("Open item", icon=":material/open_in_new:", on_click=go_to,
                  args=(int(target) - 1,), key="goto_button")
    st.caption("After opening an item, switch to the Annotate tab.")


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Topic-swap validation")
    st.file_uploader(
        "Upload your validation sheet (CSV)",
        type=["csv"],
        key="uploader",
        on_change=load_file,
        help="The CSV file you received, or a file you downloaded from this app earlier to continue.",
    )
    message = st.session_state.load_message
    if message is not None:
        kind, text = message
        (st.error if kind == "error" else st.success)(text)

    sheet = st.session_state.sheet
    if sheet is not None:
        answers = st.session_state.answers
        done = sum(a.is_complete() for a in answers.values())
        n_valid = sum(a.decision() == "y" for a in answers.values())
        st.progress(done / len(sheet), text=f"{done} of {len(sheet)} answered")
        with st.container(horizontal=True):
            st.metric("Valid (y)", n_valid)
            st.metric("Invalid (n)", done - n_valid)
        st.download_button(
            "Download annotations (CSV)",
            data=to_csv_bytes(sheet_with_answers(sheet, answers)),
            file_name=st.session_state.file_name or "annotations.csv",
            mime="text/csv",
            icon=":material/download:",
            type="primary",
            width="stretch",
            on_click="ignore",
        )
        st.warning(
            "Your answers are kept only in this browser tab. Reloading or closing the page "
            "loses them, so download regularly. To continue later, upload the downloaded file.",
            icon=":material/warning:",
        )
        if done == len(sheet):
            st.success("All items answered. Download the file and send it back.",
                       icon=":material/task_alt:")

# ---------------------------------------------------------------- main page
st.title("Validating topic-swap pairs")

if st.session_state.sheet is None:
    st.markdown(
        "This tool helps you check pairs of debate topics for a research study on how language "
        "models recognize the stance of an argument. It takes about 20 to 30 seconds per item."
    )
    with st.container(border=True):
        st.markdown(
            """
**How it works**

1. Read the guidelines below (about five minutes).
2. Upload the CSV file you received, using the sidebar on the left.
3. Answer three checks for every item. Your answers are saved as you click.
4. Download the filled file from the sidebar and send it back unchanged in name and format.

Your file is processed only in your browser session and is not saved on the server.
Please work on your own and do not discuss items with other annotators.
"""
        )
    st.header("Guidelines")
    render_guidelines()
else:
    sheet = st.session_state.sheet
    answers = st.session_state.answers
    tab_annotate, tab_guidelines, tab_overview = st.tabs(["Annotate", "Guidelines", "Overview"])
    with tab_annotate:
        render_item(sheet, answers)
    with tab_guidelines:
        render_guidelines()
    with tab_overview:
        render_overview(sheet, answers)
