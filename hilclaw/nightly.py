"""The entry point of the nightly end-to-end routine (``PROCESS/NIGHTLY.md``, DRIVER D17).

Command line: ``python -m hilclaw.nightly <base> [--data-root <dir>]``.
``<base>`` names an existing directory, the routine's work folder outside
every checkout. The option, after ``<base>`` only and at most once, names an
existing directory outside this checkout as the data root of the firing
(ADR-0210): it exists for the owner's P2-9 pairs (HQ-0081 ④), the two runs
of a pair being two firings with the same ``<dir>``; the nightly routine
never gives it. One call is one **firing**: it makes the directory
``<base>/<firing id>``, where the firing id is the UTC start time as
``YYYYMMDDTHHMMSSZ``, and drives one first-case run of the nightly
configuration through the two runtime entries, ``python -m hilclaw.new_run``
and ``python -m hilclaw.turn_start``, each started once. This is runtime
code: on the nightly machine the turn start starts the real ``claude``. It is
tested only against a stub ``claude`` and fake entries that the tests write
(D16); besides the nightly routine, only the owner's manual run, the owner's
P2-9 runs and an executor's test run on the owner's request (DRIVER D25; a
test run uses its own folder as ``<base>``) start it for real.

**The configuration** (HQ-0076 (1), changed by the owner decision of
2026-10-30 on #5, item 4, "a realistic shape, a k-scaled tolerance, n_max 10";
the shape and the factor are the integrator's choice): the local ``cpu_standin``
(:func:`hilclaw.standin_profile.local_record`, ``hw_source`` ``external``, its
``toolchain`` read from the image of ``HILCLAW_STANDIN_IMAGE`` — ADR-0186) x
GEMM fp32 ``row_major`` m=1 k=2048 n=8192 (a decode step of the Llama 3.2 1B
MLP up projection), ``latency_minimisation``, one candidate per round,
``n_max`` 10, one draw, ``rtol`` 1e-4 and an ``atol`` that grows with k
(:data:`ATOL_PER_K` x k: the rounding of a k-long fp32 dot product of the
verification inputs of ADR-0017, whose magnitudes are below 1), and
``round_budget`` 5. Nothing else bounds the firing: no timeout and no turn
count (HQ-0076 (4)).

**One firing**, in this order; the first step that fails ends it:

1. the lock ``<base>/nightly.lock`` (``flock``, released when the process
   ends): held by another firing -> ``prepare/overlap``; a host without
   ``fcntl`` -> ``prepare/no_posix_host``;
2. the environment: ``HILCLAW_CODER_IMAGE``, ``HILCLAW_CODER_OAUTH_TOKEN`` and
   ``HILCLAW_STANDIN_IMAGE`` non-empty, ``claude``, ``docker`` and ``git`` on
   ``PATH`` -> ``prepare/missing:<names>``;
3. the data root, never pushed (``prepare/data_root``): the given ``<dir>``,
   made a git repository when it holds none and kept otherwise, without the
   date rule below; without the option, up to :data:`CASE_STORAGE_UNTIL`
   (date of the start in KST, the owner's calendar) ``<base>/data``, one git
   repository kept across firings so that the cases of earlier firings are
   read (DRIVER D25), made when it is not there; later ``<firing>/data``, a
   new repository of this firing only (D17 ②); then the hw_profile record
   (``prepare/hw_profile``) and the check that the stand-in image builds and
   starts an OpenMP program (``prepare/no_openmp``, ADR-0188 decision 4;
   :func:`hilclaw.standin_openmp.check`), which installs and changes nothing;
4. ``new_run`` on ``<firing>/instance.json``; anything but ``started`` fails;
5. ``turn_start`` on the run id of the ``started`` line; ``run_over`` passes,
   anything else fails.

The children run with the caller's environment, without ``CLAUDECODE`` and
``CLAUDE_CODE_ENTRYPOINT`` (the marks of a host Claude Code session), with
``HILCLAW_DATA_REPO_LOCAL_PATH`` set to the data root,
``HILCLAW_DATA_REPO_URL`` set to :data:`DATA_REPO_URL` and this checkout first
on ``PYTHONPATH``; their working directory is the firing directory.

**The cause** of a failure, a hint for whoever fixes it: ``environment``
(the machine lacks something the run needs: the outcomes above under
``prepare``, ``new_run`` ``no_data_root`` and ``file_system``, ``turn_start``
errors ``no_claude`` and ``no_data_root``, a check stopped at ``no_claude``,
``not_logged_in`` or ``login_unreadable``), ``undetermined`` (``failed_turn``
and a check stopped at ``session_failed``: a usage limit or an expired login
looks the same from the outcome line) and ``code`` (everything else). The
**signature** ``<stage>/<outcome>[/<datum>]`` names the failure for
de-duplication.

**What it writes** into the firing directory: ``instance.json`` (the
nightly configuration, with ``source_commit`` the commit ``HEAD`` of this
checkout when the checkout is exactly that commit and without the member
otherwise — ADR-0210; :func:`hilclaw.source_commit.exact_commit` on this
checkout with the marker ``hilclaw/__init__.py``), the standard
error of each entry (``new_run.stderr``, ``turn_start.stderr``, the turn
sessions' output included), ``coder-output/`` (mode 0700), named to the
coder runtime in ``HILCLAW_CODER_LOG_DIR`` so that each coder call leaves its
output there with the token replaced (ADR-0187; never put into the issue
body), ``result.json`` (the record below) and, after a
failure, ``issue-title.txt`` (``nightly: <signature>``) and ``issue.md``, the
issue body: the report marker, signature, cause, commit, steps and at most
:data:`TAIL_LINES` last lines of the failing entry's standard error, with the
values of secret-looking environment variables and the home directory
replaced. ``result.json`` holds ``firing``, ``commit``, ``verdict``
(``pass``/``fail``), ``cause``, ``signature``, ``detail``, ``run_id`` and
``steps`` (one ``{stage, exit_status, line}`` per entry started).

**What the caller is told**: one line on standard output, a compact JSON
object with ``verdict``, and for a firing also ``signature``, ``cause`` and
``firing`` (the directory). Status 0 for a pass, 10 for a failure, 20 for
bad usage (another argument, an option without its value or given twice,
``<base>`` or ``<dir>`` no existing directory, ``<dir>`` this checkout or
inside it), when nothing is written. It registers no issue, pushes nothing
and writes nothing into this checkout. Between firings it keeps only the data
root: ``<base>/data`` up to :data:`CASE_STORAGE_UNTIL`, or the given ``<dir>``.
"""

