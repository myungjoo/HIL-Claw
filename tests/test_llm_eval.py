import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import test_model_check as check_tests
import test_model_forward as forward
import test_model_forward_container as container_tests
import test_model_graph_container as graph_container_tests
import test_model_run_binding as binding_tests
from test_llm_eval_record import changed, git, head, isolated_git  # noqa: F401
from test_model_forward_container import (  # noqa: F401
    ended,
    image,
    parent,
    run_result,
    started,
    timed_out,
    user,
)

from hilclaw import (
    keys,
    layout,
    llm_eval,
    llm_eval_record,
    local_run,
    model_check,
    model_files,
    model_forward_container,
    model_forward_run,
    model_graph,
    model_graph_container,
    model_run_binding,
    spec_feedback,
    standin_copies,
    standin_image,
    standin_profile,
    targets,
    tools,
)
from hilclaw import source_commit as source_commit_module
from hilclaw.clang_build import BuildResult
from hilclaw.llm_eval import EXIT_STATUS, main
from hilclaw.model_execute import BuildFailed
from hilclaw.model_forward_container import Unavailable

PROMPT_IDS = check_tests.PROMPT_IDS
N = check_tests.N
R = 3
WAITER = f"{container_tests.INSIDE}/waiter"
LINE = b"\nwaiter_max_rss_kib 2048\n"
PROFILE = binding_tests.PROFILE
KEY = keys.hw_profile_key(PROFILE).name
OTHER_PROFILE = {**PROFILE, "revision": "other-revision"}
OTHER_KEY = keys.hw_profile_key(OTHER_PROFILE).name
RECORD = f"db/{KEY}/llm_eval.ndjson"
STORED = f"db/{KEY}/hw_profile.json"


def timed_bytes(tokens, generation, start=100, step=10, resolution=1):
    readings = [start + step * i for i in range(generation + 1)]
    words = np.array([*tokens, *readings, resolution], dtype=np.uint64)
    return words.tobytes() + b"end\n"


class Client(container_tests.Client):
    """The forward program's stub client, with timed graph-program runs under the waiter."""

    def __init__(self):
        super().__init__()
        self.tokens = None
        self.timed_script = {}
        self.timed_runs = 0
        self.on_timed = None

    def __call__(self, command, *, timeout_s, env=None, **options):
        command = list(command)
        if command[1] != "run" or started(command)[1] != WAITER:
            return super().__call__(command, timeout_s=timeout_s, env=env, **options)
        self.calls.append((command, timeout_s, env, options))
        index = self.timed_runs
        self.timed_runs += 1
        if self.on_timed is not None:
            self.on_timed(index)
        act = self.timed_script.get(index)
        if act is not None:
            return act(command)
        generation = len(self.tokens) - len(PROMPT_IDS)
        stdout = timed_bytes(self.tokens, generation, step=10 * (index + 1)) + LINE
        return run_result(command, 0, stdout=stdout, stderr=b"said")


@pytest.fixture(autouse=True)
def client(monkeypatch):
    stub = Client()
    monkeypatch.setattr(local_run, "run", stub)
    return stub


@pytest.fixture(autouse=True)
def source_commit(monkeypatch):
    monkeypatch.setattr(llm_eval, "_SOURCE", Path(os.devnull))


class Stage(check_tests.Stage):
    """``model_check``'s stage, with the command's members and a data repository."""

    def __init__(self, tmp_path, stub, monkeypatch, parent_directory):
        super().__init__(tmp_path, stub, monkeypatch, parent_directory)
        (self.directory / "tokenizer.json").write_text("{}", encoding="utf-8")
        git(self.root, "init", "-q", "-b", "main")
        (self.root / "README").write_text("data\n", encoding="utf-8")
        git(self.root, "add", "README")
        git(self.root, "commit", "-q", "-m", "start")
        self.members |= {
            "repetitions": R,
            "hw_profile": {"key": KEY, "record": PROFILE},
        }
        self.timed(self.greedy)

    def timed(self, selected, prompt=PROMPT_IDS):
        self.client.tokens = [*prompt, *selected]

    def report(self, selected, change=None, logits_on=None):
        super().report(selected, change, logits_on)
        self.timed(selected)

    def call(self, args, source=None):
        stdout = io.BytesIO()
        status = main(
            args,
            source=source if source is not None else lambda: str(self.root),
            stdout=stdout,
            stderr=io.BytesIO(),
        )
        line = stdout.getvalue()
        assert line.endswith(b"\n") and line.count(b"\n") == 1
        line.decode("ascii")
        told = json.loads(line)
        assert status == EXIT_STATUS[told["outcome"]]
        return told

    def record(self):
        return llm_eval_record.read(self.root, KEY)

    def commits(self):
        return int(git(self.root, "rev-list", "--count", "HEAD").decode())


