import subprocess

import pytest
from test_llm_eval_record import git, isolated_git  # noqa: F401

from hilclaw import run_commit, source_commit

MARKER = "pkg/__init__.py"


def checkout(root, object_format=None):
    if object_format is None:
        git(root, "init", "-q", "-b", "main")
    else:
        git(root, "init", "-q", "-b", "main", f"--object-format={object_format}")
    (root / "pkg").mkdir()
    (root / MARKER).write_text("x = 1\n", encoding="utf-8")
    (root / "notes.md").write_text("notes\n", encoding="utf-8")
    (root / ".gitignore").write_text("cache/\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "source")
    return git(root, "rev-parse", "HEAD").decode().strip()


def ended(returncode, stdout=b""):
    return subprocess.CompletedProcess([], returncode, stdout=stdout, stderr=b"")


def test_a_clean_checkout_is_its_head(tmp_path):
    commit = checkout(tmp_path)
    assert len(commit) == 40
    assert source_commit.exact_commit(tmp_path, MARKER) == commit


def test_a_clean_sha256_checkout_is_its_64_character_head(tmp_path):
    try:
        commit = checkout(tmp_path, "sha256")
    except subprocess.CalledProcessError:
        pytest.skip("this git has no sha256 object format")
    assert len(commit) == 64
    assert source_commit.exact_commit(tmp_path, MARKER) == commit


def test_a_file_git_ignores_does_not_count(tmp_path):
    commit = checkout(tmp_path)
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "x.pyc").write_bytes(b"\0")
    assert source_commit.exact_commit(tmp_path, MARKER) == commit


@pytest.mark.parametrize(
    "change",
    ["edit_marker", "edit_other", "untracked", "staged", "removed"],
)
def test_a_changed_checkout_is_no_commit(tmp_path, change):
    checkout(tmp_path)
    if change == "edit_marker":
        (tmp_path / MARKER).write_text("x = 2\n", encoding="utf-8")
    elif change == "edit_other":
        (tmp_path / "notes.md").write_text("changed\n", encoding="utf-8")
    elif change == "untracked":
        (tmp_path / "pkg" / "new.py").write_text("y = 1\n", encoding="utf-8")
    elif change == "staged":
        (tmp_path / "added.md").write_text("added\n", encoding="utf-8")
        git(tmp_path, "add", "added.md")
    else:
        (tmp_path / "notes.md").unlink()
    assert source_commit.exact_commit(tmp_path, MARKER) is None


def test_only_the_given_directory_counts(tmp_path):
    commit = checkout(tmp_path)
    (tmp_path / "elsewhere.md").write_text("untracked\n", encoding="utf-8")
    assert source_commit.exact_commit(tmp_path / "pkg", "__init__.py") == commit
    assert source_commit.exact_commit(tmp_path, MARKER) is None


def test_an_untracked_marker_is_no_commit(tmp_path):
    checkout(tmp_path)
    (tmp_path / ".gitignore").write_text("cache/\ncopy/\n", encoding="utf-8")
    git(tmp_path, "commit", "-q", "-am", "ignore the copy")
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    assert source_commit.exact_commit(tmp_path, MARKER) is not None
    assert source_commit.exact_commit(copy, "__init__.py") is None
    assert source_commit.exact_commit(tmp_path, "pkg/absent.py") is None


def test_no_checkout_or_no_commit_is_no_commit(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert source_commit.exact_commit(tmp_path, MARKER) is None
    git(tmp_path, "init", "-q", "-b", "main")
    assert source_commit.exact_commit(tmp_path, MARKER) is None


def test_git_that_cannot_run_is_no_commit(tmp_path, monkeypatch):
    def fails(*arguments, **options):
        raise source_commit.GitNotRunError("no git")

    monkeypatch.setattr(source_commit, "_git", fails)
    assert source_commit.exact_commit(tmp_path, MARKER) is None


def test_a_missing_git_program_is_no_commit(tmp_path, monkeypatch):
    checkout(tmp_path)
    monkeypatch.setattr(run_commit, "GIT", str(tmp_path / "no-such-git"))
    assert source_commit.exact_commit(tmp_path, MARKER) is None


@pytest.mark.parametrize("failing", [0, 1, 2])
def test_a_failing_git_call_is_no_commit(tmp_path, monkeypatch, failing):
    calls = []

    def answers(directory, *arguments):
        calls.append(arguments)
        if len(calls) - 1 == failing:
            return ended(128)
        return ended(0, b"a" * 40 + b"\n" if len(calls) == 1 else b"")

    monkeypatch.setattr(source_commit, "_git", answers)
    assert source_commit.exact_commit(tmp_path, MARKER) is None
    assert len(calls) == 3


@pytest.mark.parametrize(
    "said", [b"HEAD\n", b"A" * 40 + b"\n", b"a" * 39 + b"\n", b"a" * 41 + b"\n", b""]
)
def test_an_answer_of_another_form_is_no_commit(tmp_path, monkeypatch, said):
    answers = iter([ended(0, said), ended(0), ended(0)])
    monkeypatch.setattr(source_commit, "_git", lambda *a: next(answers))
    assert source_commit.exact_commit(tmp_path, MARKER) is None


def test_the_calls_ask_git_about_the_directory_and_the_marker(tmp_path, monkeypatch):
    seen = []

    def answers(directory, *arguments):
        seen.append((directory, arguments))
        return ended(0, b"b" * 40 + b"\n" if len(seen) == 1 else b"")

    monkeypatch.setattr(source_commit, "_git", answers)
    assert source_commit.exact_commit(tmp_path, MARKER) == "b" * 40
    assert seen == [
        (tmp_path, ("rev-parse", "--verify", "-q", "HEAD^{commit}")),
        (tmp_path, ("ls-files", "--error-unmatch", "--", MARKER)),
        (
            tmp_path,
            ("status", "--porcelain", "--untracked-files=normal", "--", "."),
        ),
    ]
