import datetime
import hashlib
import json
import re
import subprocess

import pytest

from hilclaw import key_records, keys, layout, llm_eval_record, run_commit
from hilclaw.llm_eval_record import (
    CommitNotMadeError,
    CorruptRecordError,
    DuplicateEvalIdError,
    InvalidLineError,
    KeyMismatchError,
    NoRepositoryError,
    Record,
    Refused,
    UnsupportedVersionError,
    WriteRefusedError,
    append,
    build_line,
    model_identity,
    read,
    validate,
)
from hilclaw.model_forward_run import CALL_SITES

IDENTITY = {
    "GIT_AUTHOR_NAME": "Test Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Test Committer",
    "GIT_COMMITTER_EMAIL": "committer@example.invalid",
}
LOCATING = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_CONFIG",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT",
    "EMAIL",
)
HW = {
    "schema_version": 1,
    "accelerator": "cpu_standin",
    "revision": "rev 1",
    "toolchain": {"cc": "clang 18"},
    "host": {"cpu": "x86_64", "os": "linux"},
    "hw_source": "external",
}
HW_KEY = keys.hw_profile_key(HW).name
OTHER_HW = {**HW, "revision": "rev 2"}
OTHER_KEY = keys.hw_profile_key(OTHER_HW).name
RECORD = f"db/{HW_KEY}/llm_eval.ndjson"
STORED = f"db/{HW_KEY}/hw_profile.json"
SHA = "ab" * 32
COMMIT = "c" * 40
START = datetime.datetime(2026, 12, 7, 1, 2, 3, 456, tzinfo=datetime.UTC)
BINDING = {
    site: {"run_id": "run-a", "round": 1, "candidate": 1, "attempt": 2}
    for site in CALL_SITES
}
TOOLCHAIN = {
    "compiler": "clang version 18.1.3",
    "image": "hilclaw-standin:1",
    "flags": ["-O2"],
    "program_flags": ["-O2", "-DHILCLAW_MODEL_BF16"],
    "program_trailing_flags": ["-lm"],
}


def arguments(**changes):
    values = {
        "eval_id": "20261207t010203z-0123456789abcdef",
        "started_at": START,
        "source_commit": COMMIT,
        "hw_profile_key": HW_KEY,
        "model": {
            "config_sha256": SHA,
            "tokenizer_sha256": "cd" * 32,
            "weights_sha256": "ef" * 32,
        },
        "binding": BINDING,
        "toolchain": TOOLCHAIN,
        "graph_sha256": "12" * 32,
        "prompt_token_ids": [128000, 9906, 11, 1917],
        "rtol": 0.01,
        "atol": 0,
        "verdict": "match",
        "resolutions_ns": [1, 1, 40],
        "pass_ns": [[100, 10, 20], [300, 30, 30], [200, 5, 7]],
        "run_memory_bytes": [4096, None, 8192],
    }
    values.update(changes)
    return values


def line(**changes):
    return build_line(**arguments(**changes))


def single(**changes):
    return line(resolutions_ns=[5], pass_ns=[[250]], run_memory_bytes=[None], **changes)


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch, tmp_path_factory):
    config = tmp_path_factory.mktemp("git-config") / "global"
    config.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in LOCATING:
        monkeypatch.delenv(name, raising=False)
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)


def git(root, *args):
    done = subprocess.run(
        ["git", "-C", str(root), *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=True,
    )
    return done.stdout


def head(root):
    done = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", "-q", "HEAD"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
    )
    return done.stdout.strip().decode() if done.returncode == 0 else None


def changed(root, revision="HEAD"):
    out = git(root, "diff-tree", "--root", "-r", "-z", "--name-only", revision)
    return {path.decode() for path in out.split(b"\0")[1:] if path}


def status(root):
    return git(root, "status", "--porcelain", "-uall").decode()


