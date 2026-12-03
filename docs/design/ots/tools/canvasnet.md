## CanvasNet

### Purpose

DemaConsulting.CanvasNet.Tool draws the pictures of the documentation. It renders the pictures, charts, and
equations of the Markdown documents during the Pandoc conversion and draws the README hero image.

### Features Used

- The Pandoc filter: `docs/filters/canvasnet.lua` starts `canvasnet pandoc-filter` once per document, which
  draws the referenced pictures (such as the SVG diagrams), the Vega-Lite charts of the Technical Overview, and
  its TeX equations (converted to MathML) into the HTML
- Rendering: `docs/images/render-hero.ps1` renders the hero SVG to PNG with `canvasnet render`
- Image comparison: `docs/images/render-hero.ps1` compares the committed PNG with a fresh drawing with
  `canvasnet compare`
- Self-validation mode (`--validate --results`), which runs the built-in test suite and writes a TRX file

### Integration Pattern

CanvasNet is installed as a `dotnet` tool via `.config/dotnet-tools.json`. Every document definition lists
`docs/filters/canvasnet.lua` as a Pandoc filter, so each Pandoc step of the build-docs job uses it. The
build-docs job runs the self-validation before the first document is compiled and stores
`artifacts/canvasnet-self-validation.trx` as OTS evidence. `docs/images/render-hero.ps1` is a maintainer
script that CI does not run.
