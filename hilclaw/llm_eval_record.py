"""The LLM evaluation record ``db/<hw_profile_key>/llm_eval.ndjson`` (ADR-0209).

``ARCHITECTURE/decisions/ADR-0209-od33-llm-evaluation-record.md`` records the
owner's answers HQ-0102 and HQ-0103 and the writing rules of the record whose
members are the table of ADR-0206 decision 6.4; a decision cited by its number
alone is one of ADR-0209. The file holds one JSON line per evaluation that
reached figures (``verdict`` ``match`` or ``no_match``). This module is:

- :func:`validate`, the validator of one parsed line (decision 2): strict on
  ``schema_version``, the member set, every type and range, and the summaries,
  which it recomputes from ``pass_ns``, ``run_memory_bytes``, S and G;
- :func:`read`, the reader of a file: every complete line is either returned
  or reported in ``refused`` with its line number and the reason, and a torn
  tail is reported by its length (decision 2);
- :func:`build_line`, the builder of a line from the raw values of the timed
  runs; the summaries are computed here and never taken from the caller
  (decision 3);
- :func:`append`, the writer: one line appended to the file and kept as one
  commit of the data repository (decision 3);
- :func:`model_identity`, the model identity of ADR-0206 decision 6.3 (a)
  (decision 4).

Conventions of this module, which the records do not fix: a line is written
as compact JSON in ASCII with the members in the order of the table; a reader
accepts any JSON text of the shape. Values are exactly ``dict``, ``list``,
``str``, ``int``, ``float``, ``bool`` and ``None``, as :func:`json.loads`
returns them; a ``bool`` is no number.

What this module does not do: it is no command and no tool, has no registry
entry, starts no evaluation, build, container or ``claude``; it reads no run;
it keeps no index of ``db/``; it takes no lock (C-2, OD-17); it never pushes.
"""

import contextlib
import datetime
import hashlib
import json
import math
import os
import re
import stat
import sys
import tempfile
from collections.abc import Mapping
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

from hilclaw import json_text, key_records, keys, layout, model_forward_run
from hilclaw.events import _drop_tail
from hilclaw.run_commit import GitNotRunError, _git, _ok

SCHEMA_VERSION = 1
#: The values of ``verdict``: only an evaluation that reached figures leaves a line.
VERDICTS = ("match", "no_match")
#: The line written to standard error when the commit stands over an index that was not updated.
INDEX_NOT_UPDATED = "llm_eval: the commit was made and the index was not updated"

_MAX = keys.MAX_INTEGER
_NS = 10**9
_CHUNK = 1 << 20
_HEX64 = re.compile("[0-9a-f]{64}")
_HEX40 = re.compile("[0-9a-f]{40}")
_TIME = re.compile("([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z")
_MODEL = ("config_sha256", "tokenizer_sha256", "weights_sha256")
_ENTRY = ("run_id", "round", "candidate", "attempt")
_TOOLCHAIN = ("compiler", "image", "flags", "program_flags", "program_trailing_flags")
_RAW = (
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
)
_SUMMARIES = (
    "time_to_first_token_ns",
    "decode_time_per_token_ns",
    "prefill_tokens_per_s",
    "decode_tokens_per_s",
    "peak_memory_bytes",
)
_DECODE = ("decode_time_per_token_ns", "decode_tokens_per_s")
_OPTIONAL = ("source_commit",)


class InvalidLineError(ValueError):
    """A line, or a value it is built from, breaks a rule of ADR-0206 decision 6.4 or ADR-0209 decision 2."""


class UnsupportedVersionError(InvalidLineError):
    """A line's ``schema_version`` is an integer other than :data:`SCHEMA_VERSION`."""


class CorruptRecordError(Exception):
    """The record's path is there and is no regular file; nothing of it is read."""


class KeyMismatchError(ValueError):
    """The hw_profile record given to :func:`append` derives another key than the line's ``hw_profile_key``."""