@pytest.fixture
def stage(tmp_path, client, monkeypatch, parent):  # noqa: F811
    return Stage(tmp_path, client, monkeypatch, parent)


def assert_no_line(stage):
    assert stage.record().lines == ()
    assert stage.commits() == 1
    assert not layout.llm_eval_file(stage.root, KEY).exists()
    assert os.listdir(stage.parent) == []


def assert_early(stage, told, outcome):
    assert told["outcome"] == outcome, told
    assert stage.client.calls == []
    assert stage.packages.loads == []
    assert_no_line(stage)


def test_a_match_leaves_one_valid_line_and_one_commit(stage):
    before = head(stage.root)
    told = stage.run()
    assert told["outcome"] == "match", told
    found = stage.record()
    assert found.lines == (told["line"],) and found.refused == ()
    assert found.torn_tail == 0
    assert stage.commits() == 2
    assert git(stage.root, "rev-parse", "HEAD^").decode().strip() == before
    assert told["commit"] == head(stage.root)
    assert changed(stage.root) == {RECORD, STORED}
    line = told["line"]
    assert line["eval_id"] == told["eval_id"]
    assert line["verdict"] == "match"
    assert line["hw_profile_key"] == KEY
    assert line["prompt_token_ids"] == PROMPT_IDS
    assert (line["generation_length"], line["repetitions"]) == (N, R)
    assert line["pass_ns"] == [[10 * r] * N for r in (1, 2, 3)]
    assert line["run_memory_bytes"] == [2048 * 1024] * R
    assert line["time_to_first_token_ns"] == 20
    assert line["decode_time_per_token_ns"] == 20
    assert line["resolution_ns"] == 1
    assert (line["rtol"], line["atol"]) == (check_tests.RTOL, check_tests.ATOL)
    assert "source_commit" not in line
    assert line["model"] == llm_eval_record.model_identity(stage.directory)
    assert line["toolchain"] == {
        "compiler": PROFILE["toolchain"]["clang"],
        "image": container_tests.IMAGE,
        "flags": list(forward.KERNEL_FLAGS),
        "program_flags": ["-O2"],
        "program_trailing_flags": ["-ldl"],
    }
    digest = llm_eval_record._sha256((model_graph.LLAMA_GRAPH,))
    assert line["graph_sha256"] == digest
    assert set(line["binding"]) == set(model_forward_run.CALL_SITES)
    for site, entry in line["binding"].items():
        run = stage.members["runs"][site]
        assert entry == {"run_id": run, "round": 0, "candidate": 1, "attempt": 1}
    assert os.listdir(stage.parent) == []


def test_the_timed_runs_use_the_target_waiter_flags_and_the_check_limits(stage):
    stage.run()
    waiter_builds = [
        call
        for call in stage.client.calls
        if call[0][1] == "run"
        and started(call[0])[1] == "clang"
        and "waiter" in started(call[0])[2][-1]
    ]
    assert len(waiter_builds) == 1
    command, timeout_s, _, _ = waiter_builds[0]
    flags = targets.target(standin_profile.ACCELERATOR).waiter_flags
    assert tuple(started(command)[2][: len(flags)]) == flags
    assert timeout_s == stage.members["build_timeout_s"]
    timed = [
        call
        for call in stage.client.calls
        if call[0][1] == "run" and started(call[0])[1] == WAITER
    ]
    assert len(timed) == R
    assert all(call[1] == stage.members["run_timeout_s"] for call in timed)


def test_a_no_match_leaves_one_line_marked_no_match(stage):
    stage.report(check_tests.other_last(stage.greedy))
    told = stage.run()
    assert told["outcome"] == "no_match", told
    assert told["line"]["verdict"] == "no_match"
    assert stage.record().lines == (told["line"],)
    assert stage.commits() == 2


def test_two_evaluations_append_two_lines_and_two_commits(stage):
    first = stage.run()
    second = stage.run()
    assert first["eval_id"] != second["eval_id"]
    assert stage.record().lines == (first["line"], second["line"])
    assert stage.commits() == 3
    assert changed(stage.root) == {RECORD}


