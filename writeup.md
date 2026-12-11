# Week 6 Writeup — AI Code Review & Testing: The Habit Tracker

**Student:** Mustafa Par
**Repository:** https://github.com/MustafaPar/week6-habit-tracker (project in `starter/`)
**Implementation agent:** Claude Code (Claude Opus 5.5), one one-shot prompt per task, run as a fresh sub-agent with no prior context
**AI PR reviewer:** CodeRabbit (GitHub App, default configuration, review profile "CHILL")
**Tasks implemented:** 1 — Streak, 2 — Validation (from `docs/TASKS.md`)

> **How the "manual" review was done (disclosure).** The line-by-line review of each agent
> diff was done by **Claude Code**, not by me: the main session read every changed line of code that a
> separate sub-agent had written, listed 12 findings, and fixed, deferred or documented each one. I
> then received the findings and decisions as a table and approved them. I also installed CodeRabbit.
> So the comparison below is "Claude Code's review, approved by me, vs. CodeRabbit", not a human
> review. Claude Code also set up the guardrails and drafted this writeup. A later check with ChatGPT is
> reported separately in Section 3; it is also an AI review. I have not done an independent line-by-line
> review of my own.

---

## 1. Pull requests

| PR | Task | Commits | CI | AI review |
|---|---|---|---|---|
| [#2](https://github.com/MustafaPar/week6-habit-tracker/pull/2) | Streak | agent [`18232a3`](https://github.com/MustafaPar/week6-habit-tracker/commit/18232a3) → review fixes [`7fca313`](https://github.com/MustafaPar/week6-habit-tracker/commit/7fca313) | [✅ run](https://github.com/MustafaPar/week6-habit-tracker/actions/runs/47693523335) | [walkthrough + risk summary](https://github.com/MustafaPar/week6-habit-tracker/pull/2#issuecomment-7463775819) |
| [#3](https://github.com/MustafaPar/week6-habit-tracker/pull/3) | Validation | agent [`cd841a1`](https://github.com/MustafaPar/week6-habit-tracker/commit/cd841a1) → review fixes [`925d3d4`](https://github.com/MustafaPar/week6-habit-tracker/commit/925d3d4) → AI-review fix [`1afb320`](https://github.com/MustafaPar/week6-habit-tracker/commit/1afb320) | [✅ run](https://github.com/MustafaPar/week6-habit-tracker/actions/runs/47695291870) | [walkthrough + risk summary](https://github.com/MustafaPar/week6-habit-tracker/pull/3#issuecomment-7463775675) |

Each PR description has the problem and approach, commit links, testing done, and tradeoffs.

**Fair comparison PRs.** CodeRabbit reviews a PR's *final* diff. By the time it ran on #2 and #3, the
fixes from Claude Code's review were already in, so it could not "find" what had been fixed. To compare
the two reviews on the same code, Claude Code opened two temporary draft PRs containing **only the agent's unreviewed
one-shot commit**, let CodeRabbit review them, and closed them without merging:
[#4](https://github.com/MustafaPar/week6-habit-tracker/pull/4) (streak, `18232a3`) and
[#5](https://github.com/MustafaPar/week6-habit-tracker/pull/5) (validation, `cd841a1`).

---

## 2. Guardrails (Part I)

**Setup** (commit [`af4171a`](https://github.com/MustafaPar/week6-habit-tracker/commit/af4171a)):
`black==26.12.0` and `ruff==0.17.6` pinned in `requirements-dev.txt`, configured in
`pyproject.toml` (line length 88; ruff rules `E`, `F`, `I`, `B`), black applied once to the starter,
LF line endings enforced with `.gitattributes`, and a GitHub Actions workflow
(`.github/workflows/ci.yml`) that runs all three checks.

```bash
cd starter
pip install -r requirements.txt -r requirements-dev.txt
ruff check .        # lint: pyflakes (F), pycodestyle (E), import order (I), bugbear (B)
black --check .     # formatting; `black .` fixes it
pytest              # behavior; any failing test exits non-zero
```

**What they catch (real runs):**

| Check | Demonstration | Result |
|---|---|---|
| `pytest` | A deliberately failing test (`assert 1 + 1 == 3`) in a throwaway draft PR ([#1](https://github.com/MustafaPar/week6-habit-tracker/pull/1)) | CI run [47693226803](https://github.com/MustafaPar/week6-habit-tracker/actions/runs/47693226803): ruff ✅, black ✅, **Tests (pytest) ❌** `FAILED test_main.py::test_ci_failure_demo - assert (1 + 1) == 3` → job **failure**. PR closed unmerged. |
| `pytest` (local) | Same failing test | `1 failed, 3 passed`, exit code **1** |
| `ruff` (local) | An unused `import os` added as the first line of `main.py` | `F401 'os' imported but unused`, `I001 Import block is un-sorted or un-formatted` (plus `E402` for the imports now below it), exit code **1** |
| `ruff` (starter) | Unmodified starter | `E501 Line too long` ×2 in `main.py` (fixed by the one-time black pass) |
| `black` (starter) | Unmodified starter | `would reformat main.py` |

Both agent implementations passed all three checks as delivered; the guardrails mainly enforced
consistency, while the substantive issues came from review (Section 3).

**CI triggering caveat (unresolved).** The workflow listens to `push` (main) and `pull_request`.
On this account, neither event created any workflow run (checked across three pushes and PR
openings; workflow state "active", repository Actions permissions "enabled / all allowed", GitHub
Status operational). A `workflow_dispatch` request through the API, however, ran immediately.
The cause could not be determined from the CLI/API, so Claude Code added `workflow_dispatch`
(commit [`75a1515`](https://github.com/MustafaPar/week6-habit-tracker/commit/75a1515)) and started
CI on each branch head through the API. The runs are attached to the PR head commits as check runs.

---

## 3. Review comparison

### PR #2 — Streak

**One-shot prompt given to the agent** (verbatim; local paths shortened to `<repo>`):
```text
You are working in the FastAPI + SQLite project at <repo>/starter (git branch feature/streak is already checked out; do not switch branches, commit, or push). Use the Python interpreter at <repo>/.venv/Scripts/python.exe.

Task (from docs/TASKS.md, task 1 "Streak"): add `GET /habits/{id}/streak`, which returns the current run of consecutive days (up to and including today) that have a check-in.

Requirements:
- Implement it in main.py, following the existing code style (sqlite3 + closing(get_db()), plain functions).
- Return 404 with detail "unknown habit" for a habit that does not exist, like the existing checkin endpoint.
- Make "today" controllable in tests without sleeping or depending on the real date.
- Add pytest tests to test_main.py covering: no check-ins, a multi-day streak ending today, a gap that breaks the streak, and the unknown-habit 404.
- Only change main.py and test_main.py. Keep the existing tests passing.
- Before finishing, run from the starter folder: `ruff check .`, `black --check .` and `pytest` (all three must succeed).

When done, report the final diff summary and the output of the three commands.
```

The agent added `get_today()` as a FastAPI dependency (overridable in tests), a 404 check, and a
backwards walk from today over a set of check-in days, plus 5 new tests (8 passed in total).

| # | Claude Code review finding (on `18232a3`) | Decision | CodeRabbit on the same code (#4) |
|---|---|---|---|
| S1 | The habit-exists query + 404 is now duplicated in `add_checkin` and `get_streak` | Fixed: `require_habit()` | Not mentioned |
| S2 | Test setup never checks that the check-in POSTs succeeded, so a broken check-in would still let `streak == 0` tests pass | Fixed: `checkin()` helper asserts 200 | Not mentioned |
| S3 | Spec says "up to and including today", but no test shows future-dated check-ins are ignored | Fixed: new test (21–23 Sep, today 22 Sep → 2) | Not mentioned |
| S4 | No test across a month boundary, the classic place for date-string bugs | Fixed: new test (29 Sep–1 Oct → 3) | Not mentioned |
| S5 | `day` is stored unvalidated, so `"2026-9-22"` is silently ignored by the streak | Deferred to task 2 (PR #3) | Noted on #2 as a "documented and deferred" limitation |
| S6 | "Today" is the server's local date | Documented tradeoff | Noted on #2 ("server-local time") |
| S7 | Every request reads the habit's full check-in history | Documented tradeoff | **Found** (#4, "trivial"): "no application-level bound on the history it reads … Bound the work to the dates needed to find the first gap." |

On the final PR (#2), CodeRabbit posted "No actionable comments", a walkthrough, and a security
summary (merge risk "Minimal"; it confirmed the habit ID is bound as a SQL parameter and that the
clock override only exists in tests).

### PR #3 — Validation

**One-shot prompt given to the agent** (verbatim; local paths shortened to `<repo>`):
```text
You are working in the FastAPI + SQLite project at <repo>/starter (git branch feature/validation is already checked out; do not switch branches, commit, or push). Use the Python interpreter at <repo>/.venv/Scripts/python.exe.

Task (from docs/TASKS.md, task 2 "Validation"): reject empty habit names and malformed `day` values on `POST /habits` / `POST /habits/{id}/checkin` with a 422/400 and a clear message.

Requirements:
- Implement it in main.py, following the existing code style (FastAPI + Pydantic models, plain functions).
- A malformed `day` is anything that is not a real calendar date in ISO format YYYY-MM-DD.
- Valid requests must keep working exactly as before (same status codes and response bodies).
- Add pytest tests to test_main.py covering the rejected inputs and that the error message is clear.
- Only change main.py and test_main.py. Keep the existing tests passing.
- Before finishing, run from the starter folder: `ruff check .`, `black --check .` and `pytest` (all three must succeed). Files must keep LF line endings.

When done, report the final diff summary and the output of the three commands.
```

The agent added Pydantic `field_validator`s (blank names; exact `YYYY-MM-DD` shape + real
calendar date) and 16 new test cases (mostly parametrized; 19 passed in total), including the subtle case that `date.fromisoformat`
also accepts `"20260922"` on Python 3.11+.

| # | Claude Code review finding (on `cd841a1`) | Decision | CodeRabbit on the same code (#5) |
|---|---|---|---|
| V1 | `day_is_iso_date` raises a bare `ValueError` inside `try` just to jump to `except` — hard to read | Fixed: shape check, then a separate calendar check | Not mentioned |
| V2 | Empty-name tests don't assert that nothing was stored (the day tests do) | Fixed: compare habit count before/after | Not mentioned (its walkthrough says the tests "confirm invalid requests do not create check-ins" — true for days only) |
| V3 | Pydantic prefixes messages with `"Value error, "` | Documented tradeoff (custom handler would change every endpoint's error format) | Not mentioned |
| V4 | Valid names are stored untrimmed | Documented tradeoff (spec: valid requests unchanged) | Not mentioned |
| V5 | Validation runs before the habit lookup: malformed day + unknown habit → 422, not 404 | Documented | **Found** on #3: "a malformed check-in now returns 422 before the app checks whether the habit exists; this is an intentional compatibility change" |
| — | *(missed by the Claude Code review)* | Fixed in [`1afb320`](https://github.com/MustafaPar/week6-habit-tracker/commit/1afb320): `pydantic>=2` added to `requirements.txt` | **Found** (#5): "The new Pydantic v2-only import makes every Habit Tracker endpoint unavailable if this revision starts in an existing Pydantic v1 environment … Declare the runtime requirement." |

Claude Code verified the Pydantic finding before acting on it: current FastAPI already requires
`pydantic>=2.9.0`, so a fresh install was never broken. The risk is real only for an existing
environment with an old FastAPI and Pydantic v1. It was still worth a one-line fix, because the code
now depends on a v2-only API. CodeRabbit's incremental review of that commit: "No actionable comments".

### Additional AI-assisted static review (ChatGPT, added 2026-12-11)

After submission, the two agent commits were also checked with ChatGPT. This is an AI-assisted static
review, not an independent manual review by me, and it is not counted in the comparison below. No code was
changed because of it.

| | Streak (`18232a3`) | Validation (`cd841a1`) |
|---|---|---|
| Correctness | The algorithm appears to match the task | The checks for empty names and invalid dates appear correct |
| Naming | Clear; `checkin_days` would be more descriptive than `days` | Clear function and variable names |
| Test gaps | No separate tests for month and year boundaries. A month-boundary test was added later in `7fca313` (S4); there is still no year-boundary test | No explicit test for `null` values |
| API shape | The endpoint and its 404 response are appropriate | The 422 status and the error messages are appropriate |

### Where CodeRabbit was better, and where it was worse

**Better:**
- **Environment and dependency reasoning.** The Pydantic v2 finding is about how the code will be
  *installed and deployed*, not about the diff's logic. Claude Code's review stayed inside the
  changed lines and missed it.
- **Contract and security framing.** Its summaries stated the public contract precisely
  ("unknown habit yields 404 … duplicate dates count once and future dates do not contribute"),
  checked trust boundaries (SQL parameter binding), and assessed rollback. That is useful for a
  reviewer who has not read the code.
- **Agreement on real tradeoffs.** It independently flagged the unbounded history read (S7) and the
  422-before-404 behavior (V5), which supports documenting them.

**Worse:**
- **Test quality.** It flagged none of the five test-strength issues (S2–S4, V2): tests that could
  pass for the wrong reason, or untested spec clauses ("up to and including today"). Its walkthrough
  even over-generalized V2 ("invalid requests do not create check-ins") when only the day tests
  checked that.
- **Readability and duplication** (S1, V1) and **user-facing message quality** (V3) were not raised.
  The "CHILL" profile likely suppresses nitpicks, but S2 is a correctness-of-tests issue, not a nit.
- **Severity calibration.** It rated the unbounded read "trivial" while writing a long paragraph
  about it, and its one finding per PR was an "architecture finding", not a line comment. On the
  final PRs it produced no inline comments at all.

**Net:** 12 issues from Claude Code's review (6 fixed, 6 documented) against 2 actionable findings from
CodeRabbit on the same code. 1 of those 2 was new, and 1 overlapped with Claude Code's review. CodeRabbit was
precise and low-noise, with no false positives. It was also shallow on tests, which is where the
agent's work was weakest.

---

## 4. What I learned

Deterministic guardrails and LLM review caught different things here: ruff, black and pytest stopped formatting drift and a failing test, while every substantive issue (weak tests, untested spec clauses, a missing dependency constraint) came from reading the diff.
The agent's code was functionally correct on both tasks, so the real risk was that the tests would not notice if it later broke, and that is exactly the area CodeRabbit did not comment on.
CodeRabbit was precise, produced no false positives, and spotted a deployment risk my diff-focused review missed, so I would use it as a second reader that adds findings.
I am not comfortable letting it be the gate that decides a PR is well tested.
My rule going forward: CI must be green, a human must check the tests against the spec, and AI review comments are inputs to that decision rather than a replacement for it.