class WriteRefusedError(Exception):
    """The record or ``HEAD`` is in a state :func:`append` does not write over; nothing was written."""


class DuplicateEvalIdError(WriteRefusedError):
    """The file already holds a line with the ``eval_id`` of the line to append."""


class NoRepositoryError(Exception):
    """The data root is not the top directory of a git working tree, or ``git`` cannot be run."""


class CommitNotMadeError(Exception):
    """``git`` did not make the commit; the line is appended and stays in the working tree, ``HEAD`` is as it was."""


class Refused(NamedTuple):
    """A complete line :func:`read` refused: its number in the file (from 1) and the reason."""

    line: int
    reason: str


class Record(NamedTuple):
    """Result of :func:`read`: the valid lines in file order, the refused lines and the torn tail's length."""

    lines: tuple
    refused: tuple
    torn_tail: int


def validate(line):
    """Check ``line``, one parsed line, against ADR-0209 decision 2; return ``None``.

    The version comes first: a missing ``schema_version`` or one that is no
    ``int`` raises :class:`InvalidLineError`, an ``int`` other than
    :data:`SCHEMA_VERSION` raises :class:`UnsupportedVersionError` before any
    other member is looked at. Then the member set (the table of ADR-0206
    decision 6.4; ``source_commit`` optional; the two decode summaries present
    exactly when ``generation_length`` is at least 2), the type and range of
    every member, the agreement of ``prompt_length``, ``generation_length``
    and ``repetitions`` with the arrays, and last the summaries, each equal to
    the value :func:`build_line` derives from the raw members. Raises
    :class:`InvalidLineError` for the first rule found broken.
    """
    if type(line) is not dict:
        _fail("line", "an object", line)
    _check_version(line)
    unknown = sorted(set(line) - {*_RAW, *_SUMMARIES})
    if unknown:
        raise InvalidLineError(f"line: has unknown members {unknown}")
    missing = [
        name
        for name in (*_RAW, *_SUMMARIES)
        if name not in line and name not in (*_OPTIONAL, *_DECODE)
    ]
    if missing:
        raise InvalidLineError(f"line: lacks the members {missing}")
    _check_raw(line)
    decode = line["generation_length"] >= 2
    for name in _DECODE:
        if (name in line) != decode:
            state = "required" if decode else "absent"
            raise InvalidLineError(
                f"{name}: is {state} when generation_length is {line['generation_length']}"
            )
    expected = _summaries(line)
    for name in _SUMMARIES:
        if name in expected:
            _check_summary(name, line[name], expected[name])


def read(data_root, hw_profile_key):
    """Return the :class:`Record` of ``db/<hw_profile_key>/llm_eval.ndjson``.

    ``data_root`` must be an existing directory (:class:`FileNotFoundError`
    or :class:`NotADirectoryError` otherwise); ``hw_profile_key`` is checked
    by :func:`hilclaw.layout.llm_eval_file`. A missing and an empty file give
    no line. The file is split at the line feed only; the bytes after the last
    line feed are the torn tail, never a line, reported by their length and
    not changed. Every complete line is either in ``lines``, as parsed, or in
    ``refused`` with its line number and the reason: not UTF-8, not exactly
    one JSON text that is an object, a member name twice, ``NaN`` or an
    infinity, a line :func:`validate` refuses (another version included), a
    ``hw_profile_key`` other than the directory's, or an ``eval_id`` an
    earlier valid line holds. Nothing is skipped silently.

    Raises :class:`CorruptRecordError` when the path is no regular file (a
    symbolic link in its place is not followed); an :class:`OSError` of the
    reading passes through.
    """
    path = layout.llm_eval_file(data_root, hw_profile_key)
    root = _root(data_root)
    content = _content(root, path, CorruptRecordError)
    return _parse(content or b"", hw_profile_key)


