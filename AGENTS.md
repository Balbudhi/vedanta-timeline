# Agent Working Rules — vedanta-timeline

Multiple Claude/Codex agents may operate on this repo concurrently. The rules below exist because we have already lost commit-message fidelity once (2026-05-19): a song-page agent ran `git add -A` and swept four other agents' uncommitted work (Sāṅkhya rename, dark theme, search-popover relocation, glossary regex extension) into commits titled "Song page: drag-to-seek" and "Song: final polish — English closer in size to roman." Working tree was clean and the site deployed correctly, but the git log no longer reflects which logical change is in which physical commit.

These rules prevent the recurrence.

## Project purpose and current work

Read [docs/PROJECT_PURPOSE.md](docs/PROJECT_PURPOSE.md) before planning philosophical,
categorical, comparative or article work. It owns the connected reconstruction,
mathematical and integration goals, including the systematic visual account.
Source-first interpretation and mathematical verification are complementary.
Successful bounded models and article releases do not close the broader programme.
Use the current research index to locate active work; dated plans and completion
audits retain only their stated historical scope. Preserve other agents' ownership.

## Finding local sources

Start source research at `docs/SOURCE_LOCATOR.md`. It maps the repository corpus,
external tradition collections, secondary scholarship, and grammar library.
The external philosophy collections now live in the existing private companion
`/Users/eeshan/Dev/parishishta/materials/collections/`. Use that owner for new
private or unreviewed holdings; do not create loose Dev libraries or copy restricted
editions into this public repository. Source role and release permission differ.
For Sāṅkhya, Nyāya–Vaiśeṣika, and Vijñānabhikṣu, read the linked collection
`README.md` and `SOURCES.md` before searching the web or reporting a work missing.
Presence in an acquisition manifest does not mean a text is verified for publication.

## UI design authority

Read and follow `docs/UI_DESIGN_STANDARD.md` before changing public layout,
responsive behavior, reader controls, icons, sharing, full-screen behavior, or
interaction feedback. Reuse its stable control system instead of introducing a
second shape or a duplicate action inside content.

## How we translate Sanskrit

All Sanskrit on this site — root text **and** commentary — is translated and
presented per **`docs/SANSKRIT_TRANSLATION_STANDARD.md`**: literal and faithful to
the grammar, **word-by-word interactive** (tap a word for its morpheme-by-morpheme
translation + grammar + glossary link), bidirectional highlight, voice-by-voice
commentary, source script followed by IAST and literal English, and integrated
with the site glossary. Commentary is translated where a reader includes it; the
whole-Gītā readers (`gita/chN/`) are root text only by the owner's decision of
2026-11-08. Reference implementation: `gita/ch12/` (the chapter-12 pilot) + `assets/gita.js`
(`window.GitaReader`); the older `gita/sthitaprajna/`, `gita/kama/` and `gita/ch5/`
predate the consolidated standard and are migrated under its §10. Follow this
standard for any new Sanskrit text. The whole-Gītā translation is documented in
`docs/GITA_FULL_TRANSLATION_PLAN.md` (goal, method, current state, roadmap); English
is chosen per `docs/gita_briefs/ENGLISH_CRAFT.md`; the code and how to run it are in
`scripts/gita/translate/README.md`. Superseded Gītā documents are in `docs/history/gita/`.

The shared grammatical-text library is `/Users/eeshan/Dev/prakriya/sources/`.
Read its `README.md`, clean-witness manifest, and the relevant Sanskrit
`sources/primary/` / paired `sources/raw/` witnesses for derivation work. The
`prakriya` interpreter is unfinished: do not invoke it, its generated form
tables, or its traces as analysis or authority. Use the texts; derive and review
the public analysis in this project.

## Content evidence rule

Before adding or rewriting a public thinker, work, citation, glossary, reader,
or comparative claim, read `docs/EDITORIAL_DATA_STANDARD.md` and
`docs/CONTENT_AND_SOURCE_STANDARD.md`, then follow `.agent/EDITORIAL_WORKFLOW.md`.
Use `scripts/report_editorial_readiness.js --json` to form a source batch and
`scripts/report_content_impacts.js --changed <source-path>` before revision.
Audit/queue work may identify gaps; it
does not authorize filling them with uncited prose, inferred dates, generated
Sanskrit, or unverified quotations.

## Hard rules

1. **Stage by path, never by wildcard.** Do not run `git add -A`, `git add .`, `git add -u`, or `git commit -a`. Stage the specific files you changed: `git add path/to/file1 path/to/dir/file2`. If you do not know which files are yours, run `git diff --name-only` *before* you start and again before you commit; the delta is your scope.

1a. **Verify the staged diff before committing.** Even after `git add <file>`, another agent's unstaged edits to that same file get caught in your commit. Run `git diff --cached` immediately before `git commit` and confirm the diff only contains your scope. If it contains other agents' work, **`git restore --staged <file>` and break your edits out into a path-scoped patch** (e.g. apply your changes to a separate working copy, or use `git add -p` to interactively pick only your hunks). The 2026-05-19 dark-theme commit (`00fde3a`) bundled the search-merge agent's `.search-popover` deletion alongside the dark-theme rewrite because this check was skipped.

