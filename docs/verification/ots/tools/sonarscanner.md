## SonarScanner Verification

This document provides the verification evidence for the `SonarScanner` OTS software item.

### Required Functionality

SonarScanner for .NET (`dotnet-sonarscanner`) submits the static analysis and code coverage of the
CI build to SonarCloud, whose quality gate SonarMark reports in the Code Quality document.

### Verification Approach

SonarScanner has no self-validation, so it is verified by the evidence of its CI run. After the
`dotnet dotnet-sonarscanner end` step, the CI build job runs
`dotnet fileassert --results artifacts/fileassert-sonarscanner-{os}.trx sonarscanner`, which asserts that the
scanner wrote its `report-task.txt` file with the identifier of the analysis task it submitted to SonarCloud.
SonarMark then reports the quality gate of that analysis in the Code Quality document.

### Test Environment

The CI build job on Windows, Ubuntu, and macOS, with network access to SonarCloud and a valid `SONAR_TOKEN`.

### Test Scenarios

#### S

**Scenario**: o

**Expected**: n

**Requirement coverage**: `a`.

#### T

**Scenario**: h

**Expected**: e

**Requirement coverage**: ` `.

#### E

**Scenario**: x

**Expected**: a

**Requirement coverage**: `c`.

#### P

**Scenario**: a

**Expected**: r

**Requirement coverage**: `t`.

### Requirements Coverage

- **`PartOfSpeech-OTS-SonarScanner-Analysis`**: SonarScanner_AnalysisSubmitted
