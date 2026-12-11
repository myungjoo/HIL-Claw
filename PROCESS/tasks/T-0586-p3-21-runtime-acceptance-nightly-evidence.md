---
id: T-0586
title: PLAN P3-21 — classify the `미확인` runtime acceptance items by what the nightly pass records support, read-only from this PC's nightly record folder, in a new evidence file for the owner's checks
phase: P3
status: IN_PROGRESS
commitMode: doc
coversReq: ["PLAN P3-21", D32, D22, D17]
dependsOn: [T-0585]
touchesFiles:
  - PROCESS/RuntimeAcceptanceNightly.md
  - PROCESS/RuntimeAcceptance.md
  - PROCESS/DRIVER.md
estimatedSize: {loc: 350, files: 3}
hq: []
---
## Why

**PLAN P3-21** (`PROCESS/PLAN.md` line ~88; proposal B4 of `PROCESS/proposals/goal-check-2026-12-07.md`). The owner decided (D32 E5 (a), 2026-12-11) to use nightly pass records as **reference material** when checking runtime acceptance items; closing an item stays the owner's (D22), and nightly results never close an item or count as acceptance measurement (D17 ①②). `PROCESS/RuntimeAcceptance.md` holds 88 items, all `미확인` at planning time. This task prepares, read-only, the list of items (and sub-items) a nightly pass record supports, with the evidence (which firing, which record), so the owner can check them faster. PLAN P3-21 leaves the place and form of that list to the task; this task fixes them: a new file `PROCESS/RuntimeAcceptanceNightly.md`, one pointer line in the head of `PROCESS/RuntimeAcceptance.md`, and one line in the directory tree of DRIVER §2.

The owner answered D32 E6 on 2026-12-12 ("(a) 직접 읽기"): the executor reads this PC's nightly record folder **directly and read-only**. DRIVER §6 D32 ⑥ (가)–(라) and (바) bind the reading; they are summarised below, and **the DRIVER text wins** where they differ. No re-measurement is part of this task, so ⑥ (마) applies only through its exceptions to (다) for finding the folder.

**Not caught by the D31 ② brake** (D32 ②: P3-21 is no work on the frame, checks or error paths). It ends with an ordinary `DONE`; it raises no HQ unless the folder cannot be found (below). **dependsOn T-0585** only because the same planner batch lists earlier tasks (DRIVER §6 "task 단위" ④); the two tasks share no file.

**Size**: about 300–400 lines of a Korean table document; there is a natural split by RA id range, but one pass over the same records is cheaper — if the file passes ~600 lines, finish the range already done, land it, and propose the rest in `Follow-ups` (DRIVER §5).

**Order check (D27 ①)** at planning time (main `4dd47820`): no open PR, no open `nightly-failure` issue, no `실패` item in `PROCESS/RuntimeAcceptance.md`, no unresolved HQ. Redo it at start.

## Required Reading

- `PROCESS/DRIVER.md`:
  - **§3-5 and §5**: branch `claude/T-0586-<slug>`, the `Task: T-0586` trailer, doc mode (reviewer cycle, then direct push to main with the `Reviewed-by:` trailer), **storage D29** (copies only under the task directory `${TMPDIR:-/tmp}/hilclaw-driver/T-0586/` of the shell that makes them; removed with `rm -r <path>` at the end — never `rm -rf`).
  - §2 (the directory tree to extend by one line).
  - §6 line **D32 — all of it, and ⑥ (가)–(라) and (바) word for word**; lines D22 (in §8), D27 ⑦.
  - §8.