2. **Commit your own scope, do not adopt other agents' uncommitted work.** If `git status` shows modifications outside your scope at commit time, those belong to another agent. Do not stage them. Do not stash them blindly either — the other agent may be mid-edit. Leave them alone.

3. **One coherent logical change per commit.** Commit messages must accurately describe the diff. If your changes span two unrelated logical units, write two commits.

4. **Pull before push, push immediately after commit.** Rebase any local commits onto `origin/main` (`git pull --rebase origin main`) before pushing. Do not let local commits accumulate; the longer you sit on local commits, the more likely another agent has already pushed.

5. **Never force-push to `main`.** History on `main` is shared. Even when a commit message is wrong, leave it — see the recovery section.

6. **Do not edit files outside your declared scope.** If you discover a bug in another scope while reading code, file it as an issue or note it in `internal/mobile_audit/ISSUES.md` rather than fixing it in your commit.

## Scope conventions

Agents are expected to declare a scope before they start. Typical scopes:

- **Content / data** — touches `data/`, `docs/`, `scripts/`, `README.md`, content-side audit files. Does not touch `assets/`, `index.html`, or `internal/`.
- **UI / UX** — touches `index.html`, `assets/app.js`, `assets/style.css`, `assets/song.js` (only the UI of the song page, not its lyrics data), `internal/mobile_audit/`.
- **Song page** — touches `assets/song.js`, `assets/song.css`, `bhakti/`, the song's data files. Does not touch `index.html` (which is the timeline app's shell) or `assets/app.js` (timeline-app logic).
- **Audit / scripts** — touches `scripts/`, `audit/`, `internal/tools/`. May read everything; only writes to its scope.

Cross-scope edits are allowed when genuinely necessary, but they must be called out in the commit message: `UI: dark-theme [+ content: 3 string fixes in data/glossary/]`.

## Working-directory hygiene

Before starting, run `git status` and `git diff --name-only`. Save the output mentally as your "pre-state." Anything outside that diff at commit time is foreign.

If you must stash to switch contexts, use a named stash: `git stash push -u -m "agent-A: <description>"`. Pop your *own* stash by name, never `git stash pop` blindly.

If you are running with the Bash sandbox restrictions and `git commit -a` looks tempting because individual paths trigger a prompt, **prompt the user instead.** Don't bypass scope by widening the stage.

## Commit message format

```
<scope>: <one-line summary of the actual diff>

<paragraph explaining why, if non-trivial>
```

Examples that are correct:
- `Content: rename Sāṃkhya → Sāṅkhya throughout editorial text`
- `UI: move glossary search from topbar into a popover with a summon button`
- `UI: dark theme — sun/moon toggle, CSS-variable palette, persisted in localStorage`
- `Song: drag-to-seek progress bar, centered lyrics column`

Examples that should never appear (real cases from 2026-05-19, do not repeat):
- "Song page: drag-to-seek on the player + centered lyrics" *with* a diff that touches `assets/style.css` dark-theme tokens, `data/articles/source/sankhya-anirban.md`, and 32 mobile-audit screenshots.
- "Song: final polish — English closer in size to roman" *with* a diff that renames `data/thinkers/gaudapada-samkhya.json → gaudapada-sankhya.json`.

## Recovery — what to do when you find a polluted commit

Do not rewrite history. Instead:

1. Add a clarifying note to `internal/mobile_audit/commit_log.md` (the agent-maintained log of "what is actually in which commit when the message is wrong"). Format:
   ```
   - <sha> "<wrong message>" → actually contains: <real list of logical changes>
   ```
2. Make sure subsequent commits are correctly labeled.
3. If a future commit needs to reference a polluted predecessor, use the actual `git log -- <path>` data, not the commit subjects.

## Live site

The repo and the site are both public, but they are **not the same surface**. The Pages build publishes an explicit allow-list (`index.html`, `CNAME`, `robots.txt`, `assets/`, `gita/`, `data/` minus `sources/` and `editorial/`); everything else — agent instructions, audits, notes, tooling — stays in the repository and is never served from the site's origin. If you add a directory the site must serve, add it to that allow-list in `.github/workflows/deploy-pages.yml`; do not switch the build back to an exclude-list. The repo deploys to `https://vedanta.eeshan.xyz/` (which `https://balbudhi.github.io/vedanta-timeline/` 301-redirects to) on every push to `main`. Verify HTTP 200 + spot-check your specific fix is visible after pushing. Auto-deploy takes ~30–90 seconds.

## Coordination signals

If you see another agent's modifications in `git status` and you need to commit, you have two options:

- **Wait** — finish reading, idle for 60 seconds, re-check `git status`. If the other agent is actively editing, files will keep changing.
- **Stash your own work, let the other agent finish, then re-apply** — `git stash push -u -m "<your-scope>"`, wait for the other agent's commit on `origin/main`, `git pull --rebase`, then `git stash pop`.

If you cannot determine whether files belong to you or another agent, **stop and ask the user.** Better to pause than to mis-attribute a diff.
