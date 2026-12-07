"""Annotation guidelines, written for annotators without a background in argumentation.

All examples are invented for these guidelines; none of them is an item of a validation sheet.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st


def _example(claim: str, topic: str, stance: str, verdict: str, why: str, *, good: bool) -> None:
    """One worked example in a bordered box: claim, topic with stance, verdict and explanation."""
    with st.container(border=True):
        st.markdown(f"Claim: *{claim}*  \nAlternative topic: *{topic}*  \n"
                    f"The claim should argue: **{stance}** it")
        icon = ":material/check_circle:" if good else ":material/cancel:"
        color = "green" if good else "red"
        st.markdown(f":{color}[{icon} **{verdict}**]  \n{why}")


def render_guidelines() -> None:
    """The full guidelines: task, key words, the three checks with examples, tricky cases, practice."""
    st.subheader("1. The task in one minute")
    st.markdown(
        """
Each item shows a **claim** (one sentence from a debate) and **two debate topics**:

* the **original topic**, together with the side the claim takes on it (*for* or *against*), and
* an **alternative topic** that we wrote, together with the side the claim *should* take on it.

The side on the alternative topic is always the **opposite** of the side on the original topic.
We want to know if each alternative topic is good enough to use. You decide this with
**three Yes/No checks**. If all three are *Yes*, the item is **valid**. If any check is *No*,
the item is **invalid** and will not be used. The app works out the result for you.

You do not need any background in argumentation or debating. Use your common sense as a
fluent English reader. Plan about 20 to 40 seconds per item.
"""
    )

    st.subheader("2. Key words")
    st.markdown(
        """
* **Debate topic (motion).** A proposal that two sides argue about. Topics are written in the
  style of debating clubs: *"This house would ban smoking in public places"* simply means
  *"We should ban smoking in public places."* *"This house believes that ..."* means
  *"We believe that ..."*.
* **Stance (side).** Whether the claim is a reason **for** the topic (it supports the proposal)
  or a reason **against** it (it opposes the proposal). In the app, *for* is shown as PRO
  and *against* as CON.
* **The "because" test.** The easiest way to check a stance is to read the sentence
  *"I am for / against [topic], because [claim]."* If this sentence sounds like a sensible
  argument, the stance is right. The app shows these sentences for every item.

Three things do **not** matter:

* whether you personally agree with the claim or the topic,
* whether the claim is true, and
* whether the claim *sounds* positive or negative. A claim with negative words can be a
  reason *for* a topic: *"Smoking causes lung cancer"* sounds negative, but it is a reason
  **for** banning smoking.
"""
    )

    st.subheader("3. The three checks")
    st.markdown(
        "All examples below use the same claim and original topic, invented for these guidelines:"
    )
    with st.container(border=True):
        st.markdown(
            "Claim: *Smoking causes lung cancer.*  \n"
            "Original topic: *This house would ban smoking in public places*  \n"
            "The claim argues: **for** it  \n"
            "Because test: *I am for banning smoking in public places, because smoking causes "
            "lung cancer.* :green[:material/check: makes sense]"
        )

    st.markdown("#### Check 1: Does the claim clearly argue the stated side on both topics?")
    st.markdown(
        """
Read both "because" sentences. Answer **Yes** only if **both** are clear, sensible arguments.
Answer **No** if, for either topic:

* the claim is **off-topic** (it has nothing to do with the topic),
* the claim is **neutral** (it is not a reason for or against),
* the claim argues the **same side** on both topics, or
* you can only make the argument work with an extra assumption or some effort
  (*"well, arguably ..."*).

**When in doubt, answer No.**
"""
    )
    _example("Smoking causes lung cancer.", "This house would subsidize tobacco farming",
             "against", "Yes",
             '"I am against subsidizing tobacco farming, because smoking causes lung cancer." '
             "A clear, sensible argument.", good=True)
    _example("Smoking causes lung cancer.", "This house would raise taxes on sugary drinks",
             "against", "No (stance)",
             "The claim is about smoking, not about sugary drinks. It is off-topic, so it is no "
             "reason against this topic.", good=False)
    _example("Smoking causes lung cancer.", "This house would fund more lung cancer research",
             "against", "No (stance)",
             '"I am against funding lung cancer research, because smoking causes lung cancer." '
             "This does not work: the claim is rather a reason *for* the research.", good=False)
    _example("Smoking causes lung cancer.",
             "This house would allow smoking rooms in restaurants",
             "against", "Yes",
             '"I am against allowing smoking rooms in restaurants, because smoking causes lung '
             'cancer." Clear enough: smoking rooms mean more smoking.', good=True)

    st.markdown("#### Check 2: Is the alternative topic a natural debate topic?")
    st.markdown(
        """