def test_g_of_one_has_no_decode_summaries(stage):
    stage.report(check_tests.greedy_of(stage.weights, PROMPT_IDS, 1))
    told = stage.run(n=1)
    assert told["outcome"] == "match", told
    line = told["line"]
    assert line["generation_length"] == 1
    assert "decode_time_per_token_ns" not in line
    assert "decode_tokens_per_s" not in line


def test_r_of_one_is_one_timed_run(stage):
    told = stage.run(repetitions=1)
    assert told["outcome"] == "match", told
    assert told["line"]["repetitions"] == 1
    assert stage.client.timed_runs == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"repetitions": ...},
        {"hw_profile": ...},
        {"repetitions": 2},
        {"repetitions": 0},
        {"repetitions": -1},
        {"repetitions": 3.0},
        {"repetitions": True},
        {"repetitions": "3"},
        {"extra": 1},
        {"n": ...},
        {"n": 0},
        {"parent": 3},
        {"hw_profile": []},
        {"hw_profile": {"key": KEY}},
        {"hw_profile": {"key": KEY, "record": PROFILE, "other": 1}},
        {"hw_profile": {"key": OTHER_KEY, "record": PROFILE}},
        {"hw_profile": {"key": KEY, "record": {**PROFILE, "revision": 1}}},
        {
            "hw_profile": {
                "key": keys.hw_profile_key({**PROFILE, "toolchain": {"cc": "x"}}).name,
                "record": {**PROFILE, "toolchain": {"cc": "x"}},
            }
        },
    ],
)
def test_a_refused_document_starts_nothing(stage, changes):
    assert_early(stage, stage.run(**changes), "refused_document")


def test_a_refusal_names_the_member(stage):
    assert "repetitions" in stage.run(repetitions=4)["reason"]
    assert "unknown members: ['extra']" in stage.run(extra=1)["reason"]
    assert "missing members: ['hw_profile']" in stage.run(hw_profile=...)["reason"]
    told = stage.run(hw_profile={"key": KEY, "record": {**PROFILE, "toolchain": {}}})
    assert told["reason"].startswith("InvalidInstanceError: hw_profile.record")


def test_usage_and_decoding_refusals(stage, tmp_path):
    assert_early(stage, stage.call([]), "bad_usage")
    assert_early(stage, stage.call(["a", "b"]), "bad_usage")
    told = stage.call([str(tmp_path / "none.json")])
    assert_early(stage, told, "unreadable_input")
    stage.document_file.write_bytes(b'{"n":1,"n":2}')
    assert_early(stage, stage.call([str(stage.document_file)]), "bad_input")


def profile_of(accelerator):
    record = {**PROFILE, "accelerator": accelerator}
    return {"key": keys.hw_profile_key(record).name, "record": record}


@pytest.mark.parametrize("accelerator", [targets.VIRTUAL_NPU, "no_such_target"])
def test_a_target_without_model_run_is_refused(stage, accelerator):
    told = stage.run(hw_profile=profile_of(accelerator))
    assert_early(stage, told, "other_target")
    assert told["accelerator"] == accelerator


def test_no_data_root_is_told(stage, tmp_path):
    stage.document_file.write_text(json.dumps(stage.members), encoding="utf-8")
    told = stage.call([str(stage.document_file)], source=lambda: str(tmp_path / "x"))
    assert_early(stage, told, "no_data_root")


def test_bound_runs_of_two_keys_are_refused(stage):
    other = "synthetic-other-key"
    contract = binding_tests.attempts.FORWARD_CONTRACT["gemm"]
    binding_tests.write_instance(
        stage.root,
        other,
        contract=contract,
        hw_profile={"key": OTHER_KEY, "record": OTHER_PROFILE},
    )
    binding_tests.write_attempt(stage.root, 0, 1, other, contract, "gemm.c")
    for name in (binding_tests.SIM, binding_tests.BOARD):
        binding_tests.step(stage.root, 0, name, 1, other, result=binding_tests.PASS)
    result = binding_tests.timing([20] * 5)
    binding_tests.step(stage.root, 0, binding_tests.TIMING, 1, other, result=result)
    told = stage.run(runs=stage.members["runs"] | {"qkv": other})
    assert_early(stage, told, "hw_profile_keys")
    assert told["keys"] == sorted([KEY, OTHER_KEY])


def test_a_stated_key_other_than_the_runs_is_refused(stage):
    stated = {"key": OTHER_KEY, "record": OTHER_PROFILE}
    told = stage.run(hw_profile=stated)
    assert_early(stage, told, "hw_profile_differs")
    assert (told["stated"], told["runs"]) == (OTHER_KEY, KEY)


