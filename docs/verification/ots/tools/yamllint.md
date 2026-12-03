## YamlLint Verification

This document provides the verification evidence for the `YamlLint` OTS software item.

### Required Functionality

DemaConsulting.YamlLint.Tool reports the YAML files that violate the rules configured in
`.yamllint.yaml`, and repairs fixable formatting problems in place when `fix.ps1` runs it locally with `--fix`.

### Verification Approach

YamlLint is verified by its self-validation. The CI quality-checks job runs
`dotnet yamllint --validate --results artifacts/yamllint-self-validation.trx`, which exercises the built-in
test suite and writes a TRX file consumed by `reqstream --enforce`. The same job then runs `lint.ps1 -All`,
which lints every YAML file of the repository and fails the build on any reported problem; CI never repairs
files.

### Test Environment

The CI quality-checks job (Ubuntu) with the tool restored from the tool manifest.

### Test Scenarios

#### YamlLintTool_LintDetectsProblems

**Scenario**: YamlLint lints a file with rule violations.

**Expected**: Reports the problems and exits 1.

**Requirement coverage**: `PartOfSpeech-OTS-YamlLint-Lint`.

#### YamlLintTool_LintAcceptsCleanFile

**Scenario**: YamlLint lints a clean file.

**Expected**: Reports nothing and exits 0.

**Requirement coverage**: `PartOfSpeech-OTS-YamlLint-Lint`.

#### YamlLintTool_LintHonorsConfiguration

**Scenario**: YamlLint lints a file with a configuration file that changes the rule levels.

**Expected**: Applies the configured rule levels.

**Requirement coverage**: `PartOfSpeech-OTS-YamlLint-Lint`.

#### YamlLintTool_FixRepairsProblems

**Scenario**: YamlLint runs with ``--fix`` on a file with fixable problems.

**Expected**: Repairs the problems, so the file then lints clean.

**Requirement coverage**: `PartOfSpeech-OTS-YamlLint-Fix`.

### Requirements Coverage

- **`PartOfSpeech-OTS-YamlLint-Lint`**: YamlLintTool_LintDetectsProblems, YamlLintTool_LintAcceptsCleanFile,
  YamlLintTool_LintHonorsConfiguration
- **`PartOfSpeech-OTS-YamlLint-Fix`**: YamlLintTool_FixRepairsProblems
