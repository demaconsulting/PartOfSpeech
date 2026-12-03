## CanvasNet Verification

This document provides the verification evidence for the `CanvasNet` OTS software item.

### Required Functionality

DemaConsulting.CanvasNet.Tool draws the pictures, Vega-Lite charts, and TeX equations of the Markdown
documents through its Pandoc filter (`docs/filters/canvasnet.lua`), and renders and compares the README hero
image for `docs/images/render-hero.ps1`.

### Verification Approach

CanvasNet is verified by its self-validation. The CI build-docs job runs
`dotnet canvasnet --validate --results artifacts/canvasnet-self-validation.trx` before the first document is
compiled, which exercises the built-in test suite and writes a TRX file consumed by `reqstream --enforce`.
Every Pandoc step of the job then runs the CanvasNet filter, and FileAssert checks each generated document.

### Test Environment

The CI build-docs job (Windows) with the tool restored from the tool manifest.

### Test Scenarios

#### CanvasNetTool_PandocFilter

**Scenario**: CanvasNet runs as a Pandoc filter on a document with picture blocks.

**Expected**: Draws the blocks into the document.

**Requirement coverage**: `PartOfSpeech-OTS-CanvasNet-PandocFilter`.

#### CanvasNetTool_RenderSvg

**Scenario**: CanvasNet renders an SVG drawing.

**Expected**: Writes the rendered image.

**Requirement coverage**: `PartOfSpeech-OTS-CanvasNet-PandocFilter`.

#### CanvasNetTool_RenderVegaLite

**Scenario**: CanvasNet renders a Vega-Lite chart.

**Expected**: Writes the rendered chart.

**Requirement coverage**: `PartOfSpeech-OTS-CanvasNet-PandocFilter`.

#### CanvasNetTool_RenderMathMl

**Scenario**: CanvasNet renders a MathML equation.

**Expected**: Writes the rendered equation.

**Requirement coverage**: `PartOfSpeech-OTS-CanvasNet-PandocFilter`.

#### CanvasNetTool_RenderPng

**Scenario**: CanvasNet renders a drawing to PNG.

**Expected**: Writes a PNG image.

**Requirement coverage**: `PartOfSpeech-OTS-CanvasNet-Render`.

#### CanvasNetTool_Compare

**Scenario**: CanvasNet compares two images against thresholds.

**Expected**: Reports the difference and whether it is within the thresholds.

**Requirement coverage**: `PartOfSpeech-OTS-CanvasNet-Render`.

### Requirements Coverage

- **`PartOfSpeech-OTS-CanvasNet-PandocFilter`**: CanvasNetTool_PandocFilter, CanvasNetTool_RenderSvg,
  CanvasNetTool_RenderVegaLite, CanvasNetTool_RenderMathMl
- **`PartOfSpeech-OTS-CanvasNet-Render`**: CanvasNetTool_RenderPng, CanvasNetTool_Compare