def test_a_run_that_gives_no_binding_is_told(stage):
    told = stage.run(runs=stage.members["runs"] | {"qkv": "synthetic-missing"})
    assert_early(stage, told, "run_binding")
    assert told["reason"] == model_run_binding.RUN_MISSING
    assert (told["call_site"], told["run_id"]) == ("qkv", "synthetic-missing")


def test_a_failed_incumbent_read_of_the_derivation_is_run_binding(stage, monkeypatch):
    def fails(root, run):
        raise tools.ToolFailure(tools.KIND_RUN_FILE_INVALID, "synthetic")

    real = model_run_binding.binding_from_runs

    def binding(*arguments, **options):
        found = real(*arguments, **options)
        monkeypatch.setattr(spec_feedback, "incumbent", fails)
        return found

    monkeypatch.setattr(model_run_binding, "binding_from_runs", binding)
    told = stage.run()
    assert_early(stage, told, "run_binding")
    assert told["reason"] == tools.KIND_RUN_FILE_INVALID


def test_an_incumbent_gone_after_the_binding_is_run_binding(stage, monkeypatch):
    real = model_run_binding.binding_from_runs

    def binding(*arguments, **options):
        found = real(*arguments, **options)
        monkeypatch.setattr(spec_feedback, "incumbent", lambda root, run: None)
        return found

    monkeypatch.setattr(model_run_binding, "binding_from_runs", binding)
    told = stage.run()
    assert_early(stage, told, "run_binding")
    assert told["reason"] == model_run_binding.NO_INCUMBENT


@pytest.mark.parametrize("where", ["directory", "root"])
def test_a_parent_inside_the_model_or_data_is_refused(stage, where):
    told = stage.run(parent=str(getattr(stage, where)))
    assert_early(stage, told, "refused_parent")


def test_a_missing_parent_is_a_file_system_refusal(stage, tmp_path):
    told = stage.run(parent=str(tmp_path / "builds-none"))
    assert_early(stage, told, "file_system")


def test_without_parent_the_document_is_written_in_the_temporary_directory(
    stage, monkeypatch, tmp_path
):
    place = tmp_path / "system-temp"
    place.mkdir()
    monkeypatch.setattr(llm_eval.tempfile, "gettempdir", lambda: str(place))
    seen = []
    real = model_check.main

    def check(argv, **options):
        seen.append((argv, json.loads(Path(argv[0]).read_text(encoding="utf-8"))))
        return real(argv, **options)

    monkeypatch.setattr(model_check, "main", check)
    told = stage.run(parent=...)
    assert told["outcome"] == "match", told
    [(argv, document)] = seen
    assert Path(argv[0]).parent.parent == place
    assert Path(argv[0]).parent.name.startswith(llm_eval.PREFIX)
    assert set(document) == model_check._REQUIRED
    assert os.listdir(place) == []


def test_model_check_gets_its_own_document_and_the_same_data_root(stage, monkeypatch):
    seen = []
    real = model_check.main

    def check(argv, *, source, stdout, stderr):
        seen.append((json.loads(Path(argv[0]).read_text(encoding="utf-8")), source()))
        return real(argv, source=source, stdout=stdout, stderr=stderr)

    monkeypatch.setattr(model_check, "main", check)
    stage.run()
    [(document, root)] = seen
    assert document == {
        name: value
        for name, value in stage.members.items()
        if name not in ("repetitions", "hw_profile")
    }
    assert Path(root) == stage.root


def test_no_image_is_model_checks_container_unavailable(stage, monkeypatch):
    monkeypatch.delenv(standin_image.ENV_IMAGE)
    told = stage.run()
    assert told["outcome"] == "container_unavailable", told
    assert stage.client.calls == []
    assert_no_line(stage)


@pytest.mark.parametrize(
    ("index", "act", "outcome"),
    [
        (0, ended(1, stderr=b"bad"), "build_failed"),
        (0, ended(125), "container_unavailable"),
        (len(forward.KINDS) + 1, timed_out, "run_failed"),
        (len(forward.KINDS) + 1, ended(0, stdout=b"short"), "run_failed"),
    ],
)
def test_each_failure_of_the_check_leaves_no_line(stage, index, act, outcome):
    stage.client.script[index] = act
    told = stage.run()
    assert told["outcome"] == outcome, told
    assert stage.client.timed_runs == 0
    assert_no_line(stage)


