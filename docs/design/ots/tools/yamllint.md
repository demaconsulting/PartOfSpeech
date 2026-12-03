## YamlLint

### Purpose

DemaConsulting.YamlLint.Tool lints and auto-fixes the YAML files of the repository (workflows,
requirements, review, and tool configuration). It reads the yamllint-compatible `.yamllint.yaml` and runs
on .NET, so YAML linting needs no Python environment.

### Features Used

- Linting via `dotnet yamllint .`, which checks every YAML file against the rules in `.yamllint.yaml`
- Auto-fix via `dotnet yamllint --fix`, which repairs fixable problems in place with LF line endings
- Self-validation mode (`--validate --results`), which runs the built-in test suite and writes a TRX file

### Integration Pattern

YamlLint is installed as a `dotnet` tool via `.config/dotnet-tools.json`. `lint.ps1` runs
`dotnet yamllint .` and fails the lint gate on any reported problem; CI runs `lint.ps1 -All` and never
repairs files. `fix.ps1` runs `dotnet yamllint --fix` locally on the changed YAML files, or on the whole
repository. The `ignore` globs of `.yamllint.yaml` exclude vendored and generated YAML in both cases. The CI
quality-checks job runs the self-validation and stores `artifacts/yamllint-self-validation.trx` as OTS
evidence.