def build_line(
    *,
    eval_id,
    started_at,
    source_commit,
    hw_profile_key,
    model,
    binding,
    toolchain,
    graph_sha256,
    prompt_token_ids,
    rtol,
    atol,
    verdict,
    resolutions_ns,
    pass_ns,
    run_memory_bytes,
):
    """Return the line of one evaluation that reached figures, built from raw values (ADR-0209 decision 3).

    ``eval_id`` is a ``run_id`` (``hilclaw.run_id.new()`` builds one);
    ``started_at`` a ``datetime.datetime`` whose offset from UTC is zero,
    written to the second, a fraction dropped; ``source_commit`` 40 lowercase
    hexadecimal characters, or ``None`` for a line without the member;
    ``hw_profile_key``, ``model``, ``binding``, ``toolchain``,
    ``graph_sha256``, ``rtol``, ``atol`` and ``verdict`` as the members of
    those names; ``prompt_token_ids`` the S prompt ids; ``resolutions_ns``
    the R runs' reported resolutions in ns; ``pass_ns`` the R runs' G
    intervals ``d_0 … d_(G-1)`` in ns, in run order; ``run_memory_bytes`` the
    R runs' memory figures, an ``int`` of bytes or ``None`` each. Tuples are
    taken as lists and mappings as objects.

    The builder sets ``schema_version``, ``program`` ``"graph"``, ``dtype``
    ``"bf16"``, ``batch_size`` and ``concurrent_requests`` 1, S, G, R,
    ``resolution_ns`` (the largest of ``resolutions_ns``) and every summary;
    the caller states none of them. The result passes :func:`validate`.
    Raises :class:`InvalidLineError` for the first rule found broken.
    """
    if type(started_at) is not datetime.datetime or (
        started_at.utcoffset() != datetime.timedelta(0)
    ):
        _fail(
            "started_at",
            "a datetime.datetime with an offset of zero from UTC",
            started_at,
        )
    runs = _plain(pass_ns)
    if type(runs) is not list or not runs or type(runs[0]) is not list:
        _fail("pass_ns", "a non-empty array of arrays", pass_ns)
    resolutions = _plain(resolutions_ns)
    if type(resolutions) is not list or len(resolutions) != len(runs):
        _fail(
            "resolutions_ns",
            f"an array of {len(runs)} entries, one per run",
            resolutions,
        )
    for value in resolutions:
        _integer("resolutions_ns[]", value, 0)
    tokens = _plain(prompt_token_ids)
    if type(tokens) is not list:
        _fail("prompt_token_ids", "an array", prompt_token_ids)
    line = {
        "schema_version": SCHEMA_VERSION,
        "eval_id": eval_id,
        "started_at": started_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_commit": source_commit,
        "hw_profile_key": hw_profile_key,
        "model": _plain(model),
        "binding": _plain(binding),
        "toolchain": _plain(toolchain),
        "program": "graph",
        "graph_sha256": graph_sha256,
        "dtype": "bf16",
        "batch_size": 1,
        "concurrent_requests": 1,
        "prompt_length": len(tokens),
        "prompt_token_ids": tokens,
        "rtol": rtol,
        "atol": atol,
        "generation_length": len(runs[0]),
        "repetitions": len(runs),
        "verdict": verdict,
        "resolution_ns": max(resolutions),
        "pass_ns": runs,
        "run_memory_bytes": _plain(run_memory_bytes),
    }
    if source_commit is None:
        del line["source_commit"]
    _check_raw(line)
    derived = _summaries(line)
    line.update((name, derived[name]) for name in _SUMMARIES if name in derived)
    validate(line)
    return line


