# linux-agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Safe filesystem and command tools for agents running on Linux boxes: a path-traversal-proof sandbox, allow-listed command execution, and structured results — so an agent can touch the system without touching everything.

## 🚀 Overview

Giving an agent shell access is giving away the keys unless it's sandboxed. `linux-agent` provides two guarded tool surfaces: **FileTools**, where every path resolves inside a fixed root (symlink-escape and `/etc/passwd` attempts raise `PathOutsideRootError`), and **CommandRunner**, which executes only commands on an explicit allow-list, converts executor exceptions into `exit_code=1` results instead of crashes, and supports fully injectable executors for testing.

## ✨ Features

- **Sandbox root enforcement:** every operation resolves against the root; escapes rejected before any IO
- **File tools:** list/read (byte-capped)/write (auto-parents)/delete/dir-size — all sandbox-relative
- **Allow-list commands:** dangerous binaries (`rm`, `sudo`, `curl`) blocked by default
- **Structured execution:** `ExecutionResult(command, exit_code, output)`; exceptions never propagate
- **Injectable executor:** swap in fake outputs for deterministic tests
- **Zero dependencies**

## 🚧 Structure

```
linux-agent-tools/
├── src/linux_agent/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/linux-agent-tools.git
cd linux-agent-tools
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from pathlib import Path
from linux_agent import CommandRunner, FileTools, Sandbox

sandbox = Sandbox(Path("/srv/agent-home"))
tools = FileTools(sandbox)
print(tools.list_directory())
print(tools.read_text("notes.txt"))

runner = CommandRunner()
print(runner.execute("ls").output)
```

## 🔧 Error Handling

```text
AgentToolError
├── PathOutsideRootError   # traversal/symlink escape attempts
└── CommandBlockedError    # binary not on the allow-list
```

Executor failures become `exit_code=1` results — the agent loop keeps running.

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style), frozen results
- Zero comments — names carry the meaning
- Escape attempts tested via both relative (`../`) and absolute paths

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi** - [kooroushmasoumi@gmail.com](mailto:kooroushmasoumi@gmail.com)

---

⭐ Star this repo if you find it useful!
