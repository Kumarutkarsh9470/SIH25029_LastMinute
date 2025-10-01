$env:VIRTUAL_ENV = "C:\Users\My\Desktop\Prototype\python_ocr\venv"
$env:PYTHONPATH = "C:\Users\My\Desktop\Prototype\python_ocr"
$env:TESSERACT_PATH = "C:\Program Files\Tesseract-OCR\tesseract.exe"
$env:TESSDATA_PREFIX = "C:\Program Files\Tesseract-OCR\tessdata"
$env:POPPLER_PATH = "C:\Program Files\poppler\Library\bin"

# Add Python Scripts directory to PATH
$env:PATH = "$env:VIRTUAL_ENV\Scripts;$env:PATH"

Write-Host "Environment variables set successfully:"
Write-Host "VIRTUAL_ENV: $env:VIRTUAL_ENV"
Write-Host "PYTHONPATH: $env:PYTHONPATH"
Write-Host "TESSERACT_PATH: $env:TESSERACT_PATH"
Write-Host "TESSDATA_PREFIX: $env:TESSDATA_PREFIX"
Write-Host "POPPLER_PATH: $env:POPPLER_PATH"