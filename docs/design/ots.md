# OTS Integration Design

This document describes the overall Off-The-Shelf (OTS) integration strategy for the
Part Of Speech repository.

## Overview

OTS items fall into two categories:

- **Runtime OTS items** are linked into the library and ship with it. The Part Of Speech has none: the whole library
  (`Upos`, `Tokenization`, `ModelStorage` and `Tagging`) is implemented exclusively against the .NET Base Class
  Library, and its package references (analyzers, SourceLink, SbomMark, Polyfill, and ApiMark) are all private
  build-time assets that do not flow to consumers.
- **OTS tools** build, test, document, and check the library but never ship. Each provides one stage of the
  documentation, requirements-traceability, testing, linting, and quality-reporting pipeline invoked by `build.ps1`,
  `lint.ps1`, `fix.ps1`, and the `.github/workflows/build.yaml` CI workflow. They are the parts of the `Toolchain` in
  `docs/sysml2/model/tools.sysml`:

![OTS Tools](ToolchainView.svg)

## OTS Tools

| OTS Tool | Purpose |
| --- | --- |
| ApiMark | Generates the Markdown API reference from the XML doc comments |
| BuildMark | Generates build-notes documentation from GitHub Actions metadata |
| CanvasNet | Draws the pictures, charts, and equations of the documents; draws the README hero image |
| FileAssert | Validates generated documents (HTML/PDF) against acceptance criteria |
| LintMark | Lints Markdown files (CI) and auto-fixes them (locally) |
| Pandoc | Converts Markdown documentation to HTML |
| ReqStream | Enforces requirements-to-test traceability |
| ReviewMark | Enforces file review coverage and currency |
| SarifMark | Converts CodeQL SARIF results into a markdown report |
| SbomMark | Generates the CycloneDX and SPDX SBOMs embedded in the NuGet package, then verifies and checks them |
| SonarMark | Generates a SonarCloud quality report |
| SonarScanner | Submits the static analysis and coverage of the build to SonarCloud |
| SysML2Tools | Validates the SysML2 architecture model and renders its views to SVG |
| TextLint | Spell-checks documentation, configuration, and source files |
| VersionMark | Captures and publishes tool-version information |
| WeasyPrint | Converts HTML documentation to PDF |
| xUnit | Discovers and executes unit and integration tests |
| YamlLint | Lints YAML files (CI) and auto-fixes them (locally) |

Each tool's individual design document (`docs/design/ots/tools/{tool-name}.md`) records its Purpose,
Features Used, and Integration Pattern. Each tool's requirements and verification evidence are
recorded in `docs/reqstream/ots/tools/{tool-name}.yaml` and `docs/verification/ots/tools/{tool-name}.md`
respectively.
