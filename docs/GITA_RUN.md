# Running the Gītā pipeline

How to translate a chapter (or a range of verses) with the session pipeline, resume it, run it step by step in
ChatGPT, find the results, read the checks, and see what it cost. The design is `docs/GITA_PIPELINE_SPEC.md`;
the code is `scripts/gita/translate/` (`run.py`, `session.py`) over the source layers in `scripts/gita/sources/`.

## What you need

- A Python with the pipeline's packages (`pronouncing`, `indic_transliteration`; Vidyut for the source layers).
  Below it is called `PY`.
- The Codex CLI, logged in, for the automatic mode. The model and effort come from `GITA_MODEL` (default
  `gpt-6-astra`) and `GITA_EFFORT` (default `high`); Codex runs with `CODEX_HOME=$GITA_CODEX_HOME`
  (default `~/.codex-gita`).
- The private stores under `internal/gita_pipeline/` (grammar, lexical, usage, English dictionary, packets).

## Run a chapter

```
PY scripts/gita/translate/run.py --chapter 7                 # the whole chapter, then its consistency pass
PY scripts/gita/translate/run.py --loci 7.1-7.12 --size 4    # verses 7.1–7.12 in passages of 4 verses
PY scripts/gita/translate/run.py --loci 7.1-7.3,7.4-7.7      # passages given explicitly
PY scripts/gita/translate/run.py --loci 7.1-7.3 --dry        # prepare and write the first prompt; no call
PY scripts/gita/translate/run.py --book                      # the book-end consistency pass
```

Each passage goes through these calls in order (M1 understand the Sanskrit; M2-A what the writer looks for; code
answers from the dictionaries; M2-B the line; M2-C only on hard errors; M4 the witnesses; M2-D readings to add;
M5 review and revision), with code checks between them. `--run NAME` names the run (default `ch7` or
`loci-…`). `--no-promote` keeps the rows out of the book library; `--rebase` promotes although the book changed
since the run started.

### Paste-in instruction for Codex or Claude Code

> In the vt-gita-fix worktree, run `PY scripts/gita/translate/run.py --chapter 7` and wait for it to finish. Do not
> edit any file. If it stops with status `blocked`, open the named passage's `record.json`
> (`internal/gita_pipeline/run/ch7/passages/<passage>/record.json`) and report its `blocked` text,
> `hard_errors`, `open_findings` and `budget`. If it stops with `outcome unknown`, report it and do not rerun with
> `--retry` unless told to. When it finishes, run `PY scripts/gita/translate/milestone.py ch7 --loci 7.1-7.30` and
> report the status of every passage, the `cost` block of `internal/gita_pipeline/run/ch7/report.json`, and the
> milestone's `owner_rows`, `order`, `contamination`, `code_errors` and `unapplied_edits`. Quote numbers exactly.

## Resume

Rerun the same command. Every call is a checkpoint written before it is sent, and its raw answer is saved before it
is read. A finished call is reused when its prompt, thread, inputs and model settings are unchanged; a changed
input re-runs that call and every later call of the passage (the old checkpoints move to `calls/stale/`).

A call that timed out, or a process that died during a call, leaves the call `outcome_unknown`: it may have been
paid for, so it is never re-sent silently. Rerun with `--retry` to pay for it again. A call whose answer failed its
contract after one correction is `failed`; `--retry` re-sends it too.

## ChatGPT, step by step

The same state machine, one prompt at a time:

1. `PY scripts/gita/translate/run.py --loci 7.1-7.3 --export-next DIR` writes the next prompt to
   `DIR/<passage>.NN-CALL.aN.prompt.txt`. Its first line says **START A NEW CONVERSATION** or **CONTINUE the
   conversation '…'**; follow it, paste the prompt, and save ChatGPT's answer (the JSON object) as a file in `DIR`.
