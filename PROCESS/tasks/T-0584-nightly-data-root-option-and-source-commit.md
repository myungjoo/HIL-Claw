---
id: T-0584
title: PLAN P3-19 — give the runtime entry `python -m hilclaw.nightly` a `--data-root <dir>` option for the owner's P2-9 pairs, and make the runs it starts state `source_commit` in `instance.json` (a §9 ADR answering OD-8 sub-question ⑳ for this writer); check P3-19
phase: P3
status: DONE
commitMode: code
coversReq: ["PLAN P3-19", D32, HQ-0081, FR-18, S6, OD-8, "ADR-0022", "ADR-0074"]
dependsOn: []
touchesFiles:
  - hilclaw/nightly.py
  - tests/test_nightly.py
  - hilclaw/llm_eval.py
  - tests/test_llm_eval.py
  - hilclaw/source_commit.py
  - tests/test_source_commit.py
  - ARCHITECTURE/decisions/ADR-0210-od8-nightly-entry-data-root-and-source-commit.md
  - ARCHITECTURE/Requirements.md
  - ARCHITECTURE/OpenDecisionProposals.md
  - ARCHITECTURE/StandardScenarios.md
  - PROCESS/NIGHTLY.md
estimatedSize: {loc: 350, files: 8}
hq: []
---
## Why

**PLAN P3-19** (`PROCESS/PLAN.md` line ~86) carries the two HQ-0081 follow-up lines that D32 moved out of the hold section (lines ~170-171, marked `(→ P3-19, D32)`). Per DRIVER §6 D32 ① it is to be done right away; it is exempt from the D31 ② brake (D32 E2 (a)).

1. **Data root option.** The owner's answer HQ-0081 (`PROCESS/STATE.json`, `decision` ④ ⑤) makes a P2-9 pair two runs that the owner starts from a runtime entry in a P2-9-only base, with a **new data root per pair** (the first run reads no case) and the second run in the **same** data root. Since 2026-12-01 (KST) `hilclaw.nightly` uses a new data root per firing (`data_root()` and `CASE_STORAGE_UNTIL` in `hilclaw/nightly.py`; NIGHTLY §9), so a pair cannot be made through it. This task adds an option that names the data root. The nightly routine's behaviour (a new data root per firing, NIGHTLY §2 step 2 without the option) stays as it is.
2. **`source_commit`.** A run started by `hilclaw.nightly` has no `source_commit` in its `runs/<run_id>/instance.json` (the entry's `document()` writes none; the commit is only in the firing's `result.json`). So the S6 tool's `same_source_commit` (`hilclaw/s6_metric.py`, `None == None`) is always true for such pairs. The member is already defined (ADR-0022: optional, top-level, exactly 40 or 64 lowercase hex, absent when the source is not exactly one commit). What is **not** decided is the writer side: OD-8 sub-question ⑳ (how the start establishes the commit it states, which tree and files count, and what happens when the source is not exactly a commit), ADR-0022 decisions 2 and 4 and its Boundaries "The writer". Closing it for this one writer is a design-level decision the driver may close by a §9 ADR (DRIVER §9), so this task writes that ADR together with the code (D20 ①). The precedent is ADR-0206 decision 6.4 as implemented by `hilclaw/llm_eval.py` `_source_commit` (HEAD of the checkout that holds the package, the package's `__init__.py` tracked, no change and no untracked file under the package directory; otherwise absent).

**No frame change is expected.** `source_commit` is an existing optional member of `instance.json` version 1; writing it changes no member, value meaning or version. A CLI option of the nightly entry is no data-plane frame. **If the work turns out to need a data-plane schema (frame) change** — a new member, a changed meaning, a version change, a new open list (CLAUDE.md A-13; DRIVER D23) — land nothing of that part and return `BLOCKED` with an HQ (DRIVER §8, reason `data-plane-schema-change`) that states the concrete form.

**Not changed** (PLAN P3-19, D32 ⑤): the one-pair metric (ADR-0074) and the S6 tool's judging rules; ADR-0007; the owner's values (`n_max` etc.); HQ-0081 ①–④; the nightly configuration values.

**Size.** About 350 lines (ADR text counted) over ≤ 8 non-test files; one feature, no natural split.

**Order check (D27 ①)** at planning time (main `55735e0f`): no open PR, no open `nightly-failure` issue, no `실패` item in `PROCESS/RuntimeAcceptance.md`, no unresolved HQ. Redo it at start.

