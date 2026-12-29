# AI usage declaration

This file is the **living record of generative AI use in maui-software-ui**, the
graphical interface for the
[maui-software](https://github.com/maui-software/maui-software) library. It is
the source for the AI disclosure statements required by journals, funders and
theses that use or describe this software. The library keeps its own record in
its `AI_USAGE.md`.

## Rules

- **Every merge into `main` updates this file in the same pull request.**
  - This includes merges where no AI was used: say so explicitly.
  - The one exception is Dependabot's version-bump PRs: the bot cannot edit this
    file and uses no generative AI, so the CI check skips them. A human who adds
    commits to such a PR adds an entry as usual.
  - The new entry's first line names the pull request as `#<number>`.
  - The CI check `.github/workflows/ai_usage.yml` fails the PR otherwise.
- **Agents** follow the `maui-ai-disclosure` skill of the maui-software
  repository (`.claude/skills/maui-ai-disclosure/SKILL.md`), which is plain
  Markdown that any agent can read.
- **Humans** add their entry by hand, in the same format.
- **AI tools are never authors.** The human contributors who reviewed and merged
  the work are responsible for all content, including AI-assisted content.
- **Never guess.** If something is unknown, write `not recorded` (when it can no
  longer be found out) or `to be confirmed` (when someone can still answer).
  List the latter under _Open items_.
- **No personal data.** No e-mails and no prompts that contain private data.
  Full conversation transcripts stay on the contributor's machine and are
  **not** committed.

## Current summary

Update this section whenever an entry changes the picture.

| Area                                                           | AI use so far                                                                                                      | Tools                          | Human oversight                                             |
| -------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ | ------------------------------ | ----------------------------------------------------------- |
| App code, pages and README (first version, 2025-08)            | to be confirmed (see Open items)                                                                                   | to be confirmed                | Written and committed by the maintainer                     |
| Compatibility with maui-software 0.2.8 (#2)                    | AI-written changes to `app.py`, two pages, the dependencies and `.gitignore`; AI-written tests, CI and this record | Claude Opus 5.5 in Claude Code | Planned by the maintainer (task U0.1 of the library's plan) |
| PyInstaller prototype (branch `spike/pyinstaller-distributed`) | AI-written on 2026-12-23; not merged. Recorded in the library's `AI_USAGE.md` (R.1)                                | Claude Opus 5.5 in Claude Code | Requested by the maintainer                                 |

## Tools inventory

| Tool        | Model / version                     | Developer | Interface                     | Period       |
| ----------- | ----------------------------------- | --------- | ----------------------------- | ------------ |
| Claude Code | Claude Opus 5.5 (`claude-opus-5-5`) | Anthropic | Claude Code VS Code extension | 2026-12-23 → |

## Log

Newest first. One entry per merged pull request. Its first line names the PR as
`#<number>`.

### 2026-12-29 · Make the app work with maui-software 0.2.8 (U0.1)

- **Pull request / branch:** #2, `fix/compat-maui-0.2.8`.
- **Files:** `app.py`, `pages/eda.py`, `pages/spectrograms.py`,
  `pyproject.toml`, `poetry.lock`, `.gitignore`, `utils/__init__.py.backup`
  (removed), `tests/test_import_pages.py` (new), `.github/workflows/tests.yml`
  and `.github/workflows/ai_usage.yml` (new),
  `.github/scripts/check_ai_usage.sh` (copied from maui-software), `AI_USAGE.md`
  (new).
- **Tools:** Claude Opus 5.5 (`claude-opus-5-5`, Anthropic) in Claude Code (VS
  Code extension).
- **Nature of assistance:** bug fixing (calls to renamed or rejected maui APIs,
  `freeze_support`, the server fallback), dependency changes, tests, CI, and
  this record.
- **Extent:** majority. AI-written.
- **Human oversight:** the maintainer approved the task in the library's
  development plan (U0.1) and decided that this repository adopts this record
  with a CI check; the maintainer reviews the PR before merging.
- **Verification:** the new tests pass with maui-software 0.2.8 on Python 3.12,
  and two of them fail on the previous pages (the `histogram_analysis` call and
  the `mean` spectrogram mode).

### Up to 2026-12-23 · History before this record

- 6 commits on `main` (2025-08-19), all by the maintainer. No commit carries an
  AI `Co-Authored-By` trailer.
- Whether generative AI was used to write the first version of the app, its
  pages or its README is **to be confirmed** by the maintainer.

## Open items (to be confirmed by the maintainer)

- AI use, if any, in the first version of the app (`b521f2d`, 2025-08-19) and in
  the README (`f64f101`, `73daf6c`, `29aebc6`): tools, models, parts and extent.
