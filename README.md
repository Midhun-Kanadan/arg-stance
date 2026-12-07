# Topic-swap pair validation

A small Streamlit app for checking topic-swap pairs. Each pair has one claim, its original debate
topic T (with the claim's stance towards T), and an alternative topic T' (with the stance the claim
should take towards T'). The annotator answers three checks per pair, and the app writes the
decision to the sheet.

The app does not contain any data. Annotators upload their sheet (CSV), and the app keeps the
answers in their browser session only. Nothing is stored on the server.

## For annotators

1. Open the app link you received.
2. Read the guidelines on the start page and try the four practice items (about ten minutes).
   No background in argumentation is needed.
3. Upload the CSV file you received (sidebar, "Upload your validation sheet").
4. For every item, answer the three checks:
   1. Are both "because" sentences ("I am for / against [topic], because [claim].") clear,
      sensible arguments?
   2. Does the alternative topic sound like a real debate proposal?
   3. Is the alternative topic more than the original topic with a "not"?

   The item is valid (y) only if all three are Yes. One No makes it invalid (n), and the app
   writes the failed check as the reason (`stance`, `unnatural`, `negation`). You can add a comment.
5. Download the filled file ("Download annotations (CSV)" in the sidebar) and send it back
   without renaming or editing it.

Reloading or closing the page loses unsaved answers, so download regularly. To continue later,
upload the file you downloaded; your answers are restored.

## Output format

The downloaded CSV keeps all columns of the uploaded sheet in the same order and fills:

| column | content |
|---|---|
| `valid (y/n)` | `y`, `n`, or empty while the item is open |
| `comment` | the failed checks (`stance`, `unnatural`, `negation`, joined by `; `), then the free comment |
| `check_opposite_stance`, `check_natural_topic`, `check_no_negation` | `yes`, `no` or empty (appended; used to resume) |

## Run locally

```bash
conda create -n stance-annotation python=3.12
conda activate stance-annotation
pip install -r requirements.txt pytest
streamlit run streamlit_app.py
python -m pytest tests
```

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (no CSV files: `.gitignore` excludes them, except the test fixture).
2. On https://share.streamlit.io choose "Create app", select the repository, branch `main`,
   and the main file `streamlit_app.py`.
3. Share the app URL with the annotator, and send the sheet separately (for example by e-mail).
