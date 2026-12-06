"""The command that evaluates the Llama model built from run kernels (ADR-0206; ADR-0209; PLAN P3-12).

Command line: ``python -m hilclaw.llm_eval <file>``. The one argument is the
path of a JSON file, decoded under the rules of :mod:`hilclaw.new_run`; no
option exists and nothing is read from standard input. A person runs it; it is
no FR-10 tool, has no registry entry and no MCP name, and starts no ``claude``.
``ARCHITECTURE/decisions/ADR-0206-od33-llm-level-evaluation.md`` (decisions 2
to 5, slice 4 of decision 7) is the rule of one evaluation and
``ARCHITECTURE/decisions/ADR-0209-od33-llm-evaluation-record.md`` that of the
record it leaves. The subject is the model whose fifteen call sites are bound
to the incumbents of the runs the document names (owner, HQ-0102 ① (a)); no
given whole-LLM code is taken.

**The document's members**, all required but ``parent``, none with a default
(HQ-0103 (a); ADR-0192 decision 6):

- those of :mod:`hilclaw.model_check`, with their meaning and checks:
  ``model_directory``, ``runs``, ``flags``, ``prompt``, ``n`` (G),
  ``rtol``, ``atol``, ``build_timeout_s``, ``run_timeout_s``,
  ``program_flags``, ``program_trailing_flags`` and the optional ``parent``;
- ``repetitions``: R, the number of timed runs, an odd ``int`` of at least 1
  (ADR-0206 decision 3; owner, HQ-0103 (a));
- ``hw_profile``: the hw_profile of the machine that evaluates, stated as an
  instance states one, ``{"key", "record"}`` with ``key`` the name derived
  from ``record`` (ADR-0018 decision 2; ADR-0206 decision 6.3 (a)).

No further member is needed for the timed runs, and each value they take is
named here: the waiter's build flags are
:attr:`hilclaw.targets.Target.waiter_flags` of the stated ``accelerator``,
the flags with which the target builds its waiter (ADR-0145) — a fact of the
target, as ``flags`` of the runs are; ``build_timeout_s`` and
``run_timeout_s`` are the limits of each timed build container and each
timed process container, as they are of the check's (ADR-0206 decision 5:
the limits are the user's, as ``model_check``'s are); the program flags and
``parent`` are the check's. An unknown or missing member is
``refused_document``, before any long work.

**One evaluation**, in the order of ADR-0206 decision 5, stopping at the
first failure:

1. The document is decoded and checked, and the stated key with it. A stated
   ``accelerator`` with no target, or one whose ``model_run`` is false, is
   ``other_target``.
2. The data root, once, from the source (by default
   :func:`hilclaw.data_root_source.configured`). The first derivation of the
   binding (:func:`hilclaw.model_run_binding.binding_from_runs`) and of each
   run's incumbent (:func:`hilclaw.spec_feedback.incumbent`); the
   ``hw_profile`` key of every bound run is read from its ``instance.json``.
   Runs of more than one key are ``hw_profile_keys``; one key other than the
   stated one is ``hw_profile_differs`` (owner, HQ-0102 ②). ``parent`` is
   checked as ``model_check`` checks it.
3. ``model_check``'s own document, the members of the document without
   ``repetitions`` and ``hw_profile``, is written into a directory with the
   prefix :data:`PREFIX` made in ``parent`` (the system's temporary directory
   when none is given), and :func:`hilclaw.model_check.main` is called on it
   with the same data root and a standard output of this command's. Its one
   answer line is read and the directory removed. An answer other than
   ``match`` and ``no_match`` is this command's answer, unchanged.
4. The model files are read again (:func:`hilclaw.model_files.read`) and the
   graph program runs R times through
   :func:`hilclaw.model_graph_container.execute_timed` with
   :data:`hilclaw.model_graph.LLAMA_GRAPH`, the first binding, the check's
   ``prompt_tokens`` and G, at ``lm_head_rows`` ``"last"``, the image being
   the one :data:`hilclaw.standin_image.ENV_IMAGE` names when the runs start.
5. The token tie: each run's prompt must equal ``prompt_tokens`` and its G
   tokens the check's ``executor_tokens``.
6. The second derivation of step 2 must equal the first, binding and
   incumbents both.
7. The line is built by :func:`hilclaw.llm_eval_record.build_line` and
   written by :func:`hilclaw.llm_eval_record.append`: ``eval_id`` from
   :func:`hilclaw.run_id.new`, ``started_at`` the clock read once at the
   start, ``source_commit`` below, the stated key, the model identity of
   :func:`hilclaw.llm_eval_record.model_identity`, the first binding's
   incumbents, ``toolchain`` (the compiler's version line, the stated
   record's ``toolchain`` entry ``clang`` — the bound runs share its key, so
   it is the line their kernels were built with —, the image, ``flags``,
   ``program_flags``, ``program_trailing_flags``), the graph file's SHA-256,
   ``prompt_tokens``, ``rtol``, ``atol``, the check's verdict and the R
   runs' resolutions, intervals and memory figures. Every summary is the
   builder's. ``source_commit`` is the commit ``HEAD`` of the checkout that
   holds this package when ``git`` names one, tracks the package's
   ``__init__.py`` and reports no change and no untracked file under the
   package's directory; otherwise the source is not exactly one commit and
   the member is absent (ADR-0206 decision 6.4).

Only step 7 writes to the data plane (owner, HQ-0102 ③ (a) (가)): a line is
left only by an evaluation whose check gave ``match`` or ``no_match`` and
whose timed runs, token tie and second derivation passed. The model directory
is only read; besides the directory of step 3 and the build directories the
check and the timed runs make and remove, nothing is written.

**What the user is told**, through the process only. Standard output gets one
line, a compact JSON object in ASCII ended by one LF, whose member
``outcome`` names the kind. Every outcome of :mod:`hilclaw.model_check` is
passed on with its name, its members and its status; this command adds:

=================================  ======  ================================================
``outcome``                        status  members besides ``outcome``
=================================  ======  ================================================
``match``                          0       ``eval_id``, ``commit``, ``line``
``no_match``                       10      ``eval_id``, ``commit``, ``line``
``other_target``                   40      ``accelerator``
``hw_profile_keys``                41      ``keys``: the bound runs' keys, sorted
``hw_profile_differs``             42      ``stated``, ``runs``
``timed_binding_check``            43      ``outcomes``: ``kind``, ``call_site``, ``reason``
``timed_container_unavailable``    44      ``reason``, ``removed``
``timed_build_failed``             45      ``kernel``, ``output``, ``returncode``, ``timed_out``, ``log``, ``removed``
``timed_run_failed``               46      ``failed``, ``returncode``, ``stderr``, ``removed``
``token_tie``                      47      ``run``, ``prompt_tokens``, ``executor_tokens``, ``timed_prompt``, ``timed_tokens``
``binding_moved``                  48      ``call_sites``: the sites whose entry differs
``no_repository``                  49      ``reason``
``record_refused``                 50      ``kind``, ``reason``
``commit_not_made``                51      ``eval_id``, ``reason``
=================================  ======  ================================================

``line`` is the record line as written and ``commit`` the data repository's
commit that holds it. ``run`` is the index of the timed run whose tokens
differ, from 0; ``failed`` the lowercase name of a
:class:`hilclaw.model_graph_container.TimedRunFailed`; ``kernel`` the index
of the kernel whose build failed or ``null`` for the program and the waiter,
told apart by ``output``. ``record_refused`` is a refusal of the writer that
wrote nothing, ``kind`` its class name. ``commit_not_made`` leaves the line
appended and uncommitted, as ADR-0209 decision 3 says; the next append
commits it. ``model_check``'s ``run_binding``, ``model_file``,
``copy_failed``, ``file_system``, ``refused_parent``, ``no_data_root`` and
``fault`` are also this command's own outcomes of the same members, for its
derivations, its reading of the model files, its timed runs and its writing.

Standard error gets nothing for a kind, with two exceptions as in
``model_check``: a process without a standard output, and a line that cannot
be written, are said there with the status 24. The writer itself writes its
one line :data:`hilclaw.llm_eval_record.INDEX_NOT_UPDATED` to the process's
standard error when the commit stands over an index it could not update
(ADR-0209 decision 3). :class:`KeyboardInterrupt` and :class:`SystemExit`
are not caught.
"""

