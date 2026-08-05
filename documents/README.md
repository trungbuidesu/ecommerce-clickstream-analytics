# Tài liệu trong `documents/`

## Đặc tả

- [dac-ta-he-thong-clickstream.md](./dac-ta-he-thong-clickstream.md) — đặc tả học thuật
- [figures/](./figures/) — hình nhúng (preview Markdown + Pandoc)

## Xuất PDF (Pandoc + XeLaTeX)

Yêu cầu: Pandoc và MiKTeX (`xelatex`) đã cài trên máy.

```powershell
cd documents
.\export-pdf.ps1
```

Hoặc:

```powershell
cd documents
pandoc dac-ta-he-thong-clickstream.md -o dac-ta-he-thong-clickstream.pdf `
  --pdf-engine=xelatex `
  --resource-path=. `
  --include-in-header=pandoc-header.tex `
  --toc --toc-depth=2 `
  -V documentclass=article `
  -V fontsize=11pt `
  -V geometry:margin=2.5cm `
  -V mainfont="Times New Roman" `
  -V monofont="Consolas" `
  -V colorlinks=true `
  -V linkcolor=black `
  -V urlcolor=blue `
  -V toccolor=black `
  --shift-heading-level-by=0
```

PDF đầu ra: `dac-ta-he-thong-clickstream.pdf`.