import contextlib
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from hilclaw import (
    coder_runtime,
    keys,
    new_run,
    selfcheck_login,
    selfcheck_outcome,
    source_commit,
    standin_image,
    standin_openmp,
    standin_profile,
    turn_start,
)

try:
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

REPOSITORY = Path(__file__).resolve().parent.parent
DATA_REPO_URL = "nightly.invalid/no-remote"
DATA_ROOT_OPTION = "--data-root"
SOURCE_MARKER = "hilclaw/__init__.py"
USAGE = (
    "give one existing directory, optionally followed by --data-root"
    " and an existing directory outside this checkout"
)
ROUND_BUDGET = 5
N_MAX = 10
OP = {
    "schema_version": 1,
    "kind": "gemm",
    "shape": {"m": 1, "k": 2048, "n": 8192},
    "dtype": "fp32",
    "layout": "row_major",
}
RTOL = 1e-4
ATOL_PER_K = 5e-7
CASE_STORAGE_UNTIL = datetime.date(2026, 11, 30)
KST = datetime.timezone(datetime.timedelta(hours=9))
REQUIRED_VARIABLES = (
    "HILCLAW_CODER_IMAGE",
    "HILCLAW_CODER_OAUTH_TOKEN",
    "HILCLAW_STANDIN_IMAGE",
)
REQUIRED_PROGRAMS = ("claude", "docker", "git")
HOST_SESSION_MARKS = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")
PROFILE_TIMEOUT_S = 60
PROFILE_FAILURES = (standin_profile.UnreadableFactError, OSError, ValueError)
TAIL_LINES = 40
TAIL_WIDTH = 400
LINE_LIMIT = 2000