import contextlib
import datetime
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from hilclaw import (
    data_root_source,
    instance,
    keys,
    llm_eval_record,
    model_check,
    model_files,
    model_graph,
    model_graph_container,
    model_run_binding,
    run_id,
    spec_feedback,
    standin_copies,
    standin_image,
    targets,
    tools,
)
from hilclaw.instance import _keyed
from hilclaw.model_check import _OPTIONAL as _CHECK_OPTIONAL
from hilclaw.model_check import _REQUIRED as _CHECK_REQUIRED
from hilclaw.model_check import _document_refusal as _check_refusal
from hilclaw.model_execute import _checked_keep_out, _checked_parent
from hilclaw.model_run_binding import _stated
from hilclaw.new_run import _described, _parsed, _standard, _told
from hilclaw.run_commit import GitNotRunError, _git

PREFIX = "hilclaw-llm-eval-"
"""Name prefix of the directory that holds ``model_check``'s document during the check."""

EXIT_STATUS = {
    **model_check.EXIT_STATUS,
    "other_target": 40,
    "hw_profile_keys": 41,
    "hw_profile_differs": 42,
    "timed_binding_check": 43,
    "timed_container_unavailable": 44,
    "timed_build_failed": 45,
    "timed_run_failed": 46,
    "token_tie": 47,
    "binding_moved": 48,
    "no_repository": 49,
    "record_refused": 50,
    "commit_not_made": 51,
}

