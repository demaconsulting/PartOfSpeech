## LintMark Verification

This document provides the verification evidence for the `LintMark` OTS software item.

### Required Functionality

DemaConsulting.LintMark reports the Markdown files that violate the rules configured in
`.lintmark.yaml`, and rewrites fixable formatting problems in place when `fix.ps1` runs it locally.

### Verification Approach

LintMark is verified by its self-validation. The CI quality-checks job runs
`dotnet lintmark --validate --results artifacts/lintmark-self-validation.trx`, which exercises the built-in
test suite and writes a TRX file consumed by `reqstream --enforce`. The same job then runs `lint.ps1 -All`,
which lints every Markdown file of the repository and fails the build on any finding; CI never repairs files.

### Test Environment

The CI quality-checks job (Ubuntu) with the tool restored from the tool manifest.

### Test Scenarios

#### LintMark_CleanFileNoFindings

**Scenario**: LintMark lints a clean Markdown file.

**Expected**: Reports no finding.

**Requirement coverage**: `PartOfSpeech-OTS-LintMark-Lint`.

#### LintMark_ViolationsReported

**Scenario**: LintMark lints a Markdown file with rule violations.

**Expected**: Reports each violation.

**Requirement coverage**: `PartOfSpeech-OTS-LintMark-Lint`.

#### LintMark_ConfigurationHonored

**Scenario**: LintMark lints a file with a configuration file that changes the rules.

**Expected**: Applies the configured settings.

**Requirement coverage**: `PartOfSpeech-OTS-LintMark-Lint`.

#### LintMark_FixRewritesToCanonicalForm

**Scenario**: LintMark runs in fix mode on a file with fixable problems.

**Expected**: Rewrites the file to the canonical form.

**Requirement coverage**: `PartOfSpeech-OTS-LintMark-Fix`.

### Requirements Coverage

- **`PartOfSpeech-OTS-LintMark-Lint`**: LintMark_CleanFileNoFindings, LintMark_ViolationsReported,
  LintMark_ConfigurationHonored
- **`PartOfSpeech-OTS-LintMark-Fix`**: LintMark_FixRewritesToCanonicalForm