2. `PY scripts/gita/translate/run.py --import DIR/answer.json` checks that the answer belongs to the pending call,
   validates it, runs code's steps, and writes the next prompt. An answer that fails its contract gets a correction
   prompt in the same conversation.

Repeat step 2 until the run reports `committed` or `blocked`.

## Where results land

`internal/gita_pipeline/run/<RUN>/`:

| Path | What it holds |
|---|---|
| `run.json` | the policy and book-library hashes pinned when the run started |
| `passages/<a>-<b>/record.json` | the passage: status, the prepared Sanskrit (words, forks, form facts), who got a full usage sheet and why, M1's reading, the final lines with their decisions and form facts, the cited dictionary senses, review findings and edits, hard errors, facts, cost |
| `passages/<a>-<b>/calls/NN-CALL.json` | one checkpoint per call, with `.aN.prompt.txt` (each attempt's prompt) and `.aN.raw.txt` (the answer) |
| `passages/<a>-<b>/dry/M1.prompt.txt` | the first prompt of a dry run |
| `library/rows.json`, `library/base.json` | the run's library of decisions, and the book as pinned |
| `chapter/<n>/calls/`, `book/calls/` | the consistency calls and their `report.json` |
| `report.json` | the run's status per passage and its cost |
| `milestone/` | `checks.json`, `blind_packet.md`, `blind_key.json`, `gold_score.json` (from `milestone.py`) |

The book library is `internal/gita_pipeline/library/book.json`.

For the site, `PY scripts/gita/translate/publish_session.py RUN 7` writes one `producer-AA-BB.json` per committed
passage to `internal/sanskrit_reviews/gita/ch7/`; then `PY scripts/build_gita_chapter_reader.py 7 --check-only`
lists whatever the shards still lack (it refuses, and writes nothing, while any check fails).

## Reading the checks

- **Status.** `committed`: the lines passed every hard check, no material finding is open, and the library rows
  were written. `blocked`: the record's `blocked` says why (a budget overrun with the size of each layer, hard
  errors left after two corrections, an open material finding, a failed or unknown call). `pending`: a ChatGPT
  prompt waits for its answer. `dry`: prepared only.
- **`hard_errors`** block the passage: the slotted line does not parse or does not equal the line; an owner row
  broken on the English of the word it governs (either line); a cited dictionary sense that does not exist; a kept
  or formed word without the English candidates checked; a fork reading neither line holds.
- **`facts`** never block; the writer and the reviewer answer them: a cited sense that is not the dictionary's
  first; two Sanskrit roots given one English word; a root echo not heard in the English; a verse-initial or
  verse-final word moved; an unslotted particle; a departure from a precedent.
- **Form facts** (`prepared.verses[].form_facts`, `final.verses[].form`): the metre and pādas with their words, the
  emphatic positions, sound repeats and root echoes of the Sanskrit; for each English line, syllables and stress
  per pāda through the slots (from the CMU dictionary; words it lacks are marked unknown) and the word order
  against the Sanskrit. They are measurements, not errors.
- **`budget`**: the M1 material per layer, in characters, against 35,000 per verse; the cuts applied are listed.
- **`milestone.py RUN --loci …`**: owner rows on the aligned English (both lines); no commentator name or witness id
  in any prompt before the witness call; no rulebook example or test answer in any prompt; the final hard errors
  (errors fixed during the run are counted separately); edits reported applied that the final lines do not hold.
  `--gold FILE` scores M1's fork choices, senses and echoes against a pre-registered gold, by code.

## Cost

`report.json` → `cost`: tokens (input, cached input, output), model seconds and end-to-end seconds for each
completed passage, totals for the whole run (finished or not), and the run's end-to-end seconds. `milestone.py`
reports the same split: the completed passages with their cost per verse, and the whole run including blocked
passages and the consistency calls. Model seconds are the time the model took; end-to-end seconds include
preparing the sources and code's checks. A resumed passage's reused calls are counted once, from their checkpoints.