def test_a_check_outcome_is_passed_on_unchanged(stage, monkeypatch):
    def check(argv, *, source, stdout, stderr):
        stdout.write(b'{"outcome":"reference_failed","reason":"r","detail":"d"}\n')
        return model_check.EXIT_STATUS["reference_failed"]

    monkeypatch.setattr(model_check, "main", check)
    told = stage.run()
    assert told == {"outcome": "reference_failed", "reason": "r", "detail": "d"}
    assert_no_line(stage)


@pytest.mark.parametrize(
    ("setup", "outcome"),
    [
        (
            lambda s: setattr(s.packages, "tokenizer_error", OSError("x")),
            "tokenizer_failed",
        ),
        (lambda s: (s.directory / "config.json").unlink(), "model_file"),
        (lambda s: setattr(s.packages, "dtype", "float32"), "reference_failed"),
    ],
)
def test_other_check_outcomes_leave_no_line(stage, setup, outcome):
    setup(stage)
    told = stage.run()
    assert told["outcome"] == outcome, told
    assert stage.client.timed_runs == 0
    assert_no_line(stage)


def test_a_check_that_writes_no_line_is_a_fault(stage, monkeypatch):
    monkeypatch.setattr(model_check, "main", lambda argv, **options: 0)
    told = stage.run()
    assert told == {"outcome": "fault", "fault": "JSONDecodeError"}
    assert_no_line(stage)


@pytest.mark.parametrize(
    ("act", "failed", "returncode"),
    [
        (timed_out, "timeout", None),
        (ended(3, stderr=b"bad \xff"), "exit_status", 3),
        (ended(0, stdout=b"no waiter line"), "waiter_line", 0),
        (ended(0, stdout=b"short" + LINE), "report_form", 0),
    ],
)
def test_a_failed_timed_run_leaves_no_line(stage, act, failed, returncode):
    stage.client.timed_script[1] = act
    told = stage.run()
    assert told["outcome"] == "timed_run_failed", told
    assert told["failed"] == failed
    assert told["returncode"] == returncode
    assert told["removed"] is True
    assert stage.client.timed_runs == 2
    if returncode == 3:
        assert told["stderr"] == "bad �"
    assert_no_line(stage)


def test_a_timed_run_whose_clock_did_not_advance_leaves_no_line(stage):
    tokens = [*PROMPT_IDS, *stage.greedy]
    stdout = timed_bytes(tokens, N, step=0) + LINE
    stage.client.timed_script[0] = ended(0, stdout=stdout)
    told = stage.run()
    assert told["outcome"] == "timed_run_failed"
    assert told["failed"] == "not_increasing"
    assert_no_line(stage)


def test_a_failed_timed_build_leaves_no_line(stage):
    stage.client.script[len(forward.KINDS) + 2] = ended(1, stderr=b"bad")
    told = stage.run()
    assert told["outcome"] == "timed_build_failed", told
    assert told["kernel"] == 0
    assert told["output"] == "kernel-0.so"
    assert told["returncode"] == 1 and told["timed_out"] is False
    assert "bad" in told["log"]
    assert told["removed"] is True
    assert stage.client.timed_runs == 0
    assert_no_line(stage)


def test_a_runtime_status_of_a_timed_build_is_timed_container_unavailable(stage):
    stage.client.script[len(forward.KINDS) + 2] = ended(125)
    told = stage.run()
    assert told["outcome"] == "timed_container_unavailable", told
    assert told["reason"] == model_forward_container.RUNTIME_STATUS
    assert told["removed"] is True
    assert_no_line(stage)


def test_a_timed_copy_that_cannot_be_read_is_copy_failed(stage, monkeypatch):
    real = model_check.main

    def check(*arguments, **options):
        status = real(*arguments, **options)

        def fails(directory, *rest, **more):
            raise standin_copies.CopyError(standin_copies.KERNEL_FILE_UNREADABLE)

        monkeypatch.setattr(model_graph_container, "_copy_kernel", fails)
        return status

    monkeypatch.setattr(model_check, "main", check)
    told = stage.run()
    assert told == {
        "outcome": "copy_failed",
        "reason": standin_copies.KERNEL_FILE_UNREADABLE,
    }
    assert_no_line(stage)


class Outcome:
    def __init__(self, ok, outcomes=()):
        self.ok = ok
        self.outcomes = outcomes


def timed_execution(**members):
    made = dict.fromkeys(model_graph_container.TimedContainerExecution._fields)
    made["check"] = Outcome(True)
    made.update(members)
    return model_graph_container.TimedContainerExecution(**made)


def replace_timed(monkeypatch, execution):
    monkeypatch.setattr(
        model_graph_container, "execute_timed", lambda *a, **o: execution
    )