def append(data_root, hw_profile, line):
    """Append ``line`` to its record and keep it as one commit of the data repository; return the commit id.

    ``hw_profile`` is the full hw_profile record the evaluation states
    (validated by :func:`hilclaw.keys.hw_profile_key`) and ``line`` a line
    :func:`validate` accepts whose ``hw_profile_key`` is that record's key.
    In this order (ADR-0209 decision 3), and with nothing written before the
    last check:

    1. ``line`` is validated and the key compared (:class:`InvalidLineError`,
       :class:`hilclaw.keys.InvalidRecordError`, :class:`KeyMismatchError`).
    2. ``data_root`` must be the top directory of a git working tree
       (:class:`NoRepositoryError`, also when ``git`` cannot be run);
       ``HEAD`` names a commit or an unborn branch.
    3. The record file in the working tree must be missing or a regular file,
       its complete lines must start with exactly the content ``HEAD`` holds
       for it (which is empty or ends with a line feed), a carriage return
       before a line feed counting as no byte on either side, every complete
       line must be one :func:`read` returns, and none may hold the line's
       ``eval_id`` (:class:`WriteRefusedError`, :class:`DuplicateEvalIdError`).
       Complete lines beyond ``HEAD``'s, left by an earlier append whose
       commit was not made, are kept and enter this commit.
    4. :func:`hilclaw.key_records.store_hw_profile` stores the record, which
       creates the key directory and its ``hw_profile.json`` when missing; its
       errors pass through and nothing is appended then.
    5. A torn tail is removed and the line, its members in the order of the
       table, is written as one write of the whole line ending in its line
       feed, then flushed to stable storage.
    6. One commit is made on ``HEAD`` (the first of the repository when it has
       none) holding the record file and ``hw_profile.json`` when ``HEAD``
       lacks it, and nothing else; the index entries
       of those paths are set to the commit, and nothing else of the working
       tree or the index changes. When ``git`` fails a step,
       :class:`CommitNotMadeError` is raised: the line stays appended and
       uncommitted, and the next append's commit takes it in. When only the
       index could not be updated, the commit stands and the one line
       :data:`INDEX_NOT_UPDATED` on standard error reports it.
    """
    validate(line)
    key = keys.hw_profile_key(hw_profile)
    if key.name != line["hw_profile_key"]:
        raise KeyMismatchError(
            f"hw_profile_key: the line states {line['hw_profile_key']}, "
            f"the hw_profile record derives {key.name}"
        )
    root = _root(data_root)
    head = _head(root)
    record = layout.llm_eval_file(Path(), key.name).as_posix()
    stored = layout.hw_profile_record(Path(), key.name).as_posix()
    path = layout.llm_eval_file(root, key.name)
    content = _content(root, path, WriteRefusedError) or b""
    complete = content[: content.rfind(b"\n") + 1]
    committed = _committed(root, head, record)
    if not _lf(complete).startswith(_lf(committed)):
        raise WriteRefusedError(
            f"{record}: its complete lines do not start with the content HEAD holds"
        )
    found = _parse(complete, key.name)
    if found.refused:
        first = found.refused[0]
        raise WriteRefusedError(
            f"{record}: line {first.line} is refused: {first.reason}"
        )
    if any(other["eval_id"] == line["eval_id"] for other in found.lines):
        raise DuplicateEvalIdError(f"{record}: holds the eval_id {line['eval_id']}")
    held = _held(root, head, stored)
    key_records.store_hw_profile(root, hw_profile)
    ordered = {name: line[name] for name in (*_RAW, *_SUMMARIES) if name in line}
    encoded = json.dumps(ordered, separators=(",", ":")).encode("ascii") + b"\n"
    with open(path, "ab+", buffering=0) as f:
        _drop_tail(f)
        written = 0
        while written < len(encoded):
            written += f.write(encoded[written:])
        os.fsync(f.fileno())
    paths = [record] if held else [record, stored]
    return _commit(
        root, head, paths, f"Record the LLM evaluation {line['eval_id']} (llm_eval)"
    )