_OWN = frozenset(("repetitions", "hw_profile"))
_VERDICTS = frozenset(llm_eval_record.VERDICTS)
_COMPILER = "clang"
_DOCUMENT_NAME = "model_check.json"
_SOURCE = Path(__file__).resolve().parent
_DIMENSIONS = {
    "D": "hidden",
    "F": "intermediate",
    "V": "vocabulary",
    "N": "layers",
    "H": "heads",
    "H_kv": "kv_heads",
    "d": "head_dim",
}


class _Stop(Exception):
    def __init__(self, told):
        super().__init__()
        self.told = told


def _repetitions(value):
    if type(value) is not int or value < 1 or value % 2 == 0:
        raise ValueError(f"must be an odd integer of at least 1, got {value!r}")


def _document_refusal(document):
    known = _CHECK_REQUIRED | _CHECK_OPTIONAL | _OWN
    names = set(document)
    if names - known:
        return f"unknown members: {sorted(names - known)}"
    if (_CHECK_REQUIRED | _OWN) - names:
        return f"missing members: {sorted((_CHECK_REQUIRED | _OWN) - names)}"
    refusal = _check_refusal(_checks_of(document))
    if refusal is not None:
        return refusal
    try:
        _repetitions(document["repetitions"])
    except ValueError as error:
        return f"repetitions: {_described(error)}"
    try:
        _, record = _keyed("hw_profile", document["hw_profile"], keys.hw_profile_key)
    except instance.InvalidInstanceError as error:
        return _described(error)
    if _COMPILER not in record["toolchain"]:
        return f"hw_profile: record.toolchain names no {_COMPILER}"
    return None


def _checks_of(document):
    return {name: value for name, value in document.items() if name not in _OWN}


def _target_refusal(record):
    accelerator = record["accelerator"]
    try:
        entry = targets.target(accelerator)
    except targets.NoTargetError:
        entry = None
    if entry is None or not entry.model_run:
        return {"outcome": "other_target", "accelerator": accelerator}
    return None


