## SbomMark Verification

This document provides the verification evidence for the SbomMark OTS software item. Requirements for this OTS
item are defined in the SbomMark OTS Software Requirements document.

### Required Functionality

SbomMark shall generate a CycloneDX and an SPDX SBOM of the library during `dotnet pack` and embed both in the
`_manifest/` folder of the NuGet package.

### Verification Approach

SbomMark is verified by three complementary layers of evidence. First, the CI pipeline runs the self-validation of
SbomMark (`dotnet sbommark --validate`), which generates both SBOM formats and verifies a package, and saves its TRX
results. Second, after the NuGet package is built, the CI
pipeline runs `dotnet sbommark verify` on it, which confirms that the embedded SBOMs still describe the files of
the package, and `dotnet sbommark check --profile ntia-2021`, which confirms that the embedded SBOM carries the
NTIA 2021 minimum elements. Either command exits non-zero on a finding and fails the build.

Third, FileAssert asserts that the `.nupkg` zip archive contains exactly one
`_manifest/cyclonedx_1.6/manifest.cdx.json` (a CycloneDX document that identifies the library as
`pkg:nuget/DemaConsulting.PartOfSpeech@...`) and exactly one `_manifest/spdx_2.3/manifest.spdx.json` (an SPDX 2.3
document that names the library), and that both name the third-party data that the embedded lexicon is derived
from. Passing this assertion proves SbomMark executed correctly and produced meaningful output that was embedded in
the package. The test is named in the OTS requirements and tracked by ReqStream.

### Test Environment

The standard CI pipeline environment after the Release build produces the library assembly and the NuGet
package. No network access or external services are required.

### Acceptance Criteria

- The SbomMark self-validation passes, including `SbomMarkTool_GenerateBothFormats` and `SbomMarkTool_VerifyPackage`.
- `dotnet sbommark verify` passes on the NuGet package.
- `dotnet sbommark check --profile ntia-2021` passes on the NuGet package without findings.
- The FileAssert NuGet package assertion passes without error.
- The `.nupkg` archive contains `_manifest/cyclonedx_1.6/manifest.cdx.json` (exactly one match) that is a CycloneDX
  document with the package URL `pkg:nuget/DemaConsulting.PartOfSpeech@` and the embedded data components.
- The `.nupkg` archive contains `_manifest/spdx_2.3/manifest.spdx.json` (exactly one match) that is an `SPDX-2.3`
  document naming `DemaConsulting.PartOfSpeech` and the embedded data components.
- The requirement `PartOfSpeech-OTS-SbomMark` is linked to the named test identifier in the ReqStream trace matrix.

### Test Scenarios

#### SbomMarkTool_GenerateBothFormats and SbomMarkTool_VerifyPackage

**Scenario**: The self-validation of SbomMark (`dotnet sbommark --validate`) runs in the build job and writes a
TRX file.

**Expected**: SbomMark generates a CycloneDX and an SPDX SBOM and verifies a package against its embedded SBOMs.

**Requirement coverage**: `PartOfSpeech-OTS-SbomMark`.

#### SbomMark_NuGetPackageContainsSbom

**Scenario**: The NuGet package is built in Release configuration, `dotnet sbommark verify` and
`dotnet sbommark check --profile ntia-2021` pass on it, and FileAssert inspects the resulting `.nupkg` archive
for the embedded SBOMs.

**Expected**: The archive contains exactly one `_manifest/cyclonedx_1.6/manifest.cdx.json` identifying the
library by its `pkg:nuget` package URL and exactly one `_manifest/spdx_2.3/manifest.spdx.json` of version
`SPDX-2.3` naming the library, and both name Open English WordNet and, in the CycloneDX document, the Manually
Annotated Sub-Corpus.

**Requirement coverage**: `PartOfSpeech-OTS-SbomMark`.

### Requirements Coverage

- **`PartOfSpeech-OTS-SbomMark`**: SbomMarkTool_GenerateBothFormats, SbomMarkTool_VerifyPackage,
  SbomMark_NuGetPackageContainsSbom