def test_a_timed_binding_check_that_is_not_ok_leaves_no_line(stage, monkeypatch):
    item = type("Item", (), {"kind": "no_kernel", "call_site": "qkv", "reason": "r"})
    replace_timed(monkeypatch, timed_execution(check=Outcome(False, [item])))
    told = stage.run()
    assert told == {
        "outcome": "timed_binding_check",
        "outcomes": [{"kind": "no_kernel", "call_site": "qkv", "reason": "r"}],
    }
    assert_no_line(stage)


def test_a_timed_build_of_the_waiter_names_its_output(stage, monkeypatch):
    build = BuildResult(False, 1, False, "/b/waiter", "log", ("clang",), 0.1)
    failed = BuildFailed(None, build)
    replace_timed(monkeypatch, timed_execution(build_failed=failed, removed=True))
    told = stage.run()
    assert told["outcome"] == "timed_build_failed"
    assert (told["kernel"], told["output"]) == (None, "waiter")
    assert_no_line(stage)


def test_no_image_at_the_timed_runs_is_timed_container_unavailable(stage, monkeypatch):
    unavailable = Unavailable(model_forward_container.NO_IMAGE, None)
    replace_timed(monkeypatch, timed_execution(unavailable=unavailable))
    told = stage.run()
    assert told == {
        "outcome": "timed_container_unavailable",
        "reason": model_forward_container.NO_IMAGE,
        "removed": None,
    }
    assert_no_line(stage)


def test_the_timed_runs_take_the_image_read_once(stage, monkeypatch):
    seen = []
    real = model_graph_container.execute_timed

    def timed(*arguments, **options):
        seen.append(options["environ"])
        return real(*arguments, **options)

    monkeypatch.setattr(model_graph_container, "execute_timed", timed)
    stage.run()
    assert seen == [{standin_image.ENV_IMAGE: container_tests.IMAGE}]


def test_a_model_file_refused_at_the_timed_runs_is_told(stage, monkeypatch):
    real = model_check.main

    def check(*arguments, **options):
        status = real(*arguments, **options)

        def fails(directory):
            raise model_files.ModelFileError(model_files.NO_CONFIG, "gone")

        monkeypatch.setattr(model_files, "read", fails)
        return status

    monkeypatch.setattr(model_check, "main", check)
    told = stage.run()
    assert told["outcome"] == "model_file"
    assert told["reason"] == model_files.NO_CONFIG
    assert stage.client.timed_runs == 0
    assert_no_line(stage)


def test_timed_tokens_that_differ_leave_no_line(stage):
    stage.timed(check_tests.other_last(stage.greedy))
    told = stage.run()
    assert told["outcome"] == "token_tie", told
    assert told["run"] == 0
    assert told["executor_tokens"] == stage.greedy
    assert told["timed_tokens"] == check_tests.other_last(stage.greedy)
    assert told["prompt_tokens"] == told["timed_prompt"] == PROMPT_IDS
    assert_no_line(stage)


def test_a_timed_prompt_that_differs_leaves_no_line(stage):
    tokens = [0, 0, 0, *stage.greedy]
    stage.client.timed_script[2] = ended(0, stdout=timed_bytes(tokens, N) + LINE)
    told = stage.run()
    assert told["outcome"] == "token_tie"
    assert told["run"] == 2
    assert told["timed_prompt"] == [0, 0, 0]
    assert_no_line(stage)


def better_attempt(root, run):
    contract = binding_tests.attempts.FORWARD_CONTRACT["gemm"]
    binding_tests.write_attempt(root, 1, 1, run, contract, "gemm.c")
    for name in (binding_tests.SIM, binding_tests.BOARD):
        binding_tests.step(root, 1, name, 1, run, result=binding_tests.PASS)
    result = binding_tests.timing([10] * 5)
    binding_tests.step(root, 1, binding_tests.TIMING, 1, run, result=result)


def test_a_binding_that_moves_during_the_timed_runs_leaves_no_line(stage):
    run = stage.members["runs"]["qkv"]
    stage.client.on_timed = lambda index: index == 0 and better_attempt(stage.root, run)
    told = stage.run()
    assert told["outcome"] == "binding_moved", told
    moved = sorted(site for site, name in stage.members["runs"].items() if name == run)
    assert told["call_sites"] == moved
    assert "qkv" in moved
    assert stage.record().lines == ()
    assert stage.commits() == 1