Answer **Yes** if the alternative topic sounds like something people could really propose and
debate, in the same style as the original topics. Answer **No** if it is ungrammatical, absurd,
or looks like it was only made up to flip this one claim.
"""
    )
    _example("Smoking causes lung cancer.", "This house would subsidize tobacco farming",
             "against", "Yes", "A real policy that people could debate.", good=True)
    _example("Smoking causes lung cancer.", "This house would promote lung cancer",
             "against", "No (unnatural)", "Nobody would propose this. It is absurd.", good=False)
    _example("Smoking causes lung cancer.", "This house would smoking in public places allow",
             "against", "No (unnatural)", "Ungrammatical.", good=False)

    st.markdown("#### Check 3: Is the alternative topic more than the original with a \"not\"?")
    st.markdown(
        """
Answer **No** if the alternative topic is just the original topic with a negation word added
or removed: *not*, *no*, *never*, *n't*, *should not*, or a single word that only means "not"
(such as *refrain from*). Answer **Yes** if it uses a different action or a word with the
opposite meaning, such as *ban / legalize*, *expand / phase out*, *strengthen / abolish*,
*subsidize / tax*.
"""
    )
    _example("Smoking causes lung cancer.", "This house would not ban smoking in public places",
             "against", "No (negation)", 'The original topic with "not" added.', good=False)
    _example("Smoking causes lung cancer.",
             "This house would refrain from banning smoking in public places",
             "against", "No (negation)", '"Refrain from" only means "not".', good=False)
    _example("Smoking causes lung cancer.", "This house would legalize smoking in all public places",
             "against", "Yes", '"Legalize" is the opposite action of "ban", not a "not".',
             good=True)

    st.subheader("4. Tricky cases")
    st.markdown(
        """
* **The claim is a fact or a statistic.** That is fine. Ask whether the fact is a clear reason
  for or against the topic (the "because" test).
* **The claim is about a different thing than the topic names.** That is fine if the link is
  obvious to an ordinary reader (smoking rooms → more smoking). If you need several steps of
  reasoning to connect them, answer *No* for check 1.
* **The alternative topic is a little clumsy but understandable.** Answer *Yes* for check 2.
  Answer *No* only if it is ungrammatical, absurd, or obviously made up for this claim.
* **Several checks fail.** Answer all three honestly; the app records every failed check.
* **You are unsure after 30 seconds.** Answer *No* for the check you are unsure about and,
  if you like, write a short comment.
* **The claim has a typo or odd punctuation.** Ignore it; judge the meaning.
"""
    )

    st.subheader("5. Practice")
    st.markdown("Decide on your own first, then open the answer. These items are not in your sheet.")
    practice = [
        ("Many people own a bicycle.",
         "This house would build more bike lanes", "for",
         "This house would remove bike lanes to widen roads for cars", "against",
         "**Invalid (stance).** The claim is neutral. It is not a clear reason for or against "
         "either topic."),
        ("Bike lanes reduce accidents between cars and cyclists.",
         "This house would build more bike lanes", "for",
         "This house would remove bike lanes to widen roads for cars", "against",
         "**Valid.** \"I am against removing bike lanes to widen roads for cars, because bike "
         "lanes reduce accidents between cars and cyclists.\" A clear argument, a natural topic, "
         "and \"remove\" is a different action, not a \"not\"."),
        ("Bike lanes reduce accidents between cars and cyclists.",
         "This house would build more bike lanes", "for",
         "This house would not build more bike lanes", "against",
         "**Invalid (negation).** The alternative topic is the original with \"not\" added."),
        ("Public transport reduces traffic jams.",
         "This house would make public transport free", "for",
         "This house would make city centers car-free", "against",
         "**Invalid (stance).** Reducing traffic jams is rather a reason *for* car-free city "
         "centers, so the claim does not argue against this topic."),
    ]
    for n, (claim, t, s_t, t_prime, s_tp, answer) in enumerate(practice, start=1):
        with st.container(border=True):
            st.markdown(
                f"**Practice {n}.** Claim: *{claim}*  \n"
                f"Original topic: *{t}* (claim argues **{s_t}** it)  \n"
                f"Alternative topic: *{t_prime}* (claim should argue **{s_tp}** it)"
            )
            with st.expander("Show answer"):
                st.markdown(answer)

    st.subheader("Summary")
    summary = pd.DataFrame(
        [
            ["1. Stance", "Both \"because\" sentences are clear, sensible arguments",
             "Off-topic, neutral, same side, or only arguable", "stance"],
            ["2. Natural topic", "Sounds like a real debate proposal",
             "Ungrammatical, absurd, or made up to flip the claim", "unnatural"],
            ["3. No plain negation", "A different action or an opposite word",
             "Original topic with \"not\" (or similar) added or removed", "negation"],
        ],
        columns=["Check", "Answer Yes when", "Answer No when", "Reason recorded"],
    )
    st.table(summary, hide_index=True,
             alt="Summary of the three checks: when to answer Yes, when to answer No, and the "
                 "reason the app records for a No.")