def _derived(root, document):
    binding = model_run_binding.binding_from_runs(
        root, document["runs"], flags=document["flags"]
    )
    found = {}
    for call_site, run in document["runs"].items():
        if run not in found:
            try:
                found[run] = spec_feedback.incumbent(root, run)
            except tools.ToolFailure as error:
                raise model_run_binding.RunBindingError(
                    error.kind, call_site, run
                ) from error
            if found[run] is None:
                raise model_run_binding.RunBindingError(
                    model_run_binding.NO_INCUMBENT, call_site, run
                )
    identity = {
        site: {"run_id": run, **found[run]} for site, run in document["runs"].items()
    }
    return binding, identity


def _run_keys(root, document):
    found = set()
    for call_site, run in document["runs"].items():

        def refused(reason, call_site=call_site, run=run):
            return model_run_binding.RunBindingError(reason, call_site, run)

        stated = _stated(root, run, refused)
        found.add(stated.hw_profile_key)
    return sorted(found)


def _check_keys(root, document, stated_key):
    found = _run_keys(root, document)
    if len(found) > 1:
        raise _Stop({"outcome": "hw_profile_keys", "keys": found})
    if found != [stated_key]:
        raise _Stop(
            {"outcome": "hw_profile_differs", "stated": stated_key, "runs": found[0]}
        )


def _place(document, root):
    keep_out = (document["model_directory"], str(root))
    try:
        place = _checked_parent(document.get("parent"), _checked_keep_out(keep_out))
    except (TypeError, ValueError) as error:
        raise _Stop(_told("refused_parent", _described(error))) from error
    return place, keep_out


def _checked(document, root, place, stderr):
    directory = tempfile.mkdtemp(prefix=PREFIX, dir=place)
    path = os.path.join(directory, _DOCUMENT_NAME)
    try:
        with open(path, "x", encoding="utf-8") as stream:
            json.dump(_checks_of(document), stream)
        stdout = io.BytesIO()
        model_check.main([path], source=lambda: root, stdout=stdout, stderr=stderr)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)
        os.rmdir(directory)
    told = json.loads(stdout.getvalue())
    if told["outcome"] not in _VERDICTS:
        raise _Stop(told)
    return told


def _graph_inputs(files):
    dimensions = {
        name: getattr(files.dimensions, field) for name, field in _DIMENSIONS.items()
    }
    weights = {}
    for name, value in files.weights._asdict().items():
        if type(value) is tuple:
            weights.update((f"{name}[{i}]", array) for i, array in enumerate(value))
        else:
            weights[name] = value
    return dimensions, {"eps": files.eps}, {"rope": files.rope}, weights


def _timed(document, binding, prompt, keep_out, image):
    files = model_files.read(document["model_directory"])
    dimensions, scalars, tables, weights = _graph_inputs(files)
    accelerator = document["hw_profile"]["record"]["accelerator"]
    execution = model_graph_container.execute_timed(
        model_graph.read(model_graph.LLAMA_GRAPH),
        dimensions,
        binding,
        scalars=scalars,
        tables=tables,
        weights=weights,
        prompt=prompt,
        generation_length=document["n"],
        repetitions=document["repetitions"],
        waiter_flags=targets.target(accelerator).waiter_flags,
        build_timeout_s=document["build_timeout_s"],
        run_timeout_s=document["run_timeout_s"],
        program_flags=document["program_flags"],
        program_trailing_flags=document["program_trailing_flags"],
        environ={standin_image.ENV_IMAGE: image},
        parent=document.get("parent"),
        keep_out=keep_out,
    )
    return _runs_of(execution)


