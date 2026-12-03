## TextLint Verification

This document provides the verification evidence for the `TextLint` OTS software item.

### Required Functionality

DemaConsulting.TextLint.Tool reports the misspelled words in the files configured in
`.textlint.yaml`, accepting the technical terms of its dictionary.

### Verification Approach

TextLint is verified by its self-validation. The CI quality-checks job runs
`dotnet textlint --validate --results artifacts/textlint-self-validation.trx`, which exercises the built-in
test suite and writes a TRX file consumed by `reqstream --enforce`. The same job then runs `lint.ps1 -All`,
which spell-checks the repository and fails the build on any reported issue.

### Test Environment

The CI quality-checks job (Ubuntu) with the tool restored from the tool manifest.

### Test Scenarios

#### TextLintTool_CheckCleanFile

**Scenario**: TextLint checks a correctly spelled file.

**Expected**: Reports no issue.

**Requirement coverage**: `PartOfSpeech-OTS-TextLint-SpellCheck`.

#### TextLintTool_CheckMisspelling

**Scenario**: TextLint checks a file with a misspelled word.

**Expected**: Reports the misspelled word.

**Requirement coverage**: `PartOfSpeech-OTS-TextLint-SpellCheck`.

#### TextLintTool_CheckSettingsFile

**Scenario**: TextLint runs with a settings file.

**Expected**: Reads and applies the settings file.

**Requirement coverage**: `PartOfSpeech-OTS-TextLint-SpellCheck`.

#### TextLintTool_CheckTechnicalTerms

**Scenario**: TextLint checks a file with words of the configured technical-term dictionary.

**Expected**: Accepts those words.

**Requirement coverage**: `PartOfSpeech-OTS-TextLint-SpellCheck`.

### Requirements Coverage

- **`PartOfSpeech-OTS-TextLint-SpellCheck`**: TextLintTool_CheckCleanFile, TextLintTool_CheckMisspelling,
  TextLintTool_CheckSettingsFile, TextLintTool_CheckTechnicalTerms
