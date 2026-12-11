# ADR-0210: The nightly entry `python -m hilclaw.nightly` — an option that names the data root of a firing, for the owner's P2-9 pairs, and the `source_commit` its runs state: `HEAD` of the checkout that holds the package when the whole checkout is exactly that commit, the member absent otherwise (OD-8 sub-question ⑳ for this one writer; PLAN P3-19)

## Status

- **Accepted on 2026-12-11** under [PROCESS/DRIVER.md](../../PROCESS/DRIVER.md) §9 (owner decision D6): written by the development driver's executor (task T-0584) and accepted by the approval of a context-isolated reviewer. **The owner has not confirmed what this record decides beyond the answers cited below.** The owner is notified on issue #5 and may object within 7 days of that notice; an objection creates a task that reverts this record and the edits made with it.
- **Two kinds of content.**
  - **Owner**, cited by HQ id and not restated: **HQ-0081** ④ (a P2-9 run is one the owner starts from a runtime entry, `hilclaw.nightly` among them, in a P2-9-only base) and ⑤ (after 2026-11-30 (KST) the nightly entry uses a new data root per firing, so a pair needs the two entries called directly or a data root option of the entry), as its `decision` in `PROCESS/STATE.json` states them; **D32** (DRIVER §6: P3-19 is done now; E3: the P2-9 deadline and configuration are decided again later). They are not subject to the objection window.
  - **This record's own** (§9): the option's form and checks, the tree and the files the source test looks at, the means, what the entry does when the source is not exactly a commit, the A-13 reading and every weighing.
