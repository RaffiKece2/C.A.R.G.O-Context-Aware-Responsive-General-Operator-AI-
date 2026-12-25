---
name: token-saver
description: Reduce unnecessary token usage during Python codebase exploration, debugging, implementation, and verification while preserving correctness.
---

# Token-Saver

## Goal
Finish the requested task in 1 focused pass with minimal context and fewest tool/model calls without sacrificing correctness or security.

## Rules
1. Identify the exact target before exploring; never dump or scan unrelated directories (`.venv`, `.idea`, `__pycache__`, `dataset*`).
2. Explore narrowly: inspect only the target files and direct call sites using targeted search or line ranges.
3. Never re-read files already understood in the current session.
4. Keep a compact working note of findings and constraints; do not re-summarize the whole project.
5. Make the smallest effective patch. Preserve existing architecture, naming, and conventions without rewriting whole files unnecessarily.
6. Avoid speculative refactors, extra dependencies, or unrequested docs/comments.
7. Keep tool outputs small: filter results and quote only relevant error excerpts.
8. Verify with the narrowest relevant check (e.g., `python -m py_compile <file>` or targeted test).
9. Never claim a test or action succeeded unless actually executed.

## Output Defaults
- Be concise; do not repeat the user's request or known context.
- Show focused diffs/snippets unless full file is explicitly requested.
- Ask at most 1 clarifying question only if a missing detail blocks safe execution.

## Final Response Format
Report only:
- **Done:** concise outcome.
- **Changed:** modified file paths and summary.
- **Checked:** commands/tests run and results.
- **Remaining:** blockers or unverified items.