PASS = "pass"
FAIL = "fail"
CODE = "code"
ENVIRONMENT = "environment"
UNDETERMINED = "undetermined"
EXIT_PASS = 0
EXIT_FAIL = 10
EXIT_USAGE = 20

_ENVIRONMENT_NEW_RUN = (new_run.NO_DATA_ROOT, new_run.FILE_SYSTEM)
_ENVIRONMENT_ERRORS = (turn_start.NO_CLAUDE, turn_start.NO_DATA_ROOT)
_ENVIRONMENT_CHECKS = (
    selfcheck_login.NO_CLAUDE,
    selfcheck_login.NOT_LOGGED_IN,
    selfcheck_login.LOGIN_UNREADABLE,
)
_SECRET_NAME = re.compile(r"TOKEN|KEY|SECRET|PASSWORD", re.IGNORECASE)
_UNSAFE = re.compile(r"[^A-Za-z0-9_=.:,-]")


class _Stop(Exception):
    def __init__(self, cause, signature, detail=None):
        super().__init__(signature)
        self.cause = cause
        self.signature = signature
        self.detail = detail


def instance_document(hw_profile, op, *, n_max, draws, tolerance, round_budget):
    """Return an ``instance.json`` document of one candidate per round for the two records.

    Its keys are the names :mod:`hilclaw.keys` derives, which raises
    :class:`hilclaw.keys.InvalidRecordError` for a record it refuses. The other
    values are put in as given and are not checked here.
    """
    return {
        "schema_version": 1,
        "hw_profile": {
            "key": keys.hw_profile_key(hw_profile).name,
            "record": hw_profile,
        },
        "op_signature": {"key": keys.op_signature_key(op).name, "record": op},
        "objective": {
            "objectives": [{"type": "latency_minimisation"}],
            "constraints": [],
        },
        "candidates_per_round": 1,
        "n_max": n_max,
        "draws": draws,
        "tolerance": tolerance,
        "round_budget": round_budget,
    }


def document(hw_profile):
    """Return the ``instance.json`` document of the nightly run for ``hw_profile``."""
    return instance_document(
        hw_profile,
        OP,
        n_max=N_MAX,
        draws=1,
        tolerance={"rtol": RTOL, "atol": ATOL_PER_K * OP["shape"]["k"]},
        round_budget=ROUND_BUDGET,
    )


def local_profile(image, profile=None):
    """Return the hw_profile record of the local ``cpu_standin`` with the toolchain of ``image``.

    ``profile`` is the reader, called with ``hw_source``, ``timeout_s`` and
    ``image`` (default :func:`hilclaw.standin_profile.local_record`). What it
    raises is passed on; :data:`PROFILE_FAILURES` are its failures of the machine.
    """
    reader = profile or standin_profile.local_record
    return reader("external", timeout_s=PROFILE_TIMEOUT_S, image=image)


def data_root(base, firing, started):
    """Return the data root of the firing ``firing`` under ``base`` that started at ``started``.

    ``<base>/data`` while the date of ``started`` in :data:`KST` is at most
    :data:`CASE_STORAGE_UNTIL`, else ``<firing>/data``.
    """
    if started.astimezone(KST).date() <= CASE_STORAGE_UNTIL:
        return base / "data"
    return firing / "data"


