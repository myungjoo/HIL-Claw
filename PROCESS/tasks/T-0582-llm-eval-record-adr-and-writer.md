---
id: T-0582
title: PLAN P3-12 (3) — ADR-0206 slice 3, apply HQ-0102 and HQ-0103: a §9 ADR records the owner's answers and the writing rules of the LLM evaluation record `db/<hw_profile_key>/llm_eval.ndjson`, the registers are updated, and the record's validator, line builder and append-and-commit writer land (no command yet)
phase: P3
status: DONE
commitMode: code
coversReq: ["PLAN P3-12", "ADR-0206", "HQ-0102", "HQ-0103", "HQ-0096", FR-19, FR-13, NFR-2, NFR-7, OD-33, OD-31, OD-32]
dependsOn: []
touchesFiles:
  - ARCHITECTURE/decisions/ADR-0209-od33-llm-evaluation-record.md
  - ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md
  - ARCHITECTURE/Requirements.md
  - ARCHITECTURE/OpenDecisionProposals.md
  - ARCHITECTURE/StandardScenarios.md
  - hilclaw/llm_eval_record.py
  - hilclaw/layout.py
  - tests/test_llm_eval_record.py
  - tests/test_layout.py
estimatedSize: {loc: 600, files: 7}
hq: []
---
## Why

