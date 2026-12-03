## TextLint

### Purpose

DemaConsulting.TextLint.Tool spell-checks the documentation, configuration, and source files of the
repository, so spelling errors do not reach the release documents.

### Features Used

- Spell checking via `dotnet textlint`, which checks the files selected by the `files` globs of
  `.textlint.yaml`
- The technical-term dictionary of `.textlint.yaml`, which accepts the project's terms
- Self-validation mode (`--validate --results`), which runs the built-in test suite and writes a TRX file

### Integration Pattern

TextLint is installed as a `dotnet` tool via `.config/dotnet-tools.json`. `lint.ps1` runs it with the
settings of `.textlint.yaml` and fails the lint gate on any reported issue. The CI quality-checks job runs
the self-validation and stores `artifacts/textlint-self-validation.trx` as OTS evidence.
