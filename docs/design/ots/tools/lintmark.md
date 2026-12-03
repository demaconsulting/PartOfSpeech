## LintMark

### Purpose

DemaConsulting.LintMark lints and auto-fixes the Markdown files of the repository, so the documentation
compiled into the release documents keeps a consistent structure and formatting.

### Features Used

- Linting via `dotnet lintmark`, which checks Markdown files against the rules in `.lintmark.yaml`
- Auto-fix mode, which rewrites fixable problems to the canonical form in place
- Self-validation mode (`--validate --results`), which runs the built-in test suite and writes a TRX file

### Integration Pattern

LintMark is installed as a `dotnet` tool via `.config/dotnet-tools.json`. `lint.ps1` runs it and fails the
lint gate on any finding; CI runs `lint.ps1 -All` and never repairs files. `fix.ps1` runs it in fix mode
locally on the changed Markdown files, or on the whole repository. The CI quality-checks job runs the
self-validation and stores `artifacts/lintmark-self-validation.trx` as OTS evidence.