@pytest.fixture
def root(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    git(data, "init", "-q", "-b", "main")
    (data / "README").write_text("data\n", encoding="utf-8")
    git(data, "add", "README")
    git(data, "commit", "-q", "-m", "start")
    return data


def encoded(value):
    return json.dumps(value, separators=(",", ":")).encode("ascii") + b"\n"


def put(root, content, key=HW_KEY):
    path = layout.llm_eval_file(root, key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


# build_line and the summaries


def test_build_line_with_decode_passes_derives_every_summary():
    built = line()
    assert list(built) == [
        "schema_version",
        "eval_id",
        "started_at",
        "source_commit",
        "hw_profile_key",
        "model",
        "binding",
        "toolchain",
        "program",
        "graph_sha256",
        "dtype",
        "batch_size",
        "concurrent_requests",
        "prompt_length",
        "prompt_token_ids",
        "rtol",
        "atol",
        "generation_length",
        "repetitions",
        "verdict",
        "resolution_ns",
        "pass_ns",
        "run_memory_bytes",
        "time_to_first_token_ns",
        "decode_time_per_token_ns",
        "prefill_tokens_per_s",
        "decode_tokens_per_s",
        "peak_memory_bytes",
    ]
    assert built["schema_version"] == 1
    assert built["started_at"] == "2026-12-07T01:02:03Z"
    assert built["program"] == "graph" and built["dtype"] == "bf16"
    assert built["batch_size"] == built["concurrent_requests"] == 1
    assert built["prompt_length"] == 4
    assert built["generation_length"] == 3 and built["repetitions"] == 3
    assert built["resolution_ns"] == 40
    assert built["time_to_first_token_ns"] == 200
    assert built["decode_time_per_token_ns"] == 15.0
    assert built["prefill_tokens_per_s"] == 4 * 10**9 / 200
    assert built["decode_tokens_per_s"] == 10**9 / 15
    assert built["peak_memory_bytes"] == 8192
    validate(json.loads(json.dumps(built)))


def test_build_line_with_one_generated_token_has_no_decode_members():
    built = single()
    assert built["generation_length"] == 1 and built["repetitions"] == 1
    assert "decode_time_per_token_ns" not in built
    assert "decode_tokens_per_s" not in built
    assert built["time_to_first_token_ns"] == 250
    assert built["prefill_tokens_per_s"] == 4 * 10**9 / 250
    assert built["peak_memory_bytes"] is None


def test_build_line_keeps_an_exact_non_integer_decode_time():
    built = line(pass_ns=[[7, 1, 2]], resolutions_ns=[1], run_memory_bytes=[1])
    assert built["decode_time_per_token_ns"] == 1.5
    assert built["decode_tokens_per_s"] == 10**9 / 1.5


def test_build_line_derives_the_decode_rate_from_the_exact_median():
    built = line(pass_ns=[[9, 1, 1, 1]], resolutions_ns=[0], run_memory_bytes=[3])
    assert built["decode_time_per_token_ns"] == 1.0
    built = line(pass_ns=[[9, 1, 1, 2]], resolutions_ns=[0], run_memory_bytes=[3])
    assert built["decode_time_per_token_ns"] == 4 / 3
    assert built["decode_tokens_per_s"] == 3 * 10**9 / 4


def test_build_line_takes_tuples_and_drops_an_absent_source_commit():
    built = line(
        source_commit=None,
        prompt_token_ids=(1, 2),
        pass_ns=((4, 2),),
        resolutions_ns=(3,),
        run_memory_bytes=(None,),
        toolchain={**TOOLCHAIN, "flags": ("-O3",)},
    )
    assert "source_commit" not in built
    assert built["prompt_token_ids"] == [1, 2]
    assert built["pass_ns"] == [[4, 2]]
    assert built["toolchain"]["flags"] == ["-O3"]
    validate(built)


@pytest.mark.parametrize(
    ("change", "place"),
    [
        ({"started_at": START.replace(tzinfo=None)}, "started_at"),
        (
            {
                "started_at": START.astimezone(
                    datetime.timezone(datetime.timedelta(hours=9))
                )
            },
            "started_at",
        ),
        ({"started_at": "2026-12-07T01:02:03Z"}, "started_at"),
        ({"pass_ns": []}, "pass_ns"),
        ({"pass_ns": [1, 2, 3]}, "pass_ns"),
        ({"pass_ns": None}, "pass_ns"),
        ({"resolutions_ns": [1, 1]}, "resolutions_ns"),
        ({"resolutions_ns": [1, -1, 1]}, "resolutions_ns[]"),
        ({"resolutions_ns": 4}, "resolutions_ns"),
        ({"prompt_token_ids": 4}, "prompt_token_ids"),
        ({"prompt_token_ids": []}, "prompt_length"),
        ({"pass_ns": [[1, 2], [3, 4]], "resolutions_ns": [1, 1]}, "repetitions"),
        ({"pass_ns": [[1, 2], [3, 4, 5], [6, 7]]}, "pass_ns[1]"),
        ({"pass_ns": [[0, 2], [3, 4], [6, 7]]}, "pass_ns[0][]"),
        ({"run_memory_bytes": [1, 2]}, "run_memory_bytes"),
        ({"run_memory_bytes": [1, 0, 2]}, "run_memory_bytes[]"),
        ({"verdict": "bad_report"}, "verdict"),
        ({"rtol": -0.5}, "rtol"),
        ({"atol": float("nan")}, "atol"),
        ({"binding": {**BINDING, "extra": BINDING["qkv"]}}, "binding"),
        ({"model": "llama-3.2-1b"}, "model"),
    ],
)
def test_build_line_refuses_raw_values_that_break_a_rule(change, place):
    with pytest.raises(InvalidLineError, match=f"^{re.escape(place)}:"):
        line(**change)


# validate


def mutated(base, **changes):
    result = json.loads(json.dumps(base))
    for name, value in changes.items():
        if value is ...:
            del result[name]
        else:
            result[name] = value
    return result


def test_validate_accepts_both_built_forms():
    validate(line())
    validate(single())
    validate(mutated(line(), source_commit=...))


def test_validate_refuses_what_is_no_object():
    with pytest.raises(InvalidLineError, match="^line: must be an object"):
        validate([line()])


@pytest.mark.parametrize("version", [2, 0, -1])
def test_validate_refuses_another_version_before_anything_else(version):
    with pytest.raises(UnsupportedVersionError, match="is not supported"):
        validate({"schema_version": version, "junk": 1})


@pytest.mark.parametrize("version", ["1", 1.0, True, None])
def test_validate_refuses_a_version_that_is_no_int(version):
    with pytest.raises(InvalidLineError, match="^schema_version: must be an int"):
        validate(mutated(line(), schema_version=version))


def test_validate_refuses_a_line_without_a_version():
    with pytest.raises(InvalidLineError, match="lacks the member schema_version"):
        validate(mutated(line(), schema_version=...))


def test_validate_refuses_an_unknown_member():
    with pytest.raises(InvalidLineError, match=r"unknown members \['unit'\]"):
        validate(mutated(line(), unit="ns"))


@pytest.mark.parametrize(
    "name",
    [n for n in line() if n not in ("schema_version", "source_commit")],
)
def test_validate_refuses_a_missing_member(name):
    with pytest.raises(InvalidLineError):
        validate(mutated(line(), **{name: ...}))


def test_validate_refuses_decode_members_with_one_generated_token():
    with pytest.raises(InvalidLineError, match="decode_time_per_token_ns: is absent"):
        validate(mutated(single(), decode_time_per_token_ns=1.0))


def test_validate_refuses_a_missing_decode_member_with_decode_passes():
    with pytest.raises(InvalidLineError, match="decode_tokens_per_s: is required"):
        validate(mutated(line(), decode_tokens_per_s=...))


BAD_RAW = [
    ("eval_id", "Not-A-Run", "eval_id"),
    ("eval_id", 7, "eval_id"),
    ("started_at", "2026-02-30T00:00:00Z", "started_at"),
    ("started_at", "2026-12-07 01:02:03Z", "started_at"),
    ("started_at", 0, "started_at"),
    ("source_commit", "C" * 40, "source_commit"),
    ("source_commit", "c" * 64, "source_commit"),
    ("hw_profile_key", "Cpu-0123", "hw_profile_key"),
    ("model", {"config_sha256": SHA, "tokenizer_sha256": SHA}, "model"),
    (
        "model",
        {"config_sha256": SHA, "tokenizer_sha256": SHA, "weights_sha256": "x"},
        "model.weights_sha256",
    ),
    ("binding", {k: v for k, v in BINDING.items() if k != "sdpa"}, "binding"),
    ("binding", {**BINDING, "sdpa": {**BINDING["sdpa"], "kernel": 1}}, "binding.sdpa"),
    (
        "binding",
        {**BINDING, "sdpa": {**BINDING["sdpa"], "run_id": "-x"}},
        "binding.sdpa.run_id",
    ),
    (
        "binding",
        {**BINDING, "sdpa": {**BINDING["sdpa"], "round": -1}},
        "binding.sdpa.round",
    ),
    (
        "binding",
        {**BINDING, "sdpa": {**BINDING["sdpa"], "candidate": 0}},
        "binding.sdpa.candidate",
    ),
    (
        "binding",
        {**BINDING, "sdpa": {**BINDING["sdpa"], "attempt": True}},
        "binding.sdpa.attempt",
    ),
    ("binding", {**BINDING, "sdpa": [1]}, "binding.sdpa"),
    ("toolchain", {**TOOLCHAIN, "compiler": ""}, "toolchain.compiler"),
    ("toolchain", {**TOOLCHAIN, "image": None}, "toolchain.image"),
    ("toolchain", {**TOOLCHAIN, "flags": "-O2"}, "toolchain.flags"),
    (
        "toolchain",
        {**TOOLCHAIN, "program_flags": ["-O2", 3]},
        "toolchain.program_flags",
    ),
    ("toolchain", {k: v for k, v in TOOLCHAIN.items() if k != "image"}, "toolchain"),
    ("program", "forward", "program"),
    ("program", ["graph"], "program"),
    ("graph_sha256", "AB" * 32, "graph_sha256"),
    ("dtype", "fp16", "dtype"),
    ("batch_size", 2, "batch_size"),
    ("concurrent_requests", 0, "concurrent_requests"),
    ("batch_size", True, "batch_size"),
    ("prompt_length", 5, "prompt_token_ids"),
    ("prompt_length", 0, "prompt_length"),
    ("prompt_token_ids", [1, 2, 3, -4], "prompt_token_ids[]"),
    ("prompt_token_ids", [1, 2, 3, 2**53], "prompt_token_ids[]"),
    ("rtol", -1e-3, "rtol"),
    ("rtol", True, "rtol"),
    ("rtol", 10**400, "rtol"),
    ("atol", "0", "atol"),
    ("generation_length", 2, "pass_ns[0]"),
    ("generation_length", 0, "generation_length"),
    ("repetitions", 2, "repetitions"),
    ("repetitions", 1, "pass_ns"),
    ("verdict", "MATCH", "verdict"),
    ("verdict", ["match"], "verdict"),
    ("resolution_ns", -1, "resolution_ns"),
    ("resolution_ns", 1.0, "resolution_ns"),
    ("pass_ns", [[100, 10, 20], [300, 30, 30]], "pass_ns"),
    ("pass_ns", [[100, 10, 20], [300, 0, 30], [200, 5, 7]], "pass_ns[1][]"),
    ("pass_ns", [[100, 10, 20.0], [300, 30, 30], [200, 5, 7]], "pass_ns[0][]"),
    ("pass_ns", [[100, 10], [300, 30], [200, 5]], "pass_ns[0]"),
    ("run_memory_bytes", [4096, None], "run_memory_bytes"),
    ("run_memory_bytes", [4096, 0, 8192], "run_memory_bytes[]"),
    ("run_memory_bytes", [4096, 1.5, 8192], "run_memory_bytes[]"),
    ("run_memory_bytes", "none", "run_memory_bytes"),
]


@pytest.mark.parametrize(("name", "value", "place"), BAD_RAW)
def test_validate_refuses_a_raw_member_of_the_wrong_type_or_range(name, value, place):
    with pytest.raises(InvalidLineError, match=f"^{re.escape(place)}:"):
        validate(mutated(line(), **{name: value}))


BAD_SUMMARY = [
    ("time_to_first_token_ns", 201),
    ("time_to_first_token_ns", 200.0),
    ("time_to_first_token_ns", None),
    ("decode_time_per_token_ns", 15.000000000000002),
    ("decode_time_per_token_ns", "15"),
    ("decode_time_per_token_ns", True),
    ("prefill_tokens_per_s", 20000001.0),
    ("decode_tokens_per_s", 66666666.0),
    ("decode_tokens_per_s", None),
    ("peak_memory_bytes", 4096),
    ("peak_memory_bytes", None),
    ("peak_memory_bytes", 8192.0),
]


@pytest.mark.parametrize(("name", "value"), BAD_SUMMARY)
def test_validate_refuses_a_summary_that_disagrees_with_the_raw_members(name, value):
    with pytest.raises(InvalidLineError, match=f"^{name}:"):
        validate(mutated(line(), **{name: value}))


def test_validate_accepts_an_integral_rate_written_as_an_int():
    built = line(
        prompt_token_ids=[1, 2],
        pass_ns=[[1000]],
        resolutions_ns=[1],
        run_memory_bytes=[None],
    )
    built["prefill_tokens_per_s"] = 2 * 10**6
    validate(built)


def test_validate_checks_the_peak_of_all_null_and_of_mixed_entries():
    every_null = mutated(
        line(), run_memory_bytes=[None, None, None], peak_memory_bytes=None
    )
    validate(every_null)
    with pytest.raises(InvalidLineError, match="^peak_memory_bytes:"):
        validate(mutated(every_null, peak_memory_bytes=1))
    mixed = mutated(line(), run_memory_bytes=[None, 9, None], peak_memory_bytes=9)
    validate(mixed)
    with pytest.raises(InvalidLineError, match="^peak_memory_bytes:"):
        validate(mutated(mixed, peak_memory_bytes=None))


def test_validate_shows_a_value_too_long_to_print():
    with pytest.raises(InvalidLineError, match="too long to show"):
        validate(mutated(line(), resolution_ns=10**5000))


# read


def test_read_of_a_missing_and_of_an_empty_file_gives_no_line(tmp_path):
    assert read(tmp_path, HW_KEY) == Record((), (), 0)
    put(tmp_path, b"")
    assert read(tmp_path, HW_KEY) == Record((), (), 0)


def test_read_returns_the_lines_and_reports_a_torn_tail(tmp_path):
    first, second = line(eval_id="e1"), single(eval_id="e2")
    put(tmp_path, encoded(first) + encoded(second) + b'{"schema_ver')
    record = read(tmp_path, HW_KEY)
    assert record.lines == (first, second)
    assert record.refused == ()
    assert record.torn_tail == len(b'{"schema_ver')


def test_read_accepts_any_json_text_of_the_shape(tmp_path):
    put(tmp_path, json.dumps(line(), indent=None).encode() + b" \r\n")
    assert read(tmp_path, HW_KEY).lines == (line(),)


def test_read_reports_every_refused_line_and_keeps_the_valid_ones(tmp_path):
    good = line(eval_id="e1")
    other_version = {**good, "schema_version": 2}
    other_key = line(eval_id="e9", hw_profile_key=OTHER_KEY)
    content = b"".join(
        [
            encoded(good),
            b"\xff\xfe\n",
            b"not json\n",
            b"[1, 2]\n",
            b'{"a": 1, "a": 2}\n',
            encoded(good).replace(b'"atol":0', b'"atol":NaN'),
            encoded(other_version),
            encoded({**good, "eval_id": "e2", "time_to_first_token_ns": 1}),
            encoded(other_key),
            encoded(good),
            b"\n",
            encoded(line(eval_id="e3")),
        ]
    )
    put(tmp_path, content)
    record = read(tmp_path, HW_KEY)
    assert [x["eval_id"] for x in record.lines] == ["e1", "e3"]
    assert [r.line for r in record.refused] == list(range(2, 12))
    assert all(type(r) is Refused and r.reason for r in record.refused)
    reasons = [r.reason for r in record.refused]
    assert "is not supported" in reasons[5]
    assert reasons[6].startswith("time_to_first_token_ns:")
    assert reasons[7].startswith("hw_profile_key:")
    assert reasons[8] == "eval_id: e1 is the eval_id of line 1"
    assert record.torn_tail == 0


def test_read_refuses_a_path_that_is_no_regular_file(tmp_path):
    layout.llm_eval_file(tmp_path, HW_KEY).mkdir(parents=True)
    with pytest.raises(CorruptRecordError, match="is not a regular file"):
        read(tmp_path, HW_KEY)


def test_read_needs_an_existing_directory_and_a_key_name(tmp_path):
    with pytest.raises(FileNotFoundError):
        read(tmp_path / "missing", HW_KEY)
    (tmp_path / "file").write_bytes(b"")
    with pytest.raises(NotADirectoryError):
        read(tmp_path / "file", HW_KEY)
    with pytest.raises(layout.InvalidPathValueError):
        read(tmp_path, "../x")


# append


def test_append_creates_the_key_directory_and_commits_exactly_two_paths(root):
    before = head(root)
    built = line()
    made = append(root, HW, built)
    assert made == head(root) and made != before
    assert git(root, "rev-parse", "HEAD~1").decode().strip() == before
    assert changed(root) == {RECORD, STORED}
    message = git(root, "log", "-1", "--format=%s").decode().strip()
    assert message == f"Record the LLM evaluation {built['eval_id']} (llm_eval)"
    assert git(root, "cat-file", "blob", f"HEAD:{RECORD}") == encoded(built)
    assert key_records.load_hw_profile(root, HW_KEY) == HW
    assert read(root, HW_KEY).lines == (built,)
    assert status(root) == ""


def test_a_second_append_commits_the_line_file_only(root):
    append(root, HW, line(eval_id="e1"))
    second = single(eval_id="e2")
    append(root, HW, second)
    assert changed(root) == {RECORD}
    assert [x["eval_id"] for x in read(root, HW_KEY).lines] == ["e1", "e2"]
    assert status(root) == ""


def test_append_makes_the_first_commit_of_an_empty_repository(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    git(data, "init", "-q", "-b", "main")
    made = append(data, HW, line())
    assert git(data, "rev-list", "--count", "HEAD").decode().strip() == "1"
    assert changed(data, made) == {RECORD, STORED}
    assert status(data) == ""


def test_append_leaves_every_other_change_of_the_working_tree_and_index(root):
    (root / "README").write_text("edited\n", encoding="utf-8")
    (root / "staged").write_text("staged\n", encoding="utf-8")
    git(root, "add", "staged")
    (root / "loose").write_text("loose\n", encoding="utf-8")
    append(root, HW, line())
    assert changed(root) == {RECORD, STORED}
    assert status(root).splitlines() == [" M README", "A  staged", "?? loose"]


def test_append_does_not_commit_a_hw_profile_record_head_holds(root):
    key_records.store_hw_profile(root, HW)
    git(root, "add", STORED)
    git(root, "commit", "-q", "-m", "key")
    append(root, HW, line())
    assert changed(root) == {RECORD}


def test_append_writes_the_members_in_the_order_of_the_table(root):
    built = line()
    reordered = dict(reversed(list(built.items())))
    append(root, HW, reordered)
    assert layout.llm_eval_file(root, HW_KEY).read_bytes() == encoded(built)


def test_append_reads_converted_line_ends_as_no_divergence(root):
    git(root, "config", "core.autocrlf", "true")
    first, second = line(eval_id="e1"), line(eval_id="e2")
    append(root, HW, first)
    path = layout.llm_eval_file(root, HW_KEY)
    path.write_bytes(encoded(first).replace(b"\n", b"\r\n"))
    append(root, HW, second)
    committed = git(root, "cat-file", "blob", f"HEAD:{RECORD}")
    assert committed == encoded(first) + encoded(second)


def test_append_removes_a_torn_tail_before_its_line(root):
    first = line(eval_id="e1")
    append(root, HW, first)
    path = layout.llm_eval_file(root, HW_KEY)
    with open(path, "ab") as f:
        f.write(b'{"schema_version":1,"ev')
    second = line(eval_id="e2")
    append(root, HW, second)
    assert path.read_bytes() == encoded(first) + encoded(second)
    assert git(root, "cat-file", "blob", f"HEAD:{RECORD}") == path.read_bytes()


def test_append_refuses_a_duplicate_eval_id_and_writes_nothing(root):
    append(root, HW, line())
    path = layout.llm_eval_file(root, HW_KEY)
    content, before = path.read_bytes(), head(root)
    with pytest.raises(DuplicateEvalIdError, match="holds the eval_id"):
        append(root, HW, single())
    assert path.read_bytes() == content and head(root) == before


def test_append_refuses_a_file_with_a_refused_line(root):
    put(root, encoded(line(eval_id="e1")) + b"broken\n")
    with pytest.raises(WriteRefusedError, match="line 2 is refused"):
        append(root, HW, line(eval_id="e2"))
    assert not layout.hw_profile_record(root, HW_KEY).exists()


def test_append_refuses_a_file_that_diverged_from_head(root):
    append(root, HW, line(eval_id="e1"))
    put(root, encoded(line(eval_id="e0")))
    before = head(root)
    with pytest.raises(
        WriteRefusedError, match="do not start with the content HEAD holds"
    ):
        append(root, HW, line(eval_id="e2"))
    assert head(root) == before


def test_append_refuses_a_file_head_holds_and_the_working_tree_lacks(root):
    append(root, HW, line(eval_id="e1"))
    layout.llm_eval_file(root, HW_KEY).unlink()
    with pytest.raises(WriteRefusedError, match="do not start with"):
        append(root, HW, line(eval_id="e2"))


def test_append_refuses_a_committed_torn_tail(root):
    put(root, encoded(line(eval_id="e1")) + b'{"torn')
    git(root, "add", RECORD)
    git(root, "commit", "-q", "-m", "torn")
    with pytest.raises(WriteRefusedError, match="ends in a torn tail"):
        append(root, HW, line(eval_id="e2"))


def test_append_refuses_a_committed_path_that_is_no_file(root):
    put(root, b"", key=HW_KEY)
    path = layout.llm_eval_file(root, HW_KEY)
    path.unlink()
    path.mkdir()
    (path / "inside").write_bytes(b"x\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "directory")
    (path / "inside").unlink()
    path.rmdir()
    with pytest.raises(WriteRefusedError, match="in HEAD: is not a regular file"):
        append(root, HW, line())


def test_append_refuses_a_working_path_that_is_no_regular_file(root):
    layout.llm_eval_file(root, HW_KEY).mkdir(parents=True)
    with pytest.raises(WriteRefusedError, match="is not a regular file"):
        append(root, HW, line())


def test_append_takes_in_lines_an_earlier_failed_commit_left(root, monkeypatch, capsys):
    first, second = line(eval_id="e1"), line(eval_id="e2")
    before = head(root)
    monkeypatch.setenv("GIT_AUTHOR_NAME", "")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(root / "none"))
    with pytest.raises(CommitNotMadeError, match="git commit-tree"):
        append(root, HW, first)
    assert head(root) == before
    path = layout.llm_eval_file(root, HW_KEY)
    assert path.read_bytes() == encoded(first)
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    append(root, HW, second)
    assert changed(root) == {RECORD, STORED}
    assert git(root, "cat-file", "blob", f"HEAD:{RECORD}") == encoded(first) + encoded(
        second
    )
    assert capsys.readouterr().err == ""


def test_append_refuses_a_moved_head_with_commit_not_made(root, monkeypatch):
    real = llm_eval_record._git

    def moving(data_root, *args, **kwargs):
        if args[0] == "update-ref":
            (root / "other").write_text("x\n", encoding="utf-8")
            git(root, "add", "other")
            git(root, "commit", "-q", "-m", "moved")
        return real(data_root, *args, **kwargs)

    monkeypatch.setattr(llm_eval_record, "_git", moving)
    with pytest.raises(CommitNotMadeError, match="git update-ref"):
        append(root, HW, line())
    assert git(root, "log", "-1", "--format=%s").decode().strip() == "moved"


def test_append_reports_an_index_it_could_not_update(root, capsys):
    lock = root / ".git" / "index.lock"
    lock.write_bytes(b"")
    made = append(root, HW, line())
    lock.unlink()
    assert head(root) == made
    assert capsys.readouterr().err == llm_eval_record.INDEX_NOT_UPDATED + "\n"


def test_append_reports_an_index_when_git_is_gone_after_the_commit(
    root, monkeypatch, capsys
):
    real = llm_eval_record._git

    def gone(data_root, *args, **kwargs):
        if args[0] == "reset":
            raise run_commit.GitNotRunError("gone")
        return real(data_root, *args, **kwargs)

    monkeypatch.setattr(llm_eval_record, "_git", gone)
    assert append(root, HW, line()) == head(root)
    assert capsys.readouterr().err == llm_eval_record.INDEX_NOT_UPDATED + "\n"


def test_append_needs_the_top_directory_of_a_working_tree(root, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(NoRepositoryError, match="not the top directory"):
        append(plain, HW, line())
    (root / "sub").mkdir()
    with pytest.raises(NoRepositoryError):
        append(root / "sub", HW, line())
    assert not (root / "sub" / "db").exists()


def test_append_when_git_cannot_be_run(root, monkeypatch):
    monkeypatch.setattr(run_commit, "GIT", str(root / "no-such-git"))
    with pytest.raises(NoRepositoryError, match="git could not be run"):
        append(root, HW, line())
    assert not (root / "db").exists()


def test_append_when_git_is_gone_at_the_commit(root, monkeypatch):
    real = llm_eval_record._git

    def gone(data_root, *args, **kwargs):
        if args[0] == "read-tree":
            raise run_commit.GitNotRunError("gone")
        return real(data_root, *args, **kwargs)

    monkeypatch.setattr(llm_eval_record, "_git", gone)
    with pytest.raises(CommitNotMadeError, match="gone"):
        append(root, HW, line())


def test_append_refuses_a_head_that_names_no_commit(root):
    tree = git(root, "rev-parse", "HEAD^{tree}").decode().strip()
    (root / ".git" / "HEAD").write_text(tree + "\n", encoding="ascii")
    with pytest.raises(WriteRefusedError, match="HEAD: names no commit"):
        append(root, HW, line())


def test_append_refuses_a_head_that_is_no_ref_and_no_commit(root, monkeypatch):
    real = llm_eval_record._git

    def broken(data_root, *args, **kwargs):
        done = real(data_root, *args, **kwargs)
        if args[:3] in (
            ("rev-parse", "--verify", "-q"),
            ("symbolic-ref", "-q", "HEAD"),
        ):
            return subprocess.CompletedProcess(done.args, 1, b"", b"")
        return done

    monkeypatch.setattr(llm_eval_record, "_git", broken)
    with pytest.raises(WriteRefusedError, match="no unborn branch"):
        append(root, HW, line())


def test_append_refuses_a_failing_listing_of_head(root, monkeypatch):
    real = llm_eval_record._git

    def failing(data_root, *args, **kwargs):
        if args[0] == "ls-tree":
            return subprocess.CompletedProcess(args, 128, b"", b"fatal: no")
        return real(data_root, *args, **kwargs)

    monkeypatch.setattr(llm_eval_record, "_git", failing)
    with pytest.raises(WriteRefusedError, match="git failed with status 128"):
        append(root, HW, line())


def test_append_checks_the_line_and_the_key_before_the_repository(tmp_path):
    with pytest.raises(InvalidLineError):
        append(tmp_path, HW, {"schema_version": 1})
    with pytest.raises(KeyMismatchError, match="derives"):
        append(tmp_path, OTHER_HW, line())
    with pytest.raises(keys.InvalidRecordError):
        append(tmp_path, {**HW, "hw_source": "nowhere"}, line())
    with pytest.raises(FileNotFoundError):
        append(tmp_path / "missing", HW, line())


def test_append_passes_a_key_collision_through_and_appends_nothing(root):
    stored = layout.hw_profile_record(root, HW_KEY)
    stored.parent.mkdir(parents=True)
    stored.write_text(json.dumps(OTHER_HW), encoding="utf-8")
    with pytest.raises(key_records.KeyCollisionError):
        append(root, HW, line())
    assert not layout.llm_eval_file(root, HW_KEY).exists()


# model_identity


def sha(content):
    return hashlib.sha256(content).hexdigest()


def test_model_identity_of_one_weights_file(tmp_path):
    (tmp_path / "config.json").write_bytes(b"{}")
    (tmp_path / "tokenizer.json").write_bytes(b"tok")
    (tmp_path / "model.safetensors").write_bytes(b"weights")
    (tmp_path / "tokenizer_config.json").write_bytes(b"ignored")
    assert model_identity(tmp_path) == {
        "config_sha256": sha(b"{}"),
        "tokenizer_sha256": sha(b"tok"),
        "weights_sha256": sha(b"weights"),
    }


def test_model_identity_concatenates_the_shards_in_name_order(tmp_path):
    (tmp_path / "config.json").write_bytes(b"c")
    (tmp_path / "tokenizer.json").write_bytes(b"t")
    (tmp_path / "model-00002-of-00002.safetensors").write_bytes(b"second")
    (tmp_path / "model-00001-of-00002.safetensors").write_bytes(b"first")
    (tmp_path / "model.safetensors.index.json").write_bytes(b"index")
    (tmp_path / "dir.safetensors").mkdir()
    identity = model_identity(str(tmp_path))
    assert identity["weights_sha256"] == sha(b"firstsecond")


def test_model_identity_refuses_a_directory_without_weights(tmp_path):
    (tmp_path / "config.json").write_bytes(b"c")
    (tmp_path / "tokenizer.json").write_bytes(b"t")
    with pytest.raises(FileNotFoundError, match="no .safetensors file"):
        model_identity(tmp_path)


def test_model_identity_passes_a_missing_file_through(tmp_path):
    (tmp_path / "model.safetensors").write_bytes(b"w")
    (tmp_path / "config.json").write_bytes(b"c")
    with pytest.raises(FileNotFoundError):
        model_identity(tmp_path)
    with pytest.raises(FileNotFoundError):
        model_identity(tmp_path / "missing")