def test_a_second_derivation_that_fails_is_run_binding(stage):
    run = stage.members["runs"]["qkv"]

    def remove(index):
        if index == R - 1:
            os.remove(layout.run_file(stage.root, run, "instance.json"))

    stage.client.on_timed = remove
    told = stage.run()
    assert told["outcome"] == "run_binding"
    assert told["reason"] == model_run_binding.RUN_MISSING
    assert stage.record().lines == ()


def test_a_data_root_that_is_no_repository_is_told(stage):
    os.rename(stage.root / ".git", stage.root / "git-gone")
    told = stage.run()
    assert told["outcome"] == "no_repository", told
    assert "git working tree" in told["reason"]
    assert not layout.llm_eval_file(stage.root, KEY).exists()


def test_a_record_the_writer_refuses_is_told(stage):
    path = layout.llm_eval_file(stage.root, KEY)
    path.parent.mkdir(parents=True)
    path.write_text("not json\n", encoding="utf-8")
    told = stage.run()
    assert told["outcome"] == "record_refused", told
    assert told["kind"] == "WriteRefusedError"
    assert path.read_text(encoding="utf-8") == "not json\n"
    assert stage.commits() == 1


def test_a_stored_hw_profile_that_collides_is_record_refused(stage):
    stored = layout.hw_profile_record(stage.root, KEY)
    stored.parent.mkdir(parents=True)
    stored.write_text(json.dumps(OTHER_PROFILE), encoding="utf-8")
    told = stage.run()
    assert told["outcome"] == "record_refused", told
    assert told["kind"] == "KeyCollisionError"
    assert not layout.llm_eval_file(stage.root, KEY).exists()


def test_a_commit_not_made_keeps_the_line_and_names_it(stage, monkeypatch):
    monkeypatch.setenv("GIT_AUTHOR_NAME", "")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "")
    told = stage.run()
    assert told["outcome"] == "commit_not_made", told
    assert "commit-tree" in told["reason"]
    [line] = stage.record().lines
    assert line["eval_id"] == told["eval_id"]
    assert stage.commits() == 1


def test_an_unexpected_exception_is_a_fault(stage, monkeypatch):
    def fails(**members):
        raise KeyError("x")

    monkeypatch.setattr(llm_eval_record, "build_line", fails)
    assert stage.run() == {"outcome": "fault", "fault": "KeyError"}
    assert_no_line(stage)


def test_a_keyboard_interrupt_is_not_caught(stage, monkeypatch):
    def fails(*arguments, **options):
        raise KeyboardInterrupt

    monkeypatch.setattr(model_check, "main", fails)
    stage.document_file.write_text(json.dumps(stage.members), encoding="utf-8")
    with pytest.raises(KeyboardInterrupt):
        stage.call([str(stage.document_file)])