def _runs_of(execution):
    if not execution.check.ok:
        raise _Stop(
            {
                "outcome": "timed_binding_check",
                "outcomes": [
                    {
                        "kind": outcome.kind,
                        "call_site": outcome.call_site,
                        "reason": outcome.reason,
                    }
                    for outcome in execution.check.outcomes
                ],
            }
        )
    removed = {"removed": execution.removed}
    if execution.unavailable is not None:
        reason = execution.unavailable.reason
        raise _Stop(
            {"outcome": "timed_container_unavailable", "reason": reason, **removed}
        )
    if execution.build_failed is not None:
        build = execution.build_failed.build
        raise _Stop(
            {
                "outcome": "timed_build_failed",
                "kernel": execution.build_failed.kernel,
                "output": os.path.basename(os.fspath(build.output)),
                "returncode": build.returncode,
                "timed_out": build.timed_out,
                "log": build.log,
                **removed,
            }
        )
    if execution.failed is not None:
        failed = execution.failed
        raise _Stop(
            {
                "outcome": "timed_run_failed",
                "failed": failed.failed.name.lower(),
                "returncode": failed.container.returncode,
                "stderr": failed.container.stderr.decode("utf-8", "replace"),
                **removed,
            }
        )
    return execution.runs


def _tie(runs, told):
    for index, one in enumerate(runs):
        prompt, tokens = list(one.report.prompt), list(one.report.tokens)
        if prompt != told["prompt_tokens"] or tokens != told["executor_tokens"]:
            raise _Stop(
                {
                    "outcome": "token_tie",
                    "run": index,
                    "prompt_tokens": told["prompt_tokens"],
                    "executor_tokens": told["executor_tokens"],
                    "timed_prompt": prompt,
                    "timed_tokens": tokens,
                }
            )


def _same(first, second):
    moved = sorted(
        site
        for site in first[1]
        if first[0][site] != second[0][site] or first[1][site] != second[1][site]
    )
    if moved:
        raise _Stop({"outcome": "binding_moved", "call_sites": moved})


def _source_commit(directory=None):
    directory = _SOURCE if directory is None else directory
    try:
        head = _git(directory, "rev-parse", "--verify", "-q", "HEAD^{commit}")
        tracked = _git(directory, "ls-files", "--error-unmatch", "--", "__init__.py")
        status = _git(
            directory, "status", "--porcelain", "--untracked-files=normal", "--", "."
        )
    except GitNotRunError:
        return None
    if any(done.returncode for done in (head, tracked, status)):
        return None
    if status.stdout.strip():
        return None
    commit = head.stdout.decode("ascii", "replace").strip()
    return commit if len(commit) == 40 else None


def _recorded(document, root, started_at, identity, told, runs, image):
    record = document["hw_profile"]["record"]
    line = llm_eval_record.build_line(
        eval_id=run_id.new(),
        started_at=started_at,
        source_commit=_source_commit(),
        hw_profile_key=document["hw_profile"]["key"],
        model=llm_eval_record.model_identity(document["model_directory"]),
        binding=identity,
        toolchain={
            "compiler": record["toolchain"][_COMPILER],
            "image": image,
            "flags": document["flags"],
            "program_flags": document["program_flags"],
            "program_trailing_flags": document["program_trailing_flags"],
        },
        graph_sha256=hashlib.sha256(model_graph.LLAMA_GRAPH.read_bytes()).hexdigest(),
        prompt_token_ids=told["prompt_tokens"],
        rtol=document["rtol"],
        atol=document["atol"],
        verdict=told["outcome"],
        resolutions_ns=[one.report.resolution for one in runs],
        pass_ns=[list(one.report.intervals) for one in runs],
        run_memory_bytes=[one.memory_bytes for one in runs],
    )
    try:
        commit = llm_eval_record.append(root, record, line)
    except llm_eval_record.NoRepositoryError as error:
        raise _Stop(_told("no_repository", str(error))) from error
    except llm_eval_record.CommitNotMadeError as error:
        raise _Stop(
            {
                "outcome": "commit_not_made",
                "eval_id": line["eval_id"],
                "reason": str(error),
            }
        ) from error
    except (
        llm_eval_record.WriteRefusedError,
        llm_eval_record.InvalidLineError,
        llm_eval_record.KeyMismatchError,
        keys.InvalidRecordError,
        llm_eval_record.key_records.KeyCollisionError,
        llm_eval_record.key_records.CorruptKeyRecordError,
    ) as error:
        raise _Stop(
            {
                "outcome": "record_refused",
                "kind": type(error).__name__,
                "reason": str(error),
            }
        ) from error
    return {
        "outcome": line["verdict"],
        "eval_id": line["eval_id"],
        "commit": commit,
        "line": line,
    }