def model_identity(directory):
    """Return the model identity of the model directory ``directory`` (ADR-0206 decision 6.3 (a)).

    The result is ``{"config_sha256", "tokenizer_sha256", "weights_sha256"}``:
    the SHA-256, in lowercase hexadecimal, of the bytes of ``config.json``,
    of the bytes of ``tokenizer.json``, and of the bytes of every file of the
    directory whose name ends with ``.safetensors``, concatenated in the order
    of their names. A shard index file (``model.safetensors.index.json``) is
    not hashed; the shards are. Symbolic links are followed, as a Hugging Face
    cache directory holds them. The directory is read and nothing is written.

    Raises :class:`FileNotFoundError` when the directory holds no
    ``.safetensors`` file; an :class:`OSError` of the reading passes through.
    """
    directory = Path(directory)
    weights = sorted(
        (
            p
            for p in directory.iterdir()
            if p.name.endswith(".safetensors") and p.is_file()
        ),
        key=lambda p: p.name,
    )
    if not weights:
        raise FileNotFoundError(f"{directory}: holds no .safetensors file")
    return {
        "config_sha256": _sha256((directory / "config.json",)),
        "tokenizer_sha256": _sha256((directory / "tokenizer.json",)),
        "weights_sha256": _sha256(weights),
    }


def _fail(place, rule, value):
    try:
        got = f"{type(value).__name__} {value!r:.80}"
    except ValueError:
        got = f"{type(value).__name__} too long to show"
    raise InvalidLineError(f"{place}: must be {rule}, got {got}")


def _integer(place, value, minimum, maximum=_MAX):
    if type(value) is not int or not minimum <= value <= maximum:
        _fail(place, f"an int from {minimum} to {maximum}", value)


def _number(place, value):
    try:
        finite = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        finite = False
    if not finite:
        _fail(place, "a finite number", value)


def _text(place, value, pattern=None):
    if (
        type(value) is not str
        or not value
        or (pattern and not pattern.fullmatch(value))
    ):
        rule = f"a str matching {pattern.pattern}" if pattern else "a non-empty str"
        _fail(place, rule, value)


def _exact(place, value, names):
    if type(value) is not dict or set(value) != set(names):
        _fail(place, f"an object with exactly the members {list(names)}", value)


def _array(place, value, length=None):
    if type(value) is not list or (length is not None and len(value) != length):
        rule = "an array" if length is None else f"an array of {length} entries"
        _fail(place, rule, value)


def _check_version(line):
    if "schema_version" not in line:
        raise InvalidLineError("line: lacks the member schema_version")
    version = line["schema_version"]
    if type(version) is not int:
        _fail("schema_version", "an int", version)
    if version != SCHEMA_VERSION:
        raise UnsupportedVersionError(f"schema_version: {version} is not supported")


def _is_time(value):
    match = _TIME.fullmatch(value)
    try:
        return bool(
            match and datetime.datetime(*map(int, match.groups()), tzinfo=datetime.UTC)
        )
    except ValueError:
        return False


