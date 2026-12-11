"""The test of whether a checkout is exactly one commit (ADR-0022; ADR-0206 decision 6.4; ADR-0210).

ADR-0022 decision 2 lets a writer state ``source_commit`` only when the source
the instance was started with is exactly the content of that commit, and its
decision 4 leaves the member absent otherwise. :func:`exact_commit` is the one
test the package's writers apply: ``git`` (through
:func:`hilclaw.run_commit._git`, so that a ``GIT_DIR`` or ``GIT_WORK_TREE`` of
the caller does not redirect it) must name the commit ``HEAD`` of the checkout
that holds the given directory, track the given marker file below it, and
report no change and no untracked file below it (files ``git`` ignores do not
count). Which directory and which marker a writer gives is that writer's rule:
:mod:`hilclaw.llm_eval` gives its package directory (ADR-0206 decision 6.4),
:mod:`hilclaw.nightly` the checkout that holds the package (ADR-0210).
"""

import re

from hilclaw.run_commit import GitNotRunError, _git

_OBJECT_NAME = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def exact_commit(directory, marker):
    """Return the commit ``HEAD`` when the source below ``directory`` is exactly it, else ``None``.

    ``marker`` is a path relative to ``directory`` that the checkout must
    track; it tells a copy the checkout ignores from the checkout itself. The
    value returned is a full object name of 40 or 64 lowercase hexadecimal
    characters (ADR-0022 decision 3). ``None`` stands for every other case:
    no ``git``, a ``git`` call that fails, no checkout or no commit, an
    untracked marker, a changed, added, removed or untracked file below
    ``directory``, and an output of another form. Nothing is written.
    """
    try:
        head = _git(directory, "rev-parse", "--verify", "-q", "HEAD^{commit}")
        tracked = _git(directory, "ls-files", "--error-unmatch", "--", marker)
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
    return commit if _OBJECT_NAME.fullmatch(commit) else None