**PLAN P3-12** (line ~73) asks for LLM-level evaluation. Its §9 ADR, [ADR-0206](../../ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md), defined the subject, the metrics and how they are measured (decisions 2 to 5), and put the data-plane form to the owner (decision 6) as two HQs. Slices 1 and 2 of its decision 7 landed (T-0570, PR #383; T-0571, PR #384). Slices 3 and 4 waited for the answers.

The owner has now answered both (`PROCESS/STATE.json`):

- **HQ-0102** (HQ-A of ADR-0206), resolved 2026-12-06T15:10:56Z, owner in chat: "① a ② a ③ a (가)". So:
  - ① (a): no given whole-LLM code form now — the first task that needs one (a vendor program, for example) asks its form;
  - ② (a): the key is the `hw_profile` key shared by every bound run, plus the model identity `{config_sha256, tokenizer_sha256, weights_sha256}`; the code identity is the binding; no `db/` index until a reader needs one; refuse when the bound runs have more than one `hw_profile` key, or when the evaluation document's stated `hw_profile` key differs from the runs';
  - ③ (a) with (가): a new record `db/<hw_profile_key>/llm_eval.ndjson`, one JSON line per evaluation, appended by the evaluation command and kept as one commit of the data repository; only an evaluation that reached figures (`verdict` `match` or `no_match`) leaves a line.
- **HQ-0103** (HQ-B), resolved 2026-12-06T13:11:49Z: (a) — S, G and R are the user's per evaluation with no defaults, stated in the record; figures of different S or G are not compared.

The members of a line are the table of ADR-0206 decision 6.4, which the owner approved with ③ (a). This is an owner-approved frame change (A-13, D23), so it is **not** a BLOCKED reason; this task writes it down and lands its first code (D20 ①).

This task is **slice 3** (the record's writer and validator). **T-0583** is slice 4 (the command `python -m hilclaw.llm_eval`) and checks P3-12.

**What the §9 ADR still decides.** The owner chose the form. The writing rules around it were not asked and are design-level (§9):

- how the line is appended (a torn tail, a concurrent writer);
- how the data repository commit is made and what it holds (the line file, and a `hw_profile.json` the writer created);
- how `eval_id` is made unique in the file;
- what the validator refuses and how a refused line is reported (ADR-0206 decision 6.4 "Readers": reported, not skipped silently).

Follow the existing records and code (ADR-0006/`hilclaw.events` for an ndjson file and its torn tail, ADR-0014/`hilclaw.once_write` and `hilclaw.key_records` for files and the key directory, ADR-0127/`hilclaw.run_commit` for commits of the data repository, `hilclaw.run_id` for the `run_id` form). Where they fit, reuse; where not, say why in the ADR.

**Size.** The ADR, four register edits and a new module of roughly 300 to 400 lines may pass the 600-line recommendation (D30). There is no natural split: the ADR is the record of this code (D20 ①), and the command is already a separate task.

**Order check (D27 ①)** at planning time (main `2396bd9d`): no open PR, no open `nightly-failure` issue, no `실패` item in `PROCESS/RuntimeAcceptance.md` (RA-0056 `미확인`), no unresolved HQ.

**Brake (D31 ②).** This is the PLAN item's own work, which is exempt. Do not harden other existing paths.

**Open questions (D27 ⑥ ⑦).** If an owner-only part appears (a frame change beyond HQ-0102's answer and ADR-0206 decision 6.4 — for example a member the table lacks, a `unit` member, a `db/` index, a different file place), write it in `## Result` as an HQ in the DRIVER §8 structure: Korean; the issue; options (a)/(b)… with the executor's recommendation; what it blocks and what it does not. Land the rest and return `DONE`. Do not ask again: HQ-0102, HQ-0103, HQ-0088 ④ (perplexity), HQ-0090 (GPU and NPU memory figures).

## Required Reading

- `PROCESS/DRIVER.md`:
  - **§3-5 and §5**: branch `claude/T-0582-<slug>`, the `Task: T-0582` trailer and the PR body's last line, size D30, tests D12, list assertions D21, and **storage D29** (temporary files only under `${TMPDIR:-/tmp}/hilclaw-driver/T-0582/`).
  - §3 (D23): the approved open lists and what a frame change is.
  - §6 lines **D27 ⑥ ⑦**, **D29** ("task가 요구하는 벤더 툴체인이 있는지는 planner가 아니라 executor가 코드를 쓰기 전에 머신에서(넣어 둔 이미지 포함) 확인한다"; no vendor toolchain is expected here) and **D31**.
  - §8 and §9.
- `PROCESS/PLAN.md` P3-12 (line ~73).
- `PROCESS/STATE.json` `humanQuestions`: **HQ-0102** and **HQ-0103** (question and the whole `decision`), HQ-0096 (① (b)), HQ-0084 (② — the model directory stays outside the data plane).
- ADRs:
  - [ADR-0206](../../ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md): all; especially decisions 3 to 7 and the 6.4 member table.
  - [ADR-0004](../../ARCHITECTURE/decisions/ADR-0004-od8-data-plane-layout.md) decisions 1, 5 and 8; [ADR-0001](../../ARCHITECTURE/decisions/ADR-0001-od4-key-schema.md) (the key and its record).
  - [ADR-0006](../../ARCHITECTURE/decisions/ADR-0006-od8-events-log.md) (an ndjson file, append, torn tail) and [ADR-0014](../../ARCHITECTURE/decisions/ADR-0014-od8-whole-file-writes.md) (write steps).
  - [ADR-0127](../../ARCHITECTURE/decisions/ADR-0127-od8-commit-step.md) and [ADR-0134](../../ARCHITECTURE/decisions/ADR-0134-od26-first-case-key-records-store.md) decision 7 (commits of the data repository and the key record files).
  - [ADR-0076](../../ARCHITECTURE/decisions/ADR-0076-od8-instance-start-required-members.md) (`source_commit` optional; OD-8 ⑳) and [ADR-0018](../../ARCHITECTURE/decisions/ADR-0018-od8-instance-record-hw-profile.md) decision 2.
  - [ADR-0208](../../ARCHITECTURE/decisions/ADR-0208-od33-cuda-kernel-record-in-a-run.md) as a recent example of an ADR recording an owner's HQ answer (the Status's three kinds of content).
- Recording rules, to be followed rather than copied from earlier tasks:
  - `ARCHITECTURE/Requirements.md` register **"행 형식"** (line ~85); rows FR-19 (line ~37), OD-31, OD-32, OD-33 (lines ~123–125);
  - `ARCHITECTURE/OpenDecisionProposals.md` header **"기록 규칙"** (line ~8) and § OD-31 (~601), § OD-32 (~639), § OD-33 (~657);
  - `ARCHITECTURE/StandardScenarios.md` S12 (line ~166) and the first paragraph of **§검사 결과** (line ~188).
- Code: `hilclaw/layout.py` (`hw_profile_dir`, `hw_profile_record`), `hilclaw/key_records.py` (`store_hw_profile`), `hilclaw/keys.py`, `hilclaw/events.py`, `hilclaw/once_write.py`, `hilclaw/run_commit.py`, `hilclaw/run_id.py`, `hilclaw/data_root_source.py`; `hilclaw/model_graph_container.py` (`TimedContainerExecution`, `TimedContainerRun`) for the raw values the line is built from.
- `PROCESS/tasks/T-0569-llm-level-evaluation-design.md`, `T-0570-graph-program-timed-form.md` and `T-0571-graph-program-container-path-and-peak-memory.md` `## Result`.

## Acceptance Criteria

1. **ADR-0209** (`ARCHITECTURE/decisions/ADR-0209-od33-llm-evaluation-record.md`; take the next free number if 0209 is taken), accepted under DRIVER §9. Its Status names three kinds of content: the owner's (HQ-0102 ①–③ with (가), HQ-0103 (a); cited by id and not restated beyond what a reader needs), the integrator's notes in those `decision`s if any, and the ADR's own. It decides, with reasons:
   1. **The record as answered**: the place `db/<hw_profile_key>/llm_eval.ndjson`; the members by reference to ADR-0206 decision 6.4 (`model` the object of 6.3 (a)); `schema_version` 1; that only an evaluation with `verdict` `match` or `no_match` leaves a line; the derivation rules of the summaries the validator checks.
   2. **The validator**: strict on `schema_version`, members, types and ranges; the summaries recomputed from `pass_ns`, `run_memory_bytes`, S and G and compared (state the comparison for the non-integer `decode_time_per_token_ns` and the rates); `eval_id` unique in the file; how a refused line or a torn tail is reported (not skipped silently).
   3. **The writer**: how the line is made from the raw values (so the command cannot write summaries that disagree with the raw members); how it is appended (one write of a whole line ending in LF; the torn-tail rule; what happens when the key directory is missing — created with its `hw_profile.json` through `key_records`); and the **one commit** of the data repository: which paths it holds (the line file and a `hw_profile.json` the commit's `HEAD` lacks; nothing else), its message, and what it does when the data root is not a repository, the working tree has other changes in those paths, or `git` fails. Reuse `run_commit`'s way of running `git` where it fits.
   4. **The identity helpers** the command will need, if this ADR places them here: the model identity hashes of 6.3 (a) (`config.json`, `tokenizer.json`, the safetensors files' bytes concatenated in name order, no shard index) and `eval_id` in the `run_id` form.
   5. Its A-13 reading (the owner-approved frame change; no approved open list gains a value — "측정 단위" does not reach this record), Consequences ("Less exact, not edited" sentences of earlier records, if any), Boundaries (given whole-LLM code per HQ-0102 ① (a); index; GPU/NPU memory; batch and requests above 1) and the slices (this task's and T-0583's).

   Add one pointer line to ADR-0206 (Status or decision 6) that decision 6 is answered by HQ-0102/HQ-0103 and recorded in ADR-0209. Change no other sentence of an accepted record.
2. **Registers.** Do not copy the wording of earlier task files.
   - `ARCHITECTURE/Requirements.md`: FR-19's open-parts list loses what is answered (the LLM-level record form, the evaluation lengths, the key of LLM-wide code) and keeps the given whole-LLM bundle as asked when needed; OD-33's row gains one ADR-0209 link in `**확정분**` and the owner decision in one phrase, and `**잔여**` is rewritten in place; OD-31's and OD-32's rows only where ADR-0206 pointed their remainders to decision 6.4 (⑨'s record form; ⑥/⑧ and OD-32 ④ as far as this answers them). Follow the register's "행 형식".
   - `ARCHITECTURE/OpenDecisionProposals.md` § OD-33 (and § OD-31/§ OD-32 where touched): one `채택분` line each, and the sub-question status rewritten in place by the "기록 규칙".
   - Recheck coverage by the first paragraph of `ARCHITECTURE/StandardScenarios.md` §검사 결과; update S12's notes in place where they name the asked parts; record in the history only if a verdict changes.
3. **Code** — `hilclaw/llm_eval_record.py` (new) and a path function in `hilclaw/layout.py` (for example `llm_eval_file(data_root, hw_profile_key)`), as ADR-0209 decides:
   - the validator of one line and the reader of the file;
   - the builder of a line from raw values (summaries computed, never taken from the caller);
   - the append-and-commit writer;
   - the identity helpers if ADR-0209 places them here.

   No command, no MCP tool and no registry entry (that is T-0583's command, and no FR-10 tool is asked). No existing module changes behaviour; `hilclaw/model_check.py`, `model_forward.c` and `model_forward_run.py` are not touched (ADR-0193 decision 5).
4. **Tests** (D12): `tests/test_llm_eval_record.py` with happy, error, branch and negative cases for every public function. Cover at least: a valid line for G = 1 (decode members absent) and G ≥ 2; each wrong `schema_version`, missing/extra member, wrong type, even R, `pass_ns` with a 0 entry, summaries that disagree with the raw members, all-`null` and mixed `run_memory_bytes`; a duplicate `eval_id`; a torn tail; a missing key directory (created with `hw_profile.json`); the commit in a temporary git repository holding exactly the expected paths; a data root that is no repository; `git` failing.

   Existing tests stay unchanged except list assertions under D21. Foreseen: `tests/test_layout.py::test_module_defines_no_reader_writer_or_entry_point` (the public-name set of `layout` gains the new path function). List each changed assertion in the PR body.

   Verification: the full suite passes; `hilclaw/` line and function coverage ≥ 80%; `ruff check` and `ruff format --check` pass.
5. **Process**: follow the dev-item-address steps. Open a Draft PR (code mode; the ADR and documents in the same PR, D20 ①) and run a context-isolated review to Approve (≤ 14 rounds, D28). The review prompt names: the owner's answers are not reopened; no member beyond ADR-0206 decision 6.4; summaries derived, not trusted; no command or tool. Once CI is green, self squash-merge with the PR body's last line `Task: T-0582`. In `Result` record the language and reason, ADR-0209's choices for 1.2 to 1.4 in one line each (T-0583 reads them), the public functions T-0583 calls with their signatures, any HQ, and any runtime acceptance item (D22; none expected). Remove the task directory with `rm -r` (D29). After the merge, post the §9 notice on issue #5 with the driver footer (DRIVER §8).

## Out of Scope

- The command `python -m hilclaw.llm_eval`, the check, the timed runs, the token tie and the binding checks (T-0583).
- Given whole-LLM code (HQ-0102 ① (a)), a `db/` index, perplexity and evaluation data, GPU/NPU memory figures, batch sizes or request counts above 1, vendor targets in this evaluation.
- Any change to `model_check`, `model_forward.c`, `model_forward_run.py`, the graph program or its container path.
- Installing anything or pulling any image.
- Starting `claude` in any form (D16), and a test run (D25).

## Follow-ups

## Result

PR #395 squash-merged as `6e9fa8d4`; branch deleted. Review: 2 rounds (round 1 Request changes — autocrlf `HEAD` check, member order in `append`, `BAD_RAW` cases naming the refusing member, owner answer date; round 2 Approve, one doc nit fixed under D20). CI green (Python 3.11/3.14, coverage, C, sh, test presence). Not BLOCKED.

- Language: Python, like the data-plane file modules (`events`, `key_records`, `run_commit`) whose helpers it reuses; standard library only.
- Landed: ADR-0209 (new), ADR-0206 Status pointer, Requirements FR-19 / OD-31·32·33 rows, OpenDecisionProposals OD-31 ⑥⑨, OD-32 ④, OD-33 ①⑤⑥, StandardScenarios S12 steps 4–5 and recheck line (no verdict changed); `hilclaw/llm_eval_record.py` (new), `hilclaw.layout.llm_eval_file`.
- Public API for T-0583: `build_line(...)`, `append(data_root, hw_profile, line) -> commit id`, `model_identity(directory)`, `validate(line)`, `read(data_root, hw_profile_key) -> Record(lines, refused, torn_tail)`, `layout.llm_eval_file(data_root, hw_profile_key)` (details in ADR-0209 §1.2–1.4).
- D21 edit: `tests/test_layout.py::test_module_defines_no_reader_writer_or_entry_point` (public-name set gains `llm_eval_file`), listed in the PR body.
- Tests: `tests/test_llm_eval_record.py`, 170 tests; 100 % line/branch coverage for `llm_eval_record.py` and `layout.py`.
- Size (D30): ~870 non-test lines (module 728, ADR 114); no natural split — the ADR is this code's record and the command is T-0583.
- §9 notice: https://github.com/myungjoo/HIL-Claw/issues/5#issuecomment-7460400248
- HQ: none. Runtime acceptance items: none new (ADR-0206 slice-4 item stays with T-0583). Follow-ups: none.
- Storage: task directory removed; no images, no installs.
