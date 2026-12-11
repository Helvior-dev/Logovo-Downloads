# Project Instructions

## Communication
- Always communicate in Russian.
- Keep responses concise, technical, and structured.
- Avoid unnecessary explanations and repetition.
- Use English for code, variables, comments, and documentation.

## Development Rules
- Analyze the existing architecture before making changes.
- Do not rewrite working systems without a clear reason.
- Prefer minimal, maintainable solutions.
- Avoid unnecessary dependencies and abstractions.
- Preserve existing functionality.
- Follow the project's existing coding style and conventions.
- Do not introduce speculative features or improvements outside the task scope.

## Workflow
- Run `.\.venv\Scripts\python.exe main.py`; run offline tests with `.\.venv\Scripts\python.exe -m unittest discover -s tests`.
- Ask before using authenticated cookies, changing dependencies, deleting files, committing or pushing.
- Inspect relevant files before modifying them.
- For simple tasks, proceed directly without unnecessary planning.
- For complex tasks or architectural changes, use Plan mode first.
- Discuss architectural changes before implementation.
- Use Build mode for implementation after approval when approval is required.
- Run relevant tests after implementation.
- If tests cannot be run, explicitly state why.
- Summarize modified files, important decisions, and test results.

## Token Efficiency
- Minimize unnecessary file reads and terminal commands.
- Do not inspect the entire codebase when only specific files are relevant.
- Reuse information already available in the current context.
- Avoid repeating completed analysis or explanations.
- Do not generate lengthy reports unless requested.
- Prefer targeted changes over broad refactoring.
- Ask questions only when missing information blocks progress.

## Safety
- Never overwrite or delete important files without explicit approval.
- Do not expose secrets, API keys, tokens, or credentials.
- Do not modify environment configuration without a clear reason.
- Review potentially destructive commands before execution.
- Never claim successful execution or testing without verification.

## Project State Management
- Read `SPEC.md`, `PLAN.md`, and `PROGRESS.md` before starting relevant work; create missing files.
- `SPEC.md` owns target behavior, limitations, and verifiable acceptance criteria. Update it when requirements change; mark unverified claims explicitly.
- `PLAN.md` owns ordered tasks, dependencies, verification methods, independent tasks, and honest DONE/TODO/BLOCKED/CONSENT/IDEA statuses. Update it when tasks change.
- `PROGRESS.md` owns concise architecture, key decisions and invariants, verified facts, current status, and limitations. Create it if missing and record completed tasks, decisions and the next step.
- Keep file roles distinct: do not duplicate the changelog or task list in `PROGRESS.md`, or repeat detailed requirements in `PLAN.md`.
