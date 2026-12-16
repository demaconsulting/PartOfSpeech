## SbomMark

### Purpose

SbomMark is an SBOM generator that produces CycloneDX and SPDX software bills of materials from the PartOfSpeech
project and embeds them in its NuGet package. It is chosen because it describes the package files and the
dependencies of the restore graph in one model, writes both industry formats deterministically during
`dotnet pack`, and can verify and check the result, so the SBOMs of a package are generated and validated by one
tool.

### Features Used

- **SBOM generation during pack**: reads the restore graph (`project.assets.json`) and the files of the package
  to build the component list of the library, with the package id, version, and supplier taken from the nuspec.
- **Two formats**: embeds a CycloneDX 1.6 SBOM (`_manifest/cyclonedx_1.6/manifest.cdx.json`) and an SPDX 2.3
  SBOM (`_manifest/spdx_2.3/manifest.spdx.json`) in the package.
- **Decoration**: the third-party data that the embedded lexicon and weights are derived from is not visible in
  the restore graph, so a decoration file of the project states it (see the integration pattern below).
- **Conformance evaluation while packing**: `SbomMarkConformance=ntia-2021` evaluates the NTIA 2021 minimum
  elements on the generated SBOM, so the pack reports a gap in the same terms as the build workflow check.
- **Package verification** (`sbommark verify`): confirms that the embedded SBOMs still describe the files of
  the final package.
- **Conformance check** (`sbommark check --profile ntia-2021`): evaluates the embedded SBOM against the NTIA
  2021 minimum elements and fails on any finding.

### Integration Pattern

SbomMark is integrated through the `DemaConsulting.SbomMark.MSBuild` NuGet package reference in
`DemaConsulting.PartOfSpeech.csproj`, a private build-time asset that adds no dependency to the package. It runs during
`dotnet pack` after the package is assembled and embeds the SBOMs in it; the package id, version, and supplier come from
the nuspec, so the project sets no SBOM property other than the conformance profile. Because the project builds with
`TreatWarningsAsErrors`, a generation or packaging warning fails the pack, and a failed pack deletes its package so that
no package without SBOMs can be published. A decoration file of the project (`sbom-decoration.yaml`) records the
embedded lexicon and weights and the third-party works that they are derived from, with their licenses, because that
data is compiled into the assembly and is not in the restore graph, and it states the reviewed concluded license of the
package itself (`MIT AND CC-BY-4.0 AND CC-BY-3.0-US`; its declared license is the license file, because nuget.org
rejects that expression). The third-party package that the project ships, the source-only Polyfill of the netstandard2.0
build, carries a reviewed concluded license (an `SbomMarkConclude` item), and the same decoration file credits Simon
Cropp as its supplier and manufacturer, because its nuspec names only the package as its author; a stale review
(`SBM3046`, `SBM3049`) is a
warning that does not fail the pack.

The same version is pinned as the `sbommark` command in the local tool manifest
(`demaconsulting.sbommark.tool`). The `.github/workflows/build.yaml` workflow runs the self-validation of SbomMark
(`dotnet sbommark --validate`) in the build job, runs `dotnet sbommark verify`
and `dotnet sbommark check --profile ntia-2021` on each `.nupkg` right after `dotnet pack`, and records the
version with VersionMark. FileAssert then validates the resulting `.nupkg` archive to confirm that both
`_manifest/` SBOM files are present.
