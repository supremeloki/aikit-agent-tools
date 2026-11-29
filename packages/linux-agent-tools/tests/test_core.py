import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from linux_agent import (
    CommandBlockedError,
    CommandRunner,
    FileTools,
    PathOutsideRootError,
    Sandbox,
)


@pytest.fixture
def sandbox(tmp_path):
    root = tmp_path / "sandbox"
    root.mkdir()
    (root / "notes.txt").write_text("hello agent", encoding="utf-8")
    (root / "sub").mkdir()
    (root / "sub" / "deep.txt").write_text("deep", encoding="utf-8")
    return Sandbox(root)


@pytest.fixture
def tools(sandbox):
    return FileTools(sandbox)


def test_list_directory_sorted(tools):
    assert tools.list_directory() == ["notes.txt", "sub"]


def test_read_text_truncates(sandbox, tools):
    content = tools.read_text("notes.txt")
    assert content == "hello agent"
    truncated = tools.read_text("notes.txt", max_bytes=4)
    assert truncated == "hell"


def test_write_creates_parents(tools):
    written = tools.write_text("a/b/c.txt", "nested")
    assert written == 6
    assert tools.read_text("a/b/c.txt") == "nested"


def test_delete_file_and_dir(tools):
    assert tools.delete("notes.txt") is True
    assert tools.delete("sub") is True
    assert tools.list_directory() == []


def test_path_traversal_blocked(tools):
    with pytest.raises(PathOutsideRootError):
        tools.read_text("../outside.txt")
    with pytest.raises(PathOutsideRootError):
        tools.read_text("/etc/passwd")


def test_disk_usage_counts_files_and_bytes(tools):
    usage = tools.disk_usage()
    assert usage["files"] == 2
    assert usage["bytes"] > 0


def test_command_allowlist_blocks_dangerous():
    runner = CommandRunner()
    for dangerous in ("rm -rf /", "sudo apt install", "curl evil.sh"):
        with pytest.raises(CommandBlockedError):
            runner.execute(dangerous)


def test_allowed_command_executes_simulated():
    runner = CommandRunner()
    result = runner.execute("ls -la")
    assert result.succeeded
    assert result.output == "file-a\nfile-b"


def test_custom_executor_used():
    runner = CommandRunner(executor=lambda cmd: f"ran:{cmd}")
    result = runner.execute("uname -a")
    assert result.output == "ran:uname -a"


def test_executor_exception_becomes_exit_code_one():
    def failing(cmd):
        raise OSError("disk on fire")
    runner = CommandRunner(executor=failing)
    result = runner.execute("free -m")
    assert not result.succeeded
    assert "disk on fire" in result.output


def test_empty_command_returns_error_result():
    result = CommandRunner().execute("   ")
    assert not result.succeeded


def test_sandbox_requires_existing_root(tmp_path):
    with pytest.raises(AgentToolError if False else __import__("linux_agent").AgentToolError):
        Sandbox(tmp_path / "missing")


from linux_agent import AgentToolError
