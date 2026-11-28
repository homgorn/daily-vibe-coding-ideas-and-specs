---
title: "Lightweight Contract Checker for Python"
description: "A Python library and CLI that lets developers annotate functions with preconditions, postconditions, and invariants using standard decorators, then validates..."
tags: ["vim", "education", "developer-tools", "programming languages", "fonts", "configuration", "verification", "python", "correctness"]
idea_id: 30
date: 2026-11-28
viability_score: 65
viability_confidence: 50
viability_basis: llm
status: draft
origin: research
---

# Lightweight Contract Checker for Python

> A Python library and CLI that lets developers annotate functions with preconditions, postconditions, and invariants using standard decorators, then validates them at runtime and optionally via static analysis, bringing formal verification practices to mainstream codebases.

## Metadata
- **Idea ID**: 30
- **Date**: 2026-11-28
- **Viability Score**: 65/100 (confidence: 50%)
- **Status**: spec
- **Origin**: research
- **Tags**: vim, education, developer-tools, programming languages, fonts, configuration, verification, python, correctness

## Problem

Formal verification remains inaccessible in mainstream programming languages despite strong demand for correctness guarantees [source:0]. Existing tools are fragmented, heavyweight, or require learning specialized languages, leaving Python developers without lightweight contract checking integrated into their workflow.

## Solution

A Python library and CLI that enables developers to annotate functions with preconditions, postconditions, and invariants using standard decorators. Contracts are validated at runtime with optional static analysis integration, bringing formal verification practices to mainstream Python codebases without requiring new syntax or toolchains.

## Target User

Python developers and teams building correctness-critical applications who want design-by-contract capabilities with minimal adoption friction. They value pytest integration, type checker compatibility, and zero-dependency runtime checking for production use.

## Key Features

- Decorator-based contract annotations (@pre, @post, @invariant) for functions and methods
- Runtime contract validation with clear violation messages
- Optional static analysis via type checker plugins (mypy, pyright)
- Pytest plugin for contract-aware test generation and reporting
- CLI for batch checking, documentation generation, and CI integration
- Zero external dependencies for core runtime checking

## Tech Stack & Architecture

Python 3.10+ runtime with decorator-based contract annotation using standard library `functools.wraps` and `inspect` for signature introspection. Runtime checker evaluates preconditions, postconditions, and invariants as callable predicates with access to function arguments and return values. Optional static analysis layer integrates with mypy/pyright via stub files and type guard plugins to emit warnings at type-check time. CLI built with `click` or `typer` for project scanning, violation reporting, and pytest plugin registration. Test integration via pytest hooks to treat contract failures as test failures. No external dependencies beyond Python standard library for core runtime; static analysis extras require `mypy` or `pyright` installed in environment. Architecture follows single-package layout with `contracts/` module for decorators, `checker/` for runtime engine, `static/` for type-checker plugins, and `cli/` for commands. The need for accessible formal verification in mainstream languages motivates this lightweight approach [source:0].

## Data Model

Core entities: `Contract` (abstract base) with subclasses `Precondition`, `Postcondition`, `Invariant` each holding a predicate callable, source location (file, line), and optional error message template. `FunctionContractSet` maps qualified function name to ordered lists of pre/post/invariant contracts extracted from decorators at import time. `Violation` records contract type, function name, argument binding dict, predicate source code, and formatted message for reporting. `CheckResult` aggregates violations per function call with pass/fail status. Static analysis emits `StaticFinding` with severity, location, and suggested fix. Configuration model `ContractConfig` holds global toggles: `enabled` (bool), `raise_on_violation` (bool), `check_invariants_on_entry_exit` (bool), `static_analysis` (bool), and per-module include/exclude patterns. All models use `dataclasses` with `frozen=True` for immutability and `__slots__` for memory efficiency. Serialization to JSON for CI reports uses `dataclasses.asdict`. Unknown: exact schema for type-checker plugin communication.

## API / Interfaces

The library exposes a decorator-based API for annotating functions with contracts. Core decorators include `@require` for preconditions, `@ensure` for postconditions, and `@invariant` for class-level invariants, mirroring patterns from existing libraries like icontract and deal [source:0]. Each decorator accepts a callable predicate receiving function arguments (and return value for postconditions) and raises `ContractViolationError` on failure. A `@contract` composite decorator combines multiple clauses. The runtime checker integrates with `pytest` via a plugin that treats violations as test failures, and emits structured JSON output for CI pipelines. Static analysis hooks provide type-stub annotations (`.pyi`) and a `mypy` plugin that infers `Precondition`, `Postcondition` types for basic linting. The CLI entry point `contract-check` supports `verify` (run-time check on a module), `stub` (generate type stubs), and `report` (summarize violations). Configuration via `pyproject.toml` controls enforcement mode (`warn`, `error`, `off`), excluded paths, and custom exception hierarchy. All public APIs are typed with `typing_extensions` for Python 3.9+ compatibility.

## UI/UX Requirements

The CLI follows POSIX conventions: exit code 0 on success, 1 on contract violation, 2 on usage error. Output defaults to human-readable colored text (using `rich` if available) with file:line references, predicate source snippet, and offending values; `--json` emits machine-parseable records for IDE integration. Verbosity flags `-q`/`--quiet`, `-v`/`--verbose`, `-vv`/`--debug` control detail level. The `pytest` plugin adds a `--contracts` flag that auto-discovers decorated functions and runs them as parametrized tests, showing standard pytest tracebacks. Editor integration targets VS Code (via Language Server Protocol) and PyCharm (via external linter API) to surface violations as inline diagnostics without re-running tests. Documentation provides a 5-minute quickstart: install, add one decorator, run `contract-check verify`. Error messages include actionable suggestions (e.g., "Did you mean `x > 0`?" for common predicate typos). No telemetry or network calls; all operations are local and deterministic.

## Monetization

The source materials do not provide direct information about monetization strategies for a Python contract checker. However, the article on the need for a formally verifiable mainstream programming language [source:1] suggests demand for verification tools, which could support a freemium or enterprise licensing model. Specific pricing, tiers, or revenue projections are unknown.

## Risks & Mitigation

The sources do not detail risks for this specific project. The article on formally verifiable languages [source:1] implies a gap in mainstream tooling, but competition from existing libraries (icontract, deal) is noted in the idea's viability assessment, which is not a provided source. Technical risks such as runtime overhead, static analysis integration complexity, and adoption barriers are unknown based on the given sources.

## Launch Checklist

No launch checklist information is present in the source materials. Typical MVP steps (core decorator implementation, runtime checker, pytest plugin, type stubs, documentation, CI/CD, PyPI release) are not covered. The Vim manual [source:2] and Intel font [source:3] are unrelated to Python library launches.

## Cited Sources

1. https://blainehansen.me/post/mainstream-verifiable-language/ [source:1]
2. http://themouseless.dev/vim/ [source:2]
3. https://github.com/intel/intel-one-mono [source:3]

## Launch Commands (Copy to IDE)

### Claude Code
```bash
claude -p "$(cat SPEC.md)"
```

### OpenCode
```bash
opencode run "$(cat SPEC.md)"
```

### Codex CLI
```bash
codex exec "$(cat SPEC.md)"
```

### Cursor
```bash
cursor agent -p "$(cat SPEC.md)"
```

### Antigravity
```bash
antigravity run "$(cat SPEC.md)"
```

---
*Generated by Daily Vibe Coding Engine — 2026-11-28*
