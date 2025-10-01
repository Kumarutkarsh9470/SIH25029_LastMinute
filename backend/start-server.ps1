# Set environment variables
$env:NODE_ENV = "development"
$env:PYTHONPATH = Join-Path $PSScriptRoot "..\python_ocr"
$env:VIRTUAL_ENV = Join-Path $PSScriptRoot "..\python_ocr\venv"
$env:TESSERACT_PATH = "C:\Program Files\Tesseract-OCR\tesseract.exe"
$env:TESSDATA_PREFIX = "C:\Program Files\Tesseract-OCR\tessdata"
$env:POPPLER_PATH = "C:\Program Files\poppler\Library\bin"
$env:PATH = "$env:VIRTUAL_ENV\Scripts;$env:PATH"

# Print environment for debugging
Write-Host "Environment Configuration:"
Write-Host "PYTHONPATH: $env:PYTHONPATH"
Write-Host "VIRTUAL_ENV: $env:VIRTUAL_ENV"
Write-Host "TESSERACT_PATH: $env:TESSERACT_PATH"
Write-Host "TESSDATA_PREFIX: $env:TESSDATA_PREFIX"
Write-Host "POPPLER_PATH: $env:POPPLER_PATH"

# Start the server
Write-Host "`nStarting server..."
npm start