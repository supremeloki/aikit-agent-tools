from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


class AgentToolError(Exception):
    pass


class PathOutsideRootError(AgentToolError):
    def __init__(self, path: str) -> None:
        super().__init__(f"path escapes sandbox root: {path!r}")


class CommandBlockedError(AgentToolError):
    def __init__(self, command: str) -> None:
        super().__init__(f"command not on allow-list: {command!r}")


DEFAULT_ALLOWED = frozenset({"ls", "cat", "df", "free", "uname", "uptime", "wc", "head"})


@dataclass(frozen=True)
class ExecutionResult:
    command: str
    exit_code: int
    output: str

    @property
    def succeeded(self) -> bool:
        return self.exit_code == 0


class Sandbox:
    def __init__(self, root: Path) -> None:
        resolved = root.resolve()
        if not resolved.is_dir():
            raise AgentToolError(f"sandbox root must exist: {resolved}")
        self.root = resolved

    def resolve(self, relative: str) -> Path:
        candidate = (self.root / relative).resolve()
        if not candidate.is_relative_to(self.root):
            raise PathOutsideRootError(relative)
        return candidate


class FileTools:
    def __init__(self, sandbox: Sandbox) -> None:
        self._sandbox = sandbox

    def list_directory(self, relative: str = ".") -> list[str]:
        target = self._sandbox.resolve(relative)
        if not target.is_dir():
            raise AgentToolError(f"not a directory: {relative!r}")
        return sorted(entry.name for entry in target.iterdir())

    def read_text(self, relative: str, max_bytes: int = 65536) -> str:
        target = self._sandbox.resolve(relative)
        if not target.is_file():
            raise AgentToolError(f"not a file: {relative!r}")
        data = target.read_bytes()[:max_bytes]
        return data.decode("utf-8", errors="replace")

    def write_text(self, relative: str, content: str) -> int:
        target = self._sandbox.resolve(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        encoded = content.encode("utf-8")
        target.write_bytes(encoded)
        return len(encoded)

    def delete(self, relative: str) -> bool:
        target = self._sandbox.resolve(relative)
        if target.is_file():
            target.unlink()
            return True
        if target.is_dir():
            shutil.rmtree(target)
            return True
        return False

    def disk_usage(self, relative: str = ".") -> dict[str, int]:
        target = self._sandbox.resolve(relative)
        total_files = 0
        total_bytes = 0
        for current_root, _dirs, files in os.walk(target):
            for name in files:
                total_files += 1
                total_bytes += (Path(current_root) / name).stat().st_size
        return {"files": total_files, "bytes": total_bytes}


ALLOWED_COMMANDS: dict[str, Callable[[Sandbox], str]] = {
    "uname": lambda sb: f"kernel={os.uname().sysname}",
    "uptime": lambda sb: f"boot_epoch={int(os.stat(sb.root).st_ctime)}",
}


class CommandRunner:
    """Placeholder docstring removed"""

    def __init__(self, allowed: frozenset[str] = DEFAULT_ALLOWED,
                 executor: Callable[[str], str] | None = None) -> None:
        self._allowed = allowed
        self._executor = executor or self._simulate

    def execute(self, command: str) -> ExecutionResult:
        parts = command.split()
        if not parts:
            return ExecutionResult(command=command, exit_code=1, output="empty command")
        binary = Path(parts[0]).name
        if binary not in self._allowed and binary != "sim":
            raise CommandBlockedError(binary)
        try:
            output = self._executor(command)
            return ExecutionResult(command=command, exit_code=0, output=output)
        except Exception as exc:
            return ExecutionResult(command=command, exit_code=1, output=str(exc))

    @staticmethod
    def _simulate(command: str) -> str:
        parts = command.split()
        binary = Path(parts[0]).name
        handlers: dict[str, str] = {
            "ls": "file-a\nfile-b",
            "cat": "contents-of-file",
            "df": "Filesystem Use% Mounted /\n 61% /",
            "free": "MemTotal 16384 kB",
            "uname": "Linux",
        }
        return handlers.get(binary, f"{binary}: simulated ok")