**Open questions (D27 ⑥ ⑦).** If an owner-only part appears, write it in `## Result` as an HQ in the DRIVER §8 structure (Korean; the issue; options with the executor's recommendation; what it blocks and what it does not), land the rest and return `DONE` (or `BLOCKED` for a frame change, above). Do not re-ask HQ-0081 or HQ-0107.

## Required Reading

- `PROCESS/DRIVER.md`:
  - **§3-5 and §5**: branch `claude/T-0584-<slug>`, the `Task: T-0584` trailer and the PR body's last line, size D30, tests D12, list assertions D21, **storage D29** (temporary files only under `${TMPDIR:-/tmp}/hilclaw-driver/T-0584/`).
  - §6 lines **D25** (no test run is needed or allowed for this task — see Out of Scope), **D27 ⑥ ⑦**, **D31 ②**, **D32** (all of it).
  - §8, §9.
- `PROCESS/PLAN.md` P2-9 (line ~53), P3 header paragraph before P3-18 (line ~83) and **P3-19** (line ~86); hold lines ~170-171.
- `PROCESS/STATE.json`: the `humanQuestions` entry **HQ-0081** (`decision`).
- `PROCESS/NIGHTLY.md` §1, §2, §3, §8, §9.
- `hilclaw/nightly.py` (all; ~570 lines) and `tests/test_nightly.py` (fixtures at the top, `test_document_is_the_nightly_configuration`, the data-root tests around line ~800).
- `hilclaw/llm_eval.py` module docstring step 7 and `_source_commit` (line ~443); `ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md` decision 6.4.
- `ARCHITECTURE/decisions/ADR-0022-od8-instance-record-source-commit.md` (decisions 2–8, Boundaries "The writer" and sub-question ⑳).
- `hilclaw/new_run.py` docstring (the start hands the document to `start` unchanged) and `hilclaw/instance.py` `_source_commit` (the form check).
- `hilclaw/s6_metric.py` module docstring (the report's `same_source_commit`) and line ~506.
- `ARCHITECTURE/decisions/ADR-0074-od30-s6-metric-one-pair.md` (to confirm nothing of it changes).
- Recording rules: `ARCHITECTURE/Requirements.md` "행 형식" (line ~85) and the OD-8 row; `ARCHITECTURE/OpenDecisionProposals.md` header "기록 규칙" (line ~8) and § OD-8 sub-question ⑳ (line ~162); `ARCHITECTURE/StandardScenarios.md` §검사 결과, first paragraph.

## Acceptance Criteria

**ADR (§9, next free number — ADR-0210 unless taken; rename the file in `touchesFiles` accordingly).**
- Answers OD-8 sub-question ⑳ **for the writer `hilclaw.nightly` only**: which tree it looks at (the checkout that holds the package the entry runs, which is also the one it puts first on the children's `PYTHONPATH`), which files count as the source (at least the package directory as in ADR-0206 decision 6.4; if the ADR counts more — for example the layer-1 files the turn sessions load — it says why), the means (`git`), and what the entry does when the source is not exactly one commit or `git` cannot tell: it **starts with a file that states no `source_commit`** (one of the options ADR-0022 decision 4 left open) and never writes a neighbouring commit. It says what stays open for other writers (the `new_run` command used directly, other starts).
- Records the `--data-root` option (below) and that the routine does not pass it; cites HQ-0081 ④ ⑤ and D32 E3.
- States that no member, meaning or version of `instance.json` changes (A-13 reading), and that ADR-0074 and the S6 tool's rules do not change.
- Registers: the Requirements OD-8 row gets **one link** under `**확정분**:` and its `**잔여**:` rewritten in place ("행 형식"); OpenDecisionProposals § OD-8 sub-question ⑳ gets its status rewritten in place (`→ 부분 답: [ADR-0210]…. 남음: …`, bullet head `일부 답함`) and one `- **채택분**` line, per "기록 규칙"; StandardScenarios is re-checked per its §검사 결과 first paragraph (a history line only if a verdict changes). No restatement of the ADR's content, no dated paragraphs. Do not copy wording from earlier task files for these edits.

**Code.**
- `python -m hilclaw.nightly <base> [--data-root <dir>]`: the option comes after `<base>` only, exactly once, with exactly one value. With it, the firing uses `<dir>` as its data root (a git repository made by the existing `_make_data_root` when `<dir>/.git` is not a directory, kept otherwise, so a second firing with the same `<dir>` reads the first one's cases) and does **not** consult the KST date rule; everything else of a firing (lock `<base>/nightly.lock`, firing directory, configuration, `result.json`, issue files) is unchanged. Without it, behaviour is exactly as today.
- Bad usage (status 20, nothing written, as today): an unknown argument, the option without a value or given twice, `<dir>` that is not an existing directory, and `<dir>` equal to or inside this checkout (`REPOSITORY`, resolved) — the entry writes nothing into its checkout.
- The `instance.json` the entry writes holds `source_commit` exactly when the ADR's test finds the source to be exactly one commit (a 40- or 64-character lowercase hex `HEAD`), and has no such member otherwise (dirty or untracked file under the counted source, no `git`, `git` failure, not a checkout). The existing `result.json` `commit` stays as it is.
- If the test is shared with `hilclaw/llm_eval.py`, move it into one function (e.g. a new `hilclaw/source_commit.py` with its own test file, D12 ④) and keep `llm_eval`'s behaviour identical; otherwise leave `llm_eval.py` untouched and drop it from `touchesFiles` in `Result`.
- Module docstring of `hilclaw/nightly.py` (command line, step 3, what it writes) and `PROCESS/NIGHTLY.md` §3 and §9 updated: the option exists for the owner's P2-9 runs (HQ-0081 ④), the routine (§2 step 2) never passes it, and a test run (D25) still uses its own folder as `<base>`. NIGHTLY §2 is not changed.

**Tests (D12; stub entries only, as `tests/test_nightly.py` does today).**
- Happy: with `--data-root`, the children get `HILCLAW_DATA_REPO_LOCAL_PATH` = `<dir>`, a fresh `<dir>` becomes a git repository, an existing repository is kept, and a later date than `CASE_STORAGE_UNTIL` does not switch to `<firing>/data`; without it, today's tests pass unchanged.
- `source_commit`: present and equal to `HEAD` for a clean temporary git checkout; absent for a modified tracked file, an untracked file under the counted source, a missing `git`, and a failing `git` (each a separate case); never a wrong value.
- Negative: each bad-usage case above returns 20 and writes nothing (no firing directory, no lock file created beyond today's behaviour).
- All public functions of each touched module covered; coverage gate (≥ 80 % line and function) kept.
- **List assertions (D21)** expected to change only by the new member/argument: `test_document_is_the_nightly_configuration` (the pinned document, if `source_commit` is added inside `document()`), and any `main` usage-text or argument-count assertion in `tests/test_nightly.py`; if the shared helper moves out of `llm_eval`, any assertion pinning `llm_eval`'s private names or imports. List them in the PR body.

**Process.**
- Never start the real `claude` (D16); tests use the stubs and fake entries the test file already writes. Never write to the nightly routine's `<base>` or the nightly-only clone (D32 ⑤; NIGHTLY §8·§9); use only `tmp_path` and the task directory.
- PR body: the language choice line (Python, as the module is) and the D21 list.
- `Result` notes for the driver: P3-19 can be checked; the PLAN P2-9 sentence "그 뒤 `hilclaw.nightly`는 발화마다 새 data root라 쌍을 만들 수 없다" is now less exact (a driver/integrator edit, not this task's).

## Out of Scope

- Any test run (D25) or real firing: not needed; the entry is tested only with stubs.
- Changing ADR-0074, the S6 tool's judging or report members, ADR-0007, `n_max` or any nightly configuration value, `CASE_STORAGE_UNTIL`, or the routine's procedure (NIGHTLY §2).
- `source_commit` for starts other than the nightly entry (the `new_run` command used directly, MCP starts) — name them as open in the ADR.
- Editing `PROCESS/PLAN.md`, `PROCESS/RuntimeAcceptance.md` (RA-0059) or `PROCESS/STATE.json`.
- P3-18, P3-20, P3-21.

## Follow-ups

## Result

- Outcome: DONE. PR #397 squash-merged as `2db2bf43`; branch `claude/T-0584-nightly-data-root-and-source-commit` deleted.
- Review: 1 round (dev-reviewer, Approve, 3 Nits fixed in `ec151002` without re-review per D20).
- CI: run 48741285851 green on `ec151002`; `hilclaw/` coverage 99.59% lines / 99.89% functions. Local Windows suite: 40969 passed, 2388 skipped.
- Language: Python (the changed modules are Python).
- ADR-0210 answers OD-8 sub-question ⑳ for the nightly entry only (source_commit recorded only when the checkout is exactly one clean commit; otherwise the member is absent). Requirements OD-8 row, OpenDecisionProposals ⑳ and StandardScenarios "최근 재검사" updated.
- Code: `hilclaw/nightly.py` gains `--data-root <dir>` (bad usage → status 20, nothing written; the routine never passes it); new `hilclaw/source_commit.py` (`exact_commit`) shared with `hilclaw/llm_eval.py` (behaviour unchanged); `PROCESS/NIGHTLY.md` §3·§9 updated.
- D21 list-assertion edits (listed in the PR body): `test_main_refuses_bad_usage`, `test_main_tells_the_verdict`, the `world` fixture, two `test_llm_eval.py` patches.
- Follow-ups: none. Note: the PLAN P2-9 sentence saying `hilclaw.nightly` cannot make pairs after 2026-11-30 is now less exact (for the integrator). Observation: a relative `<base>` gives children a relative data root (existing behaviour, out of scope).
- Runtime acceptance items: none new (the owner can now use `--data-root` for RA-0059 pairs). HQ: none. No test run, no real `claude`; task directory removed.