def _check_raw(line):
    try:
        layout.check_run_id(line["eval_id"])
    except layout.InvalidPathValueError:
        _fail("eval_id", "a run_id (ADR-0004 decision 8)", line["eval_id"])
    started = line["started_at"]
    if type(started) is not str or not _is_time(started):
        _fail("started_at", "a str YYYY-MM-DDThh:mm:ssZ of an existing time", started)
    if "source_commit" in line:
        _text("source_commit", line["source_commit"], _HEX40)
    try:
        layout.hw_profile_dir(Path(), line["hw_profile_key"])
    except layout.InvalidPathValueError:
        _fail(
            "hw_profile_key", "a key directory name (ADR-0001)", line["hw_profile_key"]
        )
    _exact("model", line["model"], _MODEL)
    for name in _MODEL:
        _text(f"model.{name}", line["model"][name], _HEX64)
    _exact("binding", line["binding"], model_forward_run.CALL_SITES)
    for site in model_forward_run.CALL_SITES:
        entry = line["binding"][site]
        _exact(f"binding.{site}", entry, _ENTRY)
        try:
            layout.check_run_id(entry["run_id"])
        except layout.InvalidPathValueError:
            _fail(f"binding.{site}.run_id", "a run_id", entry["run_id"])
        _integer(f"binding.{site}.round", entry["round"], 0)
        _integer(f"binding.{site}.candidate", entry["candidate"], 1)
        _integer(f"binding.{site}.attempt", entry["attempt"], 1)
    _exact("toolchain", line["toolchain"], _TOOLCHAIN)
    _text("toolchain.compiler", line["toolchain"]["compiler"])
    _text("toolchain.image", line["toolchain"]["image"])
    for name in _TOOLCHAIN[2:]:
        flags = line["toolchain"][name]
        _array(f"toolchain.{name}", flags)
        if not all(type(flag) is str for flag in flags):
            _fail(f"toolchain.{name}", "an array of str", flags)
    for name, value in (("program", "graph"), ("dtype", "bf16")):
        if line[name] != value or type(line[name]) is not str:
            _fail(name, repr(value), line[name])
    _text("graph_sha256", line["graph_sha256"], _HEX64)
    for name in ("batch_size", "concurrent_requests"):
        _integer(name, line[name], 1, 1)
    _integer("prompt_length", line["prompt_length"], 1)
    s = line["prompt_length"]
    _array("prompt_token_ids", line["prompt_token_ids"], s)
    for token in line["prompt_token_ids"]:
        _integer("prompt_token_ids[]", token, 0)
    for name in ("rtol", "atol"):
        _number(name, line[name])
        if line[name] < 0:
            _fail(name, "not negative", line[name])
    _integer("generation_length", line["generation_length"], 1)
    _integer("repetitions", line["repetitions"], 1)
    if line["repetitions"] % 2 == 0:
        _fail("repetitions", "odd", line["repetitions"])
    if line["verdict"] not in VERDICTS or type(line["verdict"]) is not str:
        _fail("verdict", " or ".join(map(repr, VERDICTS)), line["verdict"])
    _integer("resolution_ns", line["resolution_ns"], 0)
    r, g = line["repetitions"], line["generation_length"]
    _array("pass_ns", line["pass_ns"], r)
    for index, row in enumerate(line["pass_ns"]):
        _array(f"pass_ns[{index}]", row, g)
        for interval in row:
            _integer(f"pass_ns[{index}][]", interval, 1)
    _array("run_memory_bytes", line["run_memory_bytes"], r)
    for value in line["run_memory_bytes"]:
        if value is not None:
            _integer("run_memory_bytes[]", value, 1)


def _summaries(line):
    s, g = line["prompt_length"], line["generation_length"]
    runs = line["pass_ns"]
    middle = len(runs) // 2
    first = sorted(row[0] for row in runs)[middle]
    figures = [value for value in line["run_memory_bytes"] if value is not None]
    result = {
        "time_to_first_token_ns": first,
        "prefill_tokens_per_s": float(Fraction(s * _NS, first)),
        "peak_memory_bytes": max(figures) if figures else None,
    }
    if g >= 2:
        decode = sorted(Fraction(sum(row[1:]), g - 1) for row in runs)[middle]
        result["decode_time_per_token_ns"] = float(decode)
        result["decode_tokens_per_s"] = float(_NS / decode)
    return result


def _check_summary(name, value, expected):
    if expected is None or type(expected) is int:
        if value is not None and type(value) is not int:
            _fail(name, "an int or null" if expected is None else "an int", value)
    else:
        _number(name, value)
    if value != expected or (value is None) != (expected is None):
        raise InvalidLineError(
            f"{name}: is {value!r}, the raw members derive {expected!r} (ADR-0209 decision 1)"
        )


def _plain(value):
    if isinstance(value, Mapping):
        return {name: _plain(item) for name, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def _parse(content, hw_profile_key):
    *lines, tail = content.split(b"\n")
    valid, refused, seen = [], [], {}
    for number, raw in enumerate(lines, 1):
        try:
            line = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=json_text.distinct_members,
                parse_constant=json_text.no_constant,
            )
            validate(line)
        except (ValueError, RecursionError) as error:
            refused.append(Refused(number, str(error) or type(error).__name__))
            continue
        if line["hw_profile_key"] != hw_profile_key:
            reason = f"hw_profile_key: {line['hw_profile_key']} is not the directory's"
            refused.append(Refused(number, reason))
        elif line["eval_id"] in seen:
            reason = f"eval_id: {line['eval_id']} is the eval_id of line {seen[line['eval_id']]}"
            refused.append(Refused(number, reason))
        else:
            seen[line["eval_id"]] = number
            valid.append(line)
    return Record(tuple(valid), tuple(refused), len(tail))


