# Export academic PDF from the Vietnamese system specification.
# Requires: pandoc + MiKTeX (xelatex). Run from documents/ or any cwd.

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

$md = "dac-ta-he-thong-clickstream.md"
$pdf = "dac-ta-he-thong-clickstream.pdf"
$header = "pandoc-header.tex"

if (-not (Test-Path $md)) {
  throw "Missing $md"
}

Write-Host "Exporting $md -> $pdf (xelatex)..."

pandoc $md -o $pdf `
  --pdf-engine=xelatex `
  --resource-path=. `
  --include-in-header=$header `
  --toc `
  --toc-depth=2 `
  -V documentclass=article `
  -V fontsize=11pt `
  -V geometry:margin=2.5cm `
  -V mainfont="Times New Roman" `
  -V monofont="Consolas" `
  -V colorlinks=true `
  -V linkcolor=black `
  -V urlcolor=blue `
  -V toccolor=black `
  -V linestretch=1.15

if ($LASTEXITCODE -ne 0) {
  throw "pandoc failed with exit code $LASTEXITCODE"
}

Write-Host "Done: $(Join-Path $here $pdf)"