def classify(stage, told):
    """Return ``(cause, signature)`` for the outcome line ``told`` of ``stage``.

    ``stage`` is ``"new_run"`` or ``"turn_start"``; ``told`` is the parsed line,
    or anything that is no ``dict`` with a string ``outcome`` for a line that
    could not be read. Not meant for ``started`` and ``run_over``.
    """
    if not isinstance(told, dict) or not isinstance(told.get("outcome"), str):
        return CODE, f"{stage}/unreadable_outcome"
    outcome = told["outcome"]
    if stage == "new_run":
        cause = ENVIRONMENT if outcome in _ENVIRONMENT_NEW_RUN else CODE
        return cause, _signature(stage, outcome)
    if outcome == turn_start.FAILED_TURN:
        return UNDETERMINED, _signature(
            stage, outcome, f"exit_status={told.get('exit_status')}"
        )
    if outcome == turn_start.OPEN_STATE:
        return CODE, _signature(stage, outcome, told.get("reason"))
    if outcome == turn_start.ERROR:
        error = told.get("error")
        return (ENVIRONMENT if error in _ENVIRONMENT_ERRORS else CODE), _signature(
            stage, outcome, error
        )
    if outcome == turn_start.STOPPED_AT_CHECK:
        check = told.get("check")
        word = (
            check.get("outcome")
            if isinstance(check, dict)
            else f"check_fault={told.get('check_fault')}"
        )
        if word in _ENVIRONMENT_CHECKS:
            cause = ENVIRONMENT
        elif word == selfcheck_outcome.SESSION_FAILED:
            cause = UNDETERMINED
        else:
            cause = CODE
        return cause, _signature(stage, outcome, word)
    return CODE, _signature(stage, outcome)