def _evaluated(document, source, stderr):
    started_at = datetime.datetime.now(datetime.UTC)
    refused = _target_refusal(document["hw_profile"]["record"])
    if refused is not None:
        return refused
    root = data_root_source.obtain(source)
    first = _derived(root, document)
    _check_keys(root, document, document["hw_profile"]["key"])
    place, keep_out = _place(document, root)
    told = _checked(document, root, place, stderr)
    image = os.environ.get(standin_image.ENV_IMAGE, "")
    runs = _timed(document, first[0], told["prompt_tokens"], keep_out, image)
    _tie(runs, told)
    _same(first, _derived(root, document))
    return _recorded(document, root, started_at, first[1], told, runs, image)


def _answer(args, source, stderr):
    if len(args) != 1:
        return _told(
            "bad_usage", f"usage: expected one file, got {len(args)} arguments"
        )
    document, refused = _parsed(args[0])
    if refused is not None:
        return refused
    refusal = _document_refusal(document)
    if refusal is not None:
        return _told("refused_document", refusal)
    try:
        return _evaluated(document, source, stderr)
    except _Stop as stop:
        return stop.told
    except model_files.ModelFileError as error:
        return {"outcome": "model_file", "reason": error.reason, "detail": str(error)}
    except tools.ToolFailure as error:
        return _told("no_data_root", error.message)
    except model_run_binding.RunBindingError as error:
        return {
            "outcome": "run_binding",
            "reason": error.reason,
            "call_site": error.call_site,
            "run_id": error.run_id,
        }
    except standin_copies.CopyError as error:
        return _told("copy_failed", error.failure)
    except OSError as error:
        return _told("file_system", _described(error))
    except Exception as error:  # noqa: BLE001
        return {"outcome": "fault", "fault": type(error).__name__}


def _say(stderr, text):
    with contextlib.suppress(Exception):
        if stderr is not None:
            line = f"hilclaw.llm_eval: {text}".replace("\r", " ").replace("\n", " ")
            stderr.write((line + "\n").encode("utf-8", "backslashreplace"))
            stderr.flush()


def main(argv=None, *, source=data_root_source.configured, stdout=None, stderr=None):
    """Run the evaluation of the file named by the one argument; return the exit status.

    ``argv`` defaults to ``sys.argv[1:]``. ``source`` is the data-root source
    (:mod:`hilclaw.data_root_source`), asked once; ``model_check`` is handed
    the data root it named. ``stdout`` and ``stderr`` are binary streams and
    default to the standard ones; ``stderr`` is also ``model_check``'s.
    Returns the status of the module docstring's table; no
    :class:`Exception` leaves the call.
    """
    args = sys.argv[1:] if argv is None else list(argv)
    stdout = _standard("stdout") if stdout is None else stdout
    stderr = _standard("stderr") if stderr is None else stderr
    if stdout is None:
        _say(stderr, "fault: there is no standard output; nothing was evaluated")
        return EXIT_STATUS["fault"]
    told = _answer(args, source, stderr)
    try:
        line = tools.encode(told)
        if stdout.write(line) != len(line):
            raise OSError("it took a part of the line")
        stdout.flush()
    except Exception as error:  # noqa: BLE001
        text = f"cannot write standard output after {told['outcome']}: "
        _say(stderr, text + _described(error))
        return EXIT_STATUS["fault"]
    return EXIT_STATUS[told["outcome"]]


if __name__ == "__main__":
    raise SystemExit(main())