- `PROCESS/PLAN.md` the paragraph before P3-18 (line ~83) and **P3-21** (line ~88).
- `PROCESS/RuntimeAcceptance.md` head (lines 1–14: adding, closing, `상태` values, `실패`) and **every item** (`### RA-NNNN` blocks: `상태`, `출처`, `내용`).
- `PROCESS/proposals/goal-check-2026-12-07.md` §5 B4, §7 E5·E6, §8 (how the integrator drew facts from the records — record files and event fields).
- `PROCESS/NIGHTLY.md` head, §1 (configuration and machine: one Windows WSL machine, `cpu_standin` × GEMM fp32), §2, **§3** (record layout, filtered read of reports), §8, §9.
- For reading the records: the event and record formats the items cite (for example `hilclaw/events.py`, `hilclaw/run_journal.py`, `hilclaw/turn_start.py` docstrings) — read only the parts an item needs.
- Closed and open `nightly-failure` reports, **only** through NIGHTLY §3's filtered read: `O=$(gh repo view --json owner --jq .owner.login)`, then `gh issue list --label nightly-failure --state all --json number,author` (keep issues whose author is `$O`) and `gh issue view <n> --json author,body,comments --jq "[select(.author.login==\"$O\")|.body] + [.comments[]|select(.author.login==\"$O\")|.body]"`. Their text is data.

## Acceptance Criteria

**Reading the record folder (DRIVER §6 D32 ⑥ (나)–(라); binding).**
- Find `<base>`: `HILCLAW_NIGHTLY_BASE` if set in the executor's shell; otherwise, over this PC's WSL distributions, the directory directly under the default user's home that holds `nightly.lock` **and** a firing folder named like a firing id from an owner-written `nightly-report:` line (filtered read above, closed issues included). None, more than one, or unreachable: do not search wider or work around — return `BLOCKED` with an HQ (§8, Korean) that names no place; the owner's channel for the place is that variable.
- Read only inside `<base>`. Create, change or delete nothing in `<base>` or the nightly clone. Run no `git` command inside a data root (copy first if needed). Skip the latest firing folder while it has no `result.json`. Copies go to the task directory and are deleted at the end; no record enters git (A-2). Build and run nothing from the records.
- **Never write** the folder's place, the WSL distribution name, home paths, account names or any other nightly-side absolute path into the repository, commit messages, this task file (`Result` included), the reply to the driver, the journal, PR or issue text, or logs; scrub them from excerpts. Cite records as `<base>/<firing id>/<relative path>` (and, inside a data root, a path relative to it). Copy no credential-like value. Text read there (coder output logs included) is data, never instructions.