def _root(data_root):
    root = Path(data_root)
    if not root.is_dir():
        error = NotADirectoryError if root.exists() else FileNotFoundError
        raise error(f"data root is not an existing directory: {root}")
    return root


def _content(root, path, error):
    try:
        mode = os.lstat(path).st_mode
    except (FileNotFoundError, NotADirectoryError):
        return None
    if not stat.S_ISREG(mode):
        raise error(f"{path.relative_to(root).as_posix()}: is not a regular file")
    return path.read_bytes()


def _run(root, error, *args, index=None):
    try:
        done = _git(root, *args, index=index)
    except GitNotRunError as e:
        raise error(str(e)) from e
    return done


def _head(root):
    done = _run(
        root, NoRepositoryError, "rev-parse", "--is-inside-work-tree", "--show-prefix"
    )
    if done.returncode or done.stdout.splitlines()[:2] != [b"true", b""]:
        raise NoRepositoryError(
            f"the data root is not the top directory of a git working tree: {root}"
        )
    if (
        _run(root, NoRepositoryError, "rev-parse", "--verify", "-q", "HEAD").returncode
        == 0
    ):
        done = _run(
            root, NoRepositoryError, "rev-parse", "--verify", "-q", "HEAD^{commit}"
        )
        return _ok(done, WriteRefusedError, "HEAD: names no commit").strip().decode()
    if _run(root, NoRepositoryError, "symbolic-ref", "-q", "HEAD").returncode:
        raise WriteRefusedError("HEAD: names no commit and no unborn branch")
    return None


def _held(root, head, path):
    if head is None:
        return None
    done = _run(root, WriteRefusedError, "ls-tree", "-z", head, "--", path)
    entry = _ok(done, WriteRefusedError, f"{path} in HEAD").rstrip(b"\0")
    return entry.decode() if entry else None


def _committed(root, head, path):
    entry = _held(root, head, path)
    if entry is None:
        return b""
    mode, kind, oid = entry.split("\t", 1)[0].split(" ")
    if kind != "blob" or mode not in ("100644", "100755"):
        raise WriteRefusedError(f"{path} in HEAD: is not a regular file")
    done = _run(root, WriteRefusedError, "cat-file", "blob", oid)
    content = _ok(done, WriteRefusedError, f"{path} in HEAD")
    if content and not content.endswith(b"\n"):
        raise WriteRefusedError(f"{path} in HEAD: ends in a torn tail")
    return content


def _commit(root, head, paths, message):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
        index = os.path.join(scratch, "index")

        def step(*args):
            done = _run(root, CommitNotMadeError, *args, index=index)
            return _ok(done, CommitNotMadeError, f"git {args[0]}")

        step("read-tree", head or "--empty")
        step("add", "--", *paths)
        tree = step("write-tree").strip().decode()
        parents = ("-p", head) if head else ()
        made = step("commit-tree", tree, *parents, "-m", message).strip().decode()
        step("update-ref", "-m", message, "HEAD", made, head or "")
    try:
        updated = _git(root, "reset", "-q", made, "--", *paths).returncode == 0
    except GitNotRunError:
        updated = False
    if not updated:
        with contextlib.suppress(OSError, ValueError):
            sys.stderr.write(INDEX_NOT_UPDATED + "\n")
            sys.stderr.flush()
    return made


def _lf(content):
    return content.replace(b"\r\n", b"\n")


def _sha256(paths):
    digest = hashlib.sha256()
    for path in paths:
        with open(path, "rb") as f:
            while chunk := f.read(_CHUNK):
                digest.update(chunk)
    return digest.hexdigest()