- **Answers** OD-8 sub-question ⑳ ([OpenDecisionProposals](../OpenDecisionProposals.md#od-8)) **for one writer only**, the nightly entry; ⑳ stays open for every other start. OD-8 keeps its status.
- **Session entry check** (CLAUDE.md), on 2026-12-11 at `main` `7243574c`: no open PR; no open `nightly-failure` issue; no `실패` item in `PROCESS/RuntimeAcceptance.md`; no unresolved HQ. Issue #4 last comment 2026-07-31, #7 2026-09-07, #8 closed, #5 2026-12-11.
- **Code** lands with this record: `hilclaw/nightly.py`, the new `hilclaw/source_commit.py`, and `hilclaw/llm_eval.py` moved onto it with its behaviour unchanged. No `claude` process was started (D16); the entry is tested with stub entries only.

## Context

- `hilclaw.nightly` (NIGHTLY §2 step 2) starts one first-case run per firing through `new_run` and `turn_start`. Since 2026-12-01 (KST) each firing makes its own data root `<firing>/data` (`CASE_STORAGE_UNTIL`; NIGHTLY §9), so two firings never share cases and the entry cannot make the pair P2-9 measures (HQ-0081 ①: a pair is a first run on a new data root and a second run on the same one).
- The `instance.json` the entry writes holds no `source_commit`; the commit is only in the firing's `result.json`. [ADR-0022](ADR-0022-od8-instance-record-source-commit.md) defines the member (decision 3: optional, top-level, 40 or 64 lowercase hex; decision 2: the source is **exactly** that commit; decision 4: absent when it is not) and leaves the writer's side open (sub-question ⑳; Boundaries "The writer"). With the member absent in both runs, the S6 tool's `same_source_commit` ([ADR-0074](ADR-0074-od30-s6-metric-one-pair.md); `hilclaw/s6_metric.py`) compares `None` with `None` and is always true.
- The precedent of one writer is [ADR-0206](ADR-0206-od33-llm-level-evaluation.md) decision 6.4 as `hilclaw.llm_eval` implements it: `HEAD` of the checkout that holds the package, the package's `__init__.py` tracked, no change and no untracked file under the package directory; otherwise absent.
- The runs the nightly entry starts load more than the package: `hilclaw.turn_definition` copies the layer-1 definition from `orchestration/`, `hilclaw.catalog` reads `catalog/`, `hilclaw.config` reads `hilclaw.config.json` — all from the checkout that holds the package, which the entry puts first on the children's `PYTHONPATH`.

## Decision

### 1. The option `--data-root <dir>`

- **Form**: `python -m hilclaw.nightly <base> [--data-root <dir>]`. The option comes after `<base>` only, at most once, with exactly one value. Anything else — another argument, the option without its value or twice, `<base>` or `<dir>` no existing directory, `<dir>` the checkout that holds the package or a directory inside it (compared after resolving both) — is bad usage: status 20, nothing written.
- **Effect**: the firing uses `<dir>` (as an absolute path) as its data root: a git repository is made in it when `<dir>/.git` is no directory, and it is kept otherwise, so that a second firing with the same `<dir>` reads the cases the first one left. The KST date rule of NIGHTLY §9 is not consulted. Everything else of a firing — the lock `<base>/nightly.lock`, the firing directory, the configuration, `result.json`, the issue files, the children's environment — is unchanged.
- **Who gives it**: the owner, for the P2-9 runs of HQ-0081 ④, one `<dir>` per pair in the P2-9-only base. **The nightly routine never gives it** (NIGHTLY §2 step 2 is unchanged), so its runs keep a new data root per firing (D17 ②). A test run of an executor (D25) still uses its own folder as `<base>`. The P2-9 deadline and configuration stay as D32 E3 leaves them; this option only makes a pair possible.
- **`<dir>` and `<base>`**: `<dir>` may lie inside `<base>` (one directory per pair in the P2-9 base). `<dir>` equal to `<base>` or above it is not refused; the firing directories and the lock then lie in the data repository's work tree, where the run's commit (`hilclaw.run_commit`), which stages only the paths it names, does not take them.
- **Why `<dir>` must be outside the checkout**: the entry writes nothing into its checkout (NIGHTLY §8), and a data root inside it would make the checkout dirty and so drop the `source_commit` of decision 2.

### 2. The `source_commit` of a run the entry starts (⑳ for this writer)

- **The tree**: the checkout that holds the package the entry runs (`REPOSITORY`, the parent of the package directory) — the one it puts first on the children's `PYTHONPATH`, so the one whose package `new_run` and `turn_start` load and whose `orchestration/` `turn_start` copies for the turn sessions.
- **The files that count**: **every file of that checkout below its top that `git` does not ignore** — tracked files and untracked ones. This is wider than ADR-0206 decision 6.4 (the package directory) because the run loads more than the package (Context: `orchestration/`, `catalog/`, `hilclaw.config.json`), and naming those directories one by one would need a change each time the runtime reads a new place. Ignored files (`__pycache__/`, `.venv/` and the like by `.gitignore`) are caches and environments, not source; what ADR-0022 decision 2 already leaves out — the interpreter, installed dependencies, `claude` and its model, the images — stays out.
- **The means**: `git`, run on that checkout without the caller's `GIT_DIR`-like variables: `HEAD` must name a commit, `hilclaw/__init__.py` must be tracked (a package copy the checkout does not track is no checkout of it), and `git status --porcelain --untracked-files=normal -- .` must report nothing. `HEAD` is then stated when it has the form of ADR-0022 decision 3. The test is one function shared with `hilclaw.llm_eval`, which gives it its own directory and marker (ADR-0206 decision 6.4 unchanged); the shared form check also refuses a 40-character answer that is not lowercase hexadecimal, which `git rev-parse` never prints, so `llm_eval`'s results do not change.
- **When the source is not exactly one commit, or `git` cannot tell** — a changed, added, removed or untracked file, no commit, an untracked marker, no `git`, a `git` call that fails, an answer of another form: **the entry starts the run with an `instance.json` that states no `source_commit`** (the second option ADR-0022 decision 4 left open). It never refuses the firing for it and never writes a neighbouring commit. `result.json`'s `commit` stays the plain `HEAD` it is today.
- **When**: once per firing, while the instance document is written, before `new_run` starts. A change to the checkout after that moment is not seen (ADR-0022 decision 6; OD-11); the routine resets and cleans the nightly clone before each firing (NIGHTLY §2 step 1) and nothing writes to it during one, and the owner's P2-9 runs need a clean checkout to state the member.

### 3. What does not change; the A-13 reading

- `source_commit` is an existing optional member of `instance.json` version 1 (ADR-0022 decisions 3 and 5). Writing it adds no member, changes no meaning and no version: **no data-plane frame changes** (CLAUDE.md A-13; DRIVER D23). A command-line option of the entry is no data-plane element. No open list is touched.
- ADR-0074 (the one-pair metric) and the S6 tool's rules and report members do not change; `same_source_commit` now compares two stated commits when both runs state one. ADR-0007, `n_max` and every nightly configuration value, `CASE_STORAGE_UNTIL` and NIGHTLY §2 do not change.

## Alternatives considered

| # | Alternative | Why not |
|---|---|---|
| 1 | Owner calls `new_run` and `turn_start` directly for P2-9 (HQ-0081 ⑤'s other path) | Leaves the owner to repeat the entry's environment, lock, data-root making and the stand-in checks by hand; the option reuses them |
| 2 | An environment variable instead of an option | The routine passes the caller's environment on; a variable left set would silently move the nightly runs into a pair's data root |
| 3 | Count only `hilclaw/` (as ADR-0206 decision 6.4) | A changed `orchestration/` definition would then be stated as the commit — a neighbouring commit, which ADR-0022 decision 4 forbids |
| 4 | Count a named list of directories (`hilclaw/`, `orchestration/`, `catalog/`, `hilclaw.config.json`) | Needs a change whenever the runtime reads a new place; a forgotten one yields a false statement, the whole checkout yields at worst an absent one |
| 5 | Refuse the firing when the source is not exactly a commit | Turns an unrelated local file into a nightly failure and an issue; the regression signal does not need the member |

## Consequences

- The owner can make a P2-9 pair with two firings that give the same new `<dir>`; the first run reads no case (the directory is new), the second reads the first's.
- Pairs started from a clean checkout state `source_commit`, and the S6 tool's `same_source_commit` becomes informative for them. Pairs started from a dirty checkout state none, and the tool still reports `true` for two absent members; reading that is ADR-0074's and unchanged.
- The PLAN P2-9 sentence that the entry "cannot make a pair" after 2026-11-30 is now less exact (a driver edit).

## Boundaries (not decided here)

- ⑳ for every other writer: `python -m hilclaw.new_run` called directly, an MCP start, any later start — which tree, which files, what to do with a source that is not exactly a commit; and where it is checked that an instance states its source commit.
- Whether a dirty source should refuse a start elsewhere, or a later record defines a member for the difference (ADR-0022 decision 4).
- The P2-9 deadline, configuration and the number of pairs (D32 E3; HQ-0081 ①–③); the handling of `<base>/data` kept from before 2026-12-01 (D25).

## References

- [ADR-0022](ADR-0022-od8-instance-record-source-commit.md) decisions 2–5, Boundaries "The writer", sub-question ⑳; [ADR-0206](ADR-0206-od33-llm-level-evaluation.md) decision 6.4; [ADR-0074](ADR-0074-od30-s6-metric-one-pair.md).
- [PROCESS/NIGHTLY.md](../../PROCESS/NIGHTLY.md) §2, §3, §8, §9; [PROCESS/DRIVER.md](../../PROCESS/DRIVER.md) §6 D17, D25, D32; `PROCESS/STATE.json` HQ-0081 `decision`; PLAN P2-9, P3-19.
- Code: `hilclaw/nightly.py`, `hilclaw/source_commit.py`, `hilclaw/llm_eval.py`, `hilclaw/s6_metric.py` (`same_source_commit`).