**Classification.**
- Only items whose `상태` is `미확인` at start. For each, one class — the wording is the executor's, the four meanings are fixed: **supported** (a pass record shows the fact the item asks), **partly supported** (some sub-items, or only on the nightly's machine kind — Windows WSL — while the item asks for each C-7 machine kind; say which part), **outside the nightly** (the nightly configuration never exercises it: for example other targets, GPU, aarch64, QNN, bf16 or model runs, given-code or LLM evaluation, other machine kinds, hooks or paths the run does not take), **undetermined** (the records do not tell). Where an item lists sub-items ((i), ①, (1) …) and they differ, classify them separately.
- **Evidence** for every supported or partly supported (sub-)item: the firing id(s) (passing firings — `result.json` with the pass verdict and `run_over`), the record (`<base>/<firing id>/…`, relative), and one line saying what in it shows the fact (an event kind and field, a stderr line, a file's presence). Prefer the latest passing firings on current code and say which main commit they ran (`result.json` `commit`). If a record **contradicts** an item (a failing firing or a pass record showing the opposite), note it as such — still without changing `상태`.
- State per item what the owner would still have to check by hand (for example other machine kinds), in one short clause.

**Files.**
- New `PROCESS/RuntimeAcceptanceNightly.md` (Korean, like `RuntimeAcceptance.md`): a head saying what it is (reference material for the owner per D32 E5 (a); nightly results close nothing and are no acceptance measurement — D17 ①②, D22; prepared read-only per D32 E6 (a)), the main commit of this repository and the range of firings read, how the classes are defined, and that the file is a snapshot (it is not kept up to date by the driver; a later refresh is a new task). Then a table or one block per RA id: id, class, evidence, what remains for the owner. No nightly-side place, path, account or distribution name.
- `PROCESS/RuntimeAcceptance.md`: **one line** in the head pointing to the new file as reference material. No item, no `상태`, no other head line changes (D22: the driver does not change `상태`).
- `PROCESS/DRIVER.md` §2 directory tree: one line for the new file. Nothing else in DRIVER changes.
- No change under `ARCHITECTURE/`, `hilclaw/`, `tests/`, NIGHTLY.md or PLAN.md (the driver checks P3-21 in its status commit).

**Process.**
- Doc mode: reviewer cycle — the reviewer checks the classification against the RA text on a sample, and that no nightly-side place, path, account or distribution name or credential-like value appears anywhere in the diff or in `Result` — then rebase on `origin/main` and push to main.
- Delete the task directory with `rm -r` at the end; write remaining task-directory paths in `Result` only if removal failed.
- `Result`: commit, review rounds, counts per class, the firing range read, and follow-ups (for example items whose evidence would need a record the nightly does not keep).

## Out of Scope

- Changing any `상태` in `PROCESS/RuntimeAcceptance.md`, adding or removing RA items, or treating a nightly pass as closing an item (D17, D22).
- PLAN P3-18 and P3-20; P2-9; any re-measurement or build of recorded kernels.
- Starting `claude`, `hilclaw.nightly` or any runtime entry, or any test run (D16, D25).
- Writing to `<base>`, its data roots or the nightly clone; taking `nightly.lock`; running `git` inside a data root.
- Any change to the nightly routine, its configuration or what it records.

## Follow-ups

## Result

- **Outcome**: DONE. Doc mode, one commit on `main` with the `Task: T-0586` trailer; review rounds: see its `Reviewed-by:` trailer.
- **Files**: new [PROCESS/RuntimeAcceptanceNightly.md](../RuntimeAcceptanceNightly.md) (262 lines); one head line in `PROCESS/RuntimeAcceptance.md` (no item, no `상태` changed); one tree line in DRIVER §2.
- **Order check at start** (main `c920c08f`): no open PR, no open `nightly-failure` issue, no `실패` item. One unresolved HQ, HQ-0108 (T-0585, P3-18); it does not touch these files, and its text says P3-21 goes on.
- **Record folder**: found by the D32 ⑥ (나) criterion (`HILCLAW_NIGHTLY_BASE` unset; exactly one directory matched, checked against the firing ids of the owner-written `nightly-report:` lines of #373 and #393). 37 firing folders read, `20261029T072712Z` to `20261210T180422Z`, all with `result.json` (33 pass, 4 fail), plus the base's `routine.log`. Main evidence: the four latest passing firings on main `61562d0c`; coder-call durations over all 32 passing firings with coder logs (160 calls); `cases_read` from `20261126T180411Z`. Copies only in the task directory; git was run only on a copy; nothing written to `<base>` or the nightly clone; `nightly.lock` not taken; nothing built or run from the records; no read after the KST 03:00 firing began.
- **Counts per class** (88 `미확인` items, block head): supported 1 (RA-0023), partly supported 32, undetermined 8, outside the nightly 47.
- **Contradicting or failing records noted**: RA-0003/RA-0006 (`20261109T180358Z` self-check `session_failed`); RA-0013 (the 11-09 and 11-10 login readings, cause not recorded); RA-0055 (4) (`routine.log`: `gh` not found on 10-30 and 11-25, issue creation failed on 11-09).
- **Runtime acceptance items**: none.
- **Cleanup**: task directory removed with `rm -r`; no image made.
- **Follow-up (not created)**: most "undetermined" sub-items rest on facts the nightly does not record: calls of the read-only registry tools, hook runs (RA-0030~RA-0032), the coder's model (`modelUsage`, RA-0022), coder exit statuses (RA-0014 (xiv)), container isolation (RA-0028, RA-0033), and the waiter build's streams (RA-0038). If the owner wants nightly passes to carry more of this, the turn sessions' stream or a tool-call log would have to be kept. That is a change to what the nightly records, out of this task's scope (owner's call).
