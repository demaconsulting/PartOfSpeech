## SonarScanner

### Purpose

SonarScanner for .NET (`dotnet-sonarscanner`) submits the static analysis and code coverage of the build to
SonarCloud, whose quality gate, issues, and hotspots SonarMark reports in the Code Quality document.

### Features Used

- The `begin` step, which configures the build to collect the analyzer results and the OpenCover coverage
  files
- The `sonar.coverage.exclusions` property, which removes the non-shipping `tools/` and `benchmarks/`
  folders from the coverage metric while keeping them in the code-quality analysis
- The `end` step, which collects the analysis data, uploads it to SonarCloud, and writes a
  `report-task.txt` file that identifies the submitted analysis task

### Integration Pattern

SonarScanner is installed as a `dotnet` tool via `.config/dotnet-tools.json`. The CI build job runs
`dotnet dotnet-sonarscanner begin` before the build and `end` after the tests, authenticated by the
`SONAR_TOKEN` secret. The tool has no self-validation, so the build job then runs
`dotnet fileassert sonarscanner`, which asserts that `report-task.txt` exists under `.sonarqube/` and names
the analysis task, and stores the results as OTS evidence.
