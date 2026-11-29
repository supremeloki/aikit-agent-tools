# aikit-agent-tools

Agent loop and safety: tool schemas, ReAct runtime, plugin hooks, state machine, memory tiers and sandboxed filesystem tools.

6 packages, one repository, one CI, one license. Every package keeps its own `src/` layout, its own tests and its own `pyproject.toml`, so any of them still installs and runs on its own. Importing them side by side is the first step: shared helpers and a common release come next.

Why one repo instead of 6: a dozen separate repositories of one module each gave no shared tests, no CI and no release. Side by side, the suite runs in one job and a change in one package can be tested against the rest.

## Packages

| Package | What it does | Python LOC | Tests |
|---|---|---:|---|
| [`agent-runtime-lite`](packages/agent-runtime-lite) | A lightweight agent runtime: tool registry with fail-safe execution, pluggable step planners, and ReAct-style loops with full run traces — the executi | 308 | pass |
| [`conversation-state-machine`](packages/conversation-state-machine) | Explicit state machine for conversational agents: typed states and events, a transition table, per-event hooks, full transition history, and session t | 316 | pass |
| [`linux-agent-tools`](packages/linux-agent-tools) | Safe filesystem and command tools for agents running on Linux boxes: a path-traversal-proof sandbox, allow-listed command execution, and structured re | 262 | pass |
| [`memory-management-layer`](packages/memory-management-layer) | A three-tier agent memory system: working window, episodic store with importance eviction, and semantic long-term memory with access-based promotion — | 355 | pass |
| [`plugin-runtime-engine`](packages/plugin-runtime-engine) | An extension runtime for composable systems: declare plugins as classes with capabilities, dependencies, and hook subscriptions — the runtime resolves | 362 | pass |
| [`tool-schema-builder`](packages/tool-schema-builder) | Declarative tool schemas for LLM function calling: fluent builder, OpenAI-format export, strict argument validation, and automatic schema inference fr | 351 | pass |

## Run everything

```bash
make test
```

## Run one package

```bash
PYTHONPATH=packages/<name>/src python -m pytest -q packages/<name>/tests
```

## Layout

```
packages/<name>/
  pyproject.toml
  README.md
  src/<package>/
  tests/
```

Local suite at merge time: 6 of 6 packages passing on Python 3.15, Windows.

Every package is dependency-light on purpose: the standard library carries most of it, and `duckdb` is the only heavier one.

## License

MIT, see [LICENSE](LICENSE).
