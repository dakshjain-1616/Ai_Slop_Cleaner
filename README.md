<div align="center">

# slop-cleaner

**AST-powered dead-import remover, complexity detector, and code-quality tool**  
for Python · TypeScript · CI pipelines

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776ab?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-supported-3178c6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![tree-sitter](https://img.shields.io/badge/tree--sitter-AST%20powered-orange?style=flat-square)](https://tree-sitter.github.io)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
[![VS Code Extension](https://img.shields.io/badge/VS%20Code-NEO%20Extension-007ACC?style=flat-square&logo=visualstudiocode&logoColor=white)](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo)

---

> **Built with [NEO](https://heyneo.com) — Your fully autonomous AI Agent**  
> NEO planned, coded, debugged, and iterated this entire tool end-to-end.

[![Try NEO on VS Code](https://img.shields.io/badge/Try%20NEO-VS%20Code%20Extension-007ACC?style=for-the-badge&logo=visualstudiocode&logoColor=white)](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo)

</div>

---

<img src="assets/pipeline.svg" alt="slop-cleaner 5-phase pipeline" width="100%"/>

---

## What is slop-cleaner?

`slop-cleaner` is a CLI tool that automatically detects and removes code **slop** — the accumulated clutter that builds up in every codebase over time:

- **Unused imports** left behind after refactors
- **Dead functions and classes** that no longer get called
- **Over-complex functions** with high cyclomatic complexity

It uses **tree-sitter AST analysis** (not regex) so it never removes an import that appears in a docstring or string annotation. Every patch is **atomic** — backed up before writing, rolled back automatically if your test suite fails.

---

## Infographics

<img src="assets/features.svg" alt="What slop-cleaner detects and fixes" width="100%"/>

<br/>

<img src="assets/before-after.svg" alt="Before and after code transformation" width="100%"/>

---

## Installation

```bash
git clone https://github.com/your-org/slop-cleaner
cd slop-cleaner

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate      # macOS / Linux
# .venv\Scripts\activate       # Windows

# Install the tool and its dependencies
pip install -e .
```

This registers two CLI commands: **`slop-audit`** and **`slop-clean`**.

> **Note — modern Linux (Ubuntu 23.04 +, Debian 12 +):** system Python blocks global
> `pip install`. Always use a virtual environment as shown above, or use
> `pipx install .` to install the CLI tools globally without a venv.

**Dependencies** (installed automatically via `pyproject.toml`):
```
tree-sitter>=0.25  tree-sitter-python>=0.23  tree-sitter-typescript>=0.23  rich>=13
```

**Run the test suite:**
```bash
pip install -e ".[test]"   # adds pytest + pytest-cov
pytest                     # runs tests/test_parsers.py (22 tests)
```

---

## Quick start

```bash
# Audit a project — report issues, exit 1 if any found (CI-friendly)
slop-audit path/to/project/

# Audit a single file
slop-audit src/services/user_service.py

# Full clean — audit, fix, verify tests, generate docs
slop-clean path/to/project/

# Dry run — show what would change without touching files
slop-clean path/to/project/ --dry-run

# Write audit JSON for tooling integration
slop-audit path/to/project/ --output report.json
```

---

## Commands

### `slop-audit`

Scans a file or directory and prints a table of all issues found.

```
slop-audit <target> [--output JSON] [--threshold N] [--verbose]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--output` | — | Write full audit JSON to this path |
| `--threshold` | `10` | Cyclomatic complexity threshold |
| `--verbose` | off | Print full issue table |

**Exit codes:** `0` = clean · `1` = issues found — perfect for CI gates.

### `slop-clean`

Runs the full 5-phase pipeline on a target project.

```
slop-clean <target> [--output DIR] [--threshold N] [--dry-run] [--verbose]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--output` | `./slop-output` | Directory for generated reports |
| `--threshold` | `10` | Cyclomatic complexity threshold |
| `--dry-run` | off | Show patches without applying them |
| `--verbose` | off | Print per-issue table and patch detail |

**Exit codes:** `0` = success · `1` = rollback was triggered.

---

## Pipeline — 5 phases

| # | Phase | What it does |
|---|-------|-------------|
| 1 | **Audit** | Parses every `.py` / `.ts` / `.tsx` file with tree-sitter. Collects unused imports (HIGH confidence) and high-complexity functions (MEDIUM). |
| 2 | **Analyze** | Builds a call graph across all symbols. Identifies dead code — defined but never called. |
| 3 | **Clean** | Applies HIGH-confidence patches atomically. Handles single-line and multi-line `from X import (...)` blocks. Backs up each file before writing. |
| 4 | **Verify** | Runs your test suite (`pytest`). On any failure, rolls back every patched file to its backup. |
| 5 | **Document** | Generates `ARCHITECTURE.md` (file tree + Mermaid call graph), `FUNCTION_MAP.md` (all symbols + complexity), `SLOP_REPORT.md` (summary + issue list). |

---

## What gets fixed automatically vs. flagged

| Issue | Confidence | Auto-fixed? |
|-------|-----------|-------------|
| `import os` — unused | HIGH | ✅ Removed |
| `from X import A, B` — only `A` unused | HIGH | ✅ Rewritten to `from X import B` |
| Multi-line `from X import (\n  A,\n  B\n)` — `B` unused | HIGH | ✅ Line surgically deleted |
| Dead function `_old_helper()` | MEDIUM | ❌ Flagged in report |
| Cyclomatic complexity > 10 | MEDIUM | ❌ Flagged for manual refactor |

---

## Edge cases handled

| Pattern | Behaviour |
|---------|-----------|
| `def f(x: "MyClass")` — string annotation | `MyClass` counted as used · import preserved |
| `import json as j` — aliased import | Tracks alias `j`, not `json` |
| `@wraps(func)` — decorator | `wraps` correctly treated as used |
| Multi-line `from X import (...)` | Per-name line tracking; only unused lines removed |
| Identifiers inside docstrings | AST walk never matches string literal content |
| Tests fail after patching | Every backup file restored · exit code 1 |

---

## Generated output

After `slop-clean` runs, the `--output` directory contains:

```
slop-output/
├── ARCHITECTURE.md   — file tree + Mermaid dependency graph
├── FUNCTION_MAP.md   — every symbol with start line and complexity score
└── SLOP_REPORT.md    — issue summary, patches applied, dead-code candidates
```

---

## Examples

Two sample projects in `examples/` let you try the tool immediately after cloning:

```bash
# Audit only (no test verification needed)
slop-audit examples/todo_app/ --verbose
slop-audit examples/event_pipeline/ --verbose

# Full clean — includes test verification, safe to run (dry-run shown first)
slop-clean examples/todo_app/ --dry-run
slop-clean examples/todo_app/
```

To run the example test suites directly, `cd` into the project first so
their imports resolve correctly:

```bash
cd examples/todo_app && pytest tests/ -v
cd examples/event_pipeline && pytest tests/ -v
```

---

## CI integration

```yaml
# .github/workflows/quality.yml
jobs:
  slop-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .
      - run: slop-audit src/ --threshold 12
```

`slop-audit` exits `1` if any issues are found, failing the workflow step.

---

## Project structure

```
slop-cleaner/
├── cli/
│   └── main.py               — entry points + rich-formatted output
├── engines/
│   ├── auditor.py            — Phase 1 · AST-based issue detection
│   ├── analyzer.py           — Phase 2 · call-graph + dead-code finder
│   ├── cleaner.py            — Phase 3 · atomic patch application
│   ├── verifier.py           — Phase 4 · pytest runner + rollback
│   └── documenter.py         — Phase 5 · Markdown report generator
├── parsers/
│   ├── python_parser.py      — tree-sitter Python wrapper
│   └── typescript_parser.py  — tree-sitter TypeScript/TSX wrapper
├── examples/
│   ├── todo_app/             — sample Python app (intentional slop)
│   └── event_pipeline/       — sample project (tricky import patterns)
├── assets/
│   ├── pipeline.svg          — 5-phase flow diagram
│   ├── features.svg          — feature overview infographic
│   └── before-after.svg      — code transformation visual
└── tests/
    └── test_parsers.py
```

---

<div align="center">

## Built with NEO

This tool was **designed, built, debugged, and refined entirely by [NEO](https://heyneo.com)** —  
an autonomous AI Agent that writes, runs, and iterates on real code without hand-holding.

Every engine, every edge-case fix, every SVG in this README was produced by NEO in a single session.

[![NEO — Autonomous AI Agent](https://img.shields.io/badge/Built%20with-NEO%20Autonomous%20AI-6C63FF?style=for-the-badge)](https://heyneo.com)
&nbsp;
[![NEO on VS Code](https://img.shields.io/badge/NEO-VS%20Code%20Extension-007ACC?style=for-the-badge&logo=visualstudiocode&logoColor=white)](https://marketplace.visualstudio.com/items?itemName=NeoResearchInc.heyneo)

</div>

---

## License

MIT — do whatever you want with it.
