# OTS Verification Evidence

This document describes the overall Off-The-Shelf (OTS) verification strategy for the
Part Of Speech repository.

## Overview

The Part Of Speech has no runtime OTS items; every OTS item is an OTS tool that never ships. Every OTS tool used to
build and verify this repository is verified by the evidence it produces in CI: its self-validation results
(`--validate --results`, where the tool provides it), FileAssert assertions on the output it produced, or, for the
test framework, the test run itself. A passing CI pipeline run, having produced and validated the expected output at
each stage, adds the proof that the tool executed correctly against this repository. Each tool's individual
verification document (`docs/verification/ots/tools/{tool-name}.md`) records the detailed approach and named test
scenarios.

## OTS Tools

| OTS Tool | Verification Approach |
| --- | --- |
| ApiMark | Pipeline evidence: FileAssert assertions on the generated API reference |
| BuildMark | Self-validation CLI suite plus pipeline evidence via build-notes document |
| CanvasNet | Self-validation CLI suite plus pipeline evidence via the documents its Pandoc filter draws |
| FileAssert | Self-validation CLI suite plus transitive evidence from document assertions |
| LintMark | Self-validation CLI suite plus pipeline evidence via the lint gate |
| Pandoc | Pipeline evidence: FileAssert assertions on each generated HTML document |
| ReqStream | Self-validation CLI suite plus pipeline evidence via --enforce traceability |
| ReviewMark | Self-validation CLI suite plus pipeline evidence via review plan/report |
| SarifMark | Self-validation CLI suite plus pipeline evidence via SARIF markdown report |
| SbomMark | `sbommark verify` and `check` on the package plus a FileAssert assertion on the SBOMs embedded in it |
| SonarMark | Self-validation CLI suite plus pipeline evidence via SonarCloud report |
| SonarScanner | Pipeline evidence: FileAssert assertion on the submitted analysis task (no self-validation) |
| SysML2Tools | Self-validation CLI suite plus pipeline evidence via lint and rendered SVGs |
| TextLint | Self-validation CLI suite plus pipeline evidence via the lint gate |
| VersionMark | Self-validation CLI suite plus pipeline evidence via version data |
| WeasyPrint | Pipeline evidence: FileAssert assertions on each generated PDF document |
| xUnit | Self-validation via discovery, execution, and TRX reporting of tests |
| YamlLint | Self-validation CLI suite plus pipeline evidence via the lint gate |