def commit_all(directory):
    git(directory, "init", "-q", "-b", "main")
    (directory / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    git(directory, "add", "__init__.py")
    git(directory, "commit", "-q", "-m", "source")
    return git(directory, "rev-parse", "HEAD").decode().strip()


def test_a_clean_source_checkout_gives_source_commit(stage, monkeypatch, tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    commit = commit_all(source)
    monkeypatch.setattr(llm_eval, "_SOURCE", source)
    told = stage.run()
    assert told["line"]["source_commit"] == commit


@pytest.mark.parametrize("change", ["edit", "untracked"])
def test_a_changed_source_checkout_gives_no_source_commit(tmp_path, change):
    source = tmp_path / "source"
    source.mkdir()
    commit_all(source)
    name = "__init__.py" if change == "edit" else "new.py"
    (source / name).write_text("x = 2\n", encoding="utf-8")
    assert llm_eval._source_commit(source) is None


def test_no_repository_or_no_commit_gives_no_source_commit(tmp_path):
    assert llm_eval._source_commit(tmp_path) is None
    git(tmp_path, "init", "-q", "-b", "main")
    assert llm_eval._source_commit(tmp_path) is None


def test_git_that_cannot_run_gives_no_source_commit(monkeypatch, tmp_path):
    def fails(*arguments, **options):
        raise source_commit_module.GitNotRunError("no git")

    monkeypatch.setattr(source_commit_module, "_git", fails)
    assert llm_eval._source_commit(tmp_path) is None


def test_the_default_source_is_this_package(monkeypatch):
    seen = []
    monkeypatch.setattr(llm_eval, "_SOURCE", Path(llm_eval.__file__).parent)
    monkeypatch.setattr(
        source_commit_module,
        "_git",
        lambda directory, *a: seen.append(directory) or ended(1)(a),
    )
    assert llm_eval._source_commit() is None
    assert seen == [Path(llm_eval.__file__).parent] * 3


def test_a_package_copy_the_checkout_does_not_track_gives_no_source_commit(
    tmp_path,
):
    commit_all(tmp_path)
    (tmp_path / ".gitignore").write_text("copy/\n", encoding="utf-8")
    git(tmp_path, "add", ".gitignore")
    git(tmp_path, "commit", "-q", "-m", "ignore")
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    assert llm_eval._source_commit(tmp_path) is not None
    assert llm_eval._source_commit(copy) is None


def test_standard_output_missing_is_a_fault(monkeypatch):
    monkeypatch.setattr(llm_eval.sys, "stdout", None)
    stderr = io.BytesIO()
    assert main(["x"], stderr=stderr) == EXIT_STATUS["fault"]
    assert stderr.getvalue().startswith(b"hilclaw.llm_eval: fault:")


@pytest.mark.parametrize("short", [False, True])
def test_a_line_that_cannot_be_written_is_said_on_standard_error(short):
    stderr = io.BytesIO()
    stdout = check_tests.Failing(short)
    status = main([], source=lambda: "x", stdout=stdout, stderr=stderr)
    assert status == EXIT_STATUS["fault"]
    assert b"bad_usage" in stderr.getvalue()


def test_the_default_arguments_are_the_process(monkeypatch):
    stream = io.BytesIO()
    fake = type("Out", (), {"buffer": stream})()
    monkeypatch.setattr(llm_eval.sys, "stdout", fake)
    monkeypatch.setattr(llm_eval.sys, "stderr", fake)
    monkeypatch.setattr(llm_eval.sys, "argv", ["llm_eval"])
    assert main() == EXIT_STATUS["bad_usage"]
    assert json.loads(stream.getvalue())["outcome"] == "bad_usage"


def test_every_status_is_distinct_and_passes_model_checks_on():
    statuses = list(EXIT_STATUS.values())
    assert len(set(statuses)) == len(statuses)
    assert [kind for kind, status in EXIT_STATUS.items() if status == 0] == ["match"]
    assert not {1, 2} & set(statuses)
    for kind, status in model_check.EXIT_STATUS.items():
        assert EXIT_STATUS[kind] == status
    for kind in EXIT_STATUS:
        assert f"``{kind}``" in llm_eval.__doc__ or kind in model_check.EXIT_STATUS


def test_the_module_runs_as_a_command(tmp_path):
    done = subprocess.run(
        [sys.executable, "-m", "hilclaw.llm_eval"],
        capture_output=True,
        check=False,
        cwd=Path(llm_eval.__file__).parent.parent,
        timeout=60,
    )
    assert done.returncode == EXIT_STATUS["bad_usage"]
    assert json.loads(done.stdout)["outcome"] == "bad_usage"


def test_the_whole_command_with_real_clang(monkeypatch, stage, real_sources_of_runs):
    monkeypatch.setattr(
        local_run,
        "run",
        graph_container_tests.real_client(shutil.which("clang")),
    )
    told = stage.run(repetitions=1)
    assert told["outcome"] in llm_eval_record.VERDICTS, told
    line = told["line"]
    assert stage.record().lines == (line,)
    assert stage.commits() == 2
    assert len(line["pass_ns"]) == 1 and len(line["pass_ns"][0]) == N
    assert all(value >= 1 for value in line["pass_ns"][0])
    assert line["run_memory_bytes"][0] > 0


@pytest.fixture
def real_sources_of_runs(stage):
    if os.name != "posix":
        pytest.skip("the graph program needs a POSIX system")
    if shutil.which("clang") is None:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            pytest.fail("clang is not on PATH of the CI runner")
        pytest.skip("clang is not on PATH")
    for kind in forward.KINDS:
        run = f"synthetic-{kind}"
        output = layout.attempt_artefact(stage.root, run, 0, 1, 1, "output")
        text = forward.PRELUDE + forward.KERNEL_SOURCES[kind]
        (output / f"{kind}.c").write_text(text, encoding="ascii", newline="\n")


def test_an_instance_gone_before_the_keys_are_read_is_run_binding(stage, monkeypatch):
    real = model_run_binding.binding_from_runs
    run = stage.members["runs"]["qkv"]

    def binding(*arguments, **options):
        found = real(*arguments, **options)
        os.remove(layout.run_file(stage.root, run, "instance.json"))
        return found

    monkeypatch.setattr(model_run_binding, "binding_from_runs", binding)
    told = stage.run()
    assert_early(stage, told, "run_binding")
    assert told["reason"] == model_run_binding.RUN_MISSING
    assert told["run_id"] == run