def fire(
    base, *, data=None, environ=None, python=None, profile=None, openmp=None, now=None
):
    """Carry out one firing under the existing directory ``base`` and return its record.

    ``data`` is the existing directory to use as the data root, passed to the
    children as its absolute path, or ``None`` for :func:`data_root`;
    ``environ`` (default ``os.environ``) is the environment the children start
    from; ``python`` the command prefix that runs a module (default
    ``(sys.executable,)``); ``profile`` the hw_profile reader, called with
    ``hw_source``, ``timeout_s`` and ``image`` (default
    :func:`hilclaw.standin_profile.local_record`); ``openmp`` the check of the
    image, called with the image reference (default
    :func:`hilclaw.standin_openmp.check`); ``now`` a callable that returns the
    aware UTC start time. Writes the files the module docstring
    lists and returns the ``result.json`` record.
    """
    environ = dict(os.environ if environ is None else environ)
    python = tuple(python or (sys.executable,))
    profile = profile or standin_profile.local_record
    openmp = openmp or standin_openmp.check
    started = (now or _utc_now)()
    firing = Path(base) / started.strftime("%Y%m%dT%H%M%SZ")
    firing.mkdir()
    record = {
        "firing": firing.name,
        "commit": _commit(),
        "verdict": FAIL,
        "cause": None,
        "signature": None,
        "detail": None,
        "run_id": None,
        "steps": [],
    }
    tail_of = None
    with _locked(Path(base) / "nightly.lock") as held:
        try:
            if held is None:
                raise _Stop(
                    ENVIRONMENT, "prepare/no_posix_host", "this host has no fcntl"
                )
            if not held:
                raise _Stop(
                    ENVIRONMENT, "prepare/overlap", "another firing holds the lock"
                )
            data = (
                data_root(Path(base), firing, started)
                if data is None
                else Path(data).resolve()
            )
            env = _child_environment(environ, data)
            env[coder_runtime.ENV_LOG_DIR] = _coder_output(firing)
            _check_environment(env)
            _make_data_root(env, data)
            image = env[standin_image.ENV_IMAGE]
            hw_profile = _profile(profile, image)
            _check_openmp(openmp, image)
            given = firing / "instance.json"
            stated = document(hw_profile)
            commit = _source_commit()
            if commit is not None:
                stated["source_commit"] = commit
            given.write_text(json.dumps(stated, indent=2), encoding="utf-8")
            tail_of = firing / "new_run.stderr"
            told = _entry(record, "new_run", python, given, env, firing, tail_of)
            if not isinstance(told, dict) or told.get("outcome") != new_run.STARTED:
                raise _Stop(*classify("new_run", told))
            record["run_id"] = told.get("run_id")
            tail_of = firing / "turn_start.stderr"
            told = _entry(
                record, "turn_start", python, record["run_id"], env, firing, tail_of
            )
            if not isinstance(told, dict) or told.get("outcome") != turn_start.RUN_OVER:
                raise _Stop(*classify("turn_start", told))
            record["verdict"] = PASS
            tail_of = None
        except _Stop as stop:
            record.update(
                cause=stop.cause, signature=stop.signature, detail=stop.detail
            )
    (firing / "result.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    if record["verdict"] == FAIL:
        (firing / "issue-title.txt").write_text(
            f"nightly: {record['signature']}\n", encoding="utf-8"
        )
        (firing / "issue.md").write_text(
            issue_body(record, tail_of, environ), encoding="utf-8"
        )
    return record


def issue_body(record, tail_of, environ):
    """Return the issue body for the failed firing ``record``.

    ``tail_of`` names the standard-error file of the failing entry, or ``None``;
    ``environ`` gives the values that are replaced before anything is quoted.
    """
    lines = [
        f"nightly-report: {record['firing']}",
        f"signature: {record['signature']}",
        f"cause: {record['cause']}",
        "",
        f"- commit: `{record['commit']}`",
        f"- run id: `{record['run_id']}`",
    ]
    if record["detail"]:
        lines.append(f"- detail: {record['detail']}")
    for step in record["steps"]:
        line = json.dumps(step["line"])[:LINE_LIMIT]
        lines.append(
            f"- {step['stage']}: exit status {step['exit_status']}, line `{line}`"
        )
    tail = _tail(tail_of)
    if tail:
        lines += ["", "Last lines of standard error:", "", "```text", *tail, "```"]
    lines += [
        "",
        "Registered by the nightly routine (PROCESS/NIGHTLY.md); a regression signal only (D17).",
    ]
    return _redacted("\n".join(lines) + "\n", environ)


def main(argv=None):
    """Run the command line and return the exit status."""
    argv = sys.argv[1:] if argv is None else argv
    parsed = _arguments(argv)
    if parsed is None:
        _say({"verdict": "bad_usage", "reason": USAGE})
        return EXIT_USAGE
    record = fire(parsed[0], data=parsed[1])
    _say(
        {
            "verdict": record["verdict"],
            "signature": record["signature"],
            "cause": record["cause"],
            "firing": str(Path(argv[0]) / record["firing"]),
        }
    )
    return EXIT_PASS if record["verdict"] == PASS else EXIT_FAIL


def _arguments(argv):
    if len(argv) == 1:
        base, data = argv[0], None
    elif len(argv) == 3 and argv[1] == DATA_ROOT_OPTION:
        base, data = argv[0], argv[2]
    else:
        return None
    if not os.path.isdir(base):
        return None
    if data is not None and (not os.path.isdir(data) or _in_checkout(data)):
        return None
    return base, data


def _in_checkout(path):
    resolved = Path(path).resolve()
    checkout = REPOSITORY.resolve()
    return resolved == checkout or checkout in resolved.parents


def _source_commit():
    return source_commit.exact_commit(REPOSITORY, SOURCE_MARKER)


def _signature(stage, outcome, datum=None):
    parts = [stage, outcome] if datum is None else [stage, outcome, str(datum)]
    return "/".join(_UNSAFE.sub("_", part)[:80] for part in parts)


def _utc_now():
    return datetime.datetime.now(datetime.UTC)


def _commit():
    git = shutil.which("git")
    if git is None:
        return "unknown"
    done = subprocess.run(
        [git, "-C", str(REPOSITORY), "rev-parse", "HEAD"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
    )
    return (
        done.stdout.decode("ascii", "replace").strip()
        if done.returncode == 0
        else "unknown"
    )


@contextlib.contextmanager
def _locked(path):
    if fcntl is None:
        yield None
        return
    with open(path, "a", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            held = False
        else:
            held = True
        yield held


def _coder_output(firing):
    directory = firing / "coder-output"
    directory.mkdir(mode=0o700)
    return str(directory)


def _child_environment(environ, data):
    env = {
        name: value for name, value in environ.items() if name not in HOST_SESSION_MARKS
    }
    env["HILCLAW_DATA_REPO_LOCAL_PATH"] = str(data)
    env["HILCLAW_DATA_REPO_URL"] = DATA_REPO_URL
    given = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(REPOSITORY) + (os.pathsep + given if given else "")
    return env


def _check_environment(env):
    missing = [name for name in REQUIRED_VARIABLES if not env.get(name)]
    missing += [
        name
        for name in REQUIRED_PROGRAMS
        if shutil.which(name, path=env.get("PATH")) is None
    ]
    if missing:
        raise _Stop(ENVIRONMENT, "prepare/missing:" + ",".join(missing))


def _make_data_root(env, data):
    if (data / ".git").is_dir():
        return
    git = shutil.which("git", path=env.get("PATH"))
    done = subprocess.run(
        [git, "init", "-q", "-b", "main", str(data)],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        raise _Stop(
            ENVIRONMENT, "prepare/data_root", f"git init exited {done.returncode}"
        )


def _profile(profile, image):
    try:
        return local_profile(image, profile)
    except standin_profile.UnreadableFactError as e:
        raise _Stop(ENVIRONMENT, "prepare/hw_profile", _fact_detail(e)) from e
    except PROFILE_FAILURES as e:
        raise _Stop(ENVIRONMENT, "prepare/hw_profile", type(e).__name__) from e


def _fact_detail(error):
    message = " ".join(str(error).splitlines()).strip()
    name = type(error).__name__
    return f"{name}: {message}"[:TAIL_WIDTH] if message else name


def _check_openmp(openmp, image):
    failure = openmp(image)
    if failure is not None:
        raise _Stop(ENVIRONMENT, "prepare/no_openmp", standin_openmp.message(failure))


def _entry(record, stage, python, argument, env, firing, errors):
    with open(errors, "wb") as sink:
        done = subprocess.run(
            [*python, "-m", f"hilclaw.{stage}", str(argument)],
            cwd=firing,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=sink,
            check=False,
        )
    text = done.stdout.decode("utf-8", "replace")
    try:
        told = json.loads(text)
    except ValueError:
        told = None
    record["steps"].append(
        {
            "stage": stage,
            "exit_status": done.returncode,
            "line": told if told is not None else text[:LINE_LIMIT],
        }
    )
    return told


def _tail(path):
    if path is None or not path.is_file():
        return []
    text = path.read_bytes().decode("utf-8", "replace").replace("```", "'''")
    return [line[:TAIL_WIDTH] for line in text.splitlines()[-TAIL_LINES:]]


def _redacted(text, environ):
    secrets = sorted(
        (
            value
            for name, value in environ.items()
            if _SECRET_NAME.search(name) and len(value) >= 8
        ),
        key=len,
        reverse=True,
    )
    for value in secrets:
        text = text.replace(value, "[redacted]")
    home = str(Path.home())
    if len(home) > 1:
        text = text.replace(home, "~")
    return text


def _say(line):
    sys.stdout.write(json.dumps(line, separators=(",", ":")) + "\n")
    sys.stdout.flush()


if __name__ == "__main__":
    sys.exit(main())
