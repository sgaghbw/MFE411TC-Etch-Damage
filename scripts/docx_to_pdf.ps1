<#
.SYNOPSIS
    Convert the generated report from DOCX to PDF using Microsoft Word.

.DESCRIPTION
    The report builder writes a DOCX file; the assessment requires a PDF. Word's
    ExportAsFixedFormat is used instead of SaveAs because it produces a PDF that
    preserves the section-level column layout.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts/docx_to_pdf.ps1
#>
param(
    [string]$DocxPath = "",
    [string]$PdfPath = ""
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($DocxPath)) {
    $DocxPath = Join-Path $projectRoot "reports\MFE411TC_Report.docx"
}
if ([string]::IsNullOrWhiteSpace($PdfPath)) {
    $PdfPath = Join-Path $projectRoot "reports\MFE411TC_Report.pdf"
}

if (-not (Test-Path $DocxPath)) {
    Write-Error "DOCX not found: $DocxPath. Run scripts/06_build_report.py first."
    exit 1
}

$word = $null
$document = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0

    # Open read-only so the source file cannot be modified by the conversion.
    $document = $word.Documents.Open($DocxPath, $false, $true)

    # 17 = wdExportFormatPDF
    $document.ExportAsFixedFormat($PdfPath, 17)

    $pages = $document.ComputeStatistics(2)  # 2 = wdStatisticPages
    Write-Output "PDF written: $PdfPath"
    Write-Output "pages: $pages"
}
finally {
    if ($null -ne $document) { $document.Close($false) }
    if ($null -ne $word) { $word.Quit() }
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
