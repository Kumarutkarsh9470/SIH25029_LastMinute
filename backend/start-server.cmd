@echo off
setlocal

:: Set Node environment to development
set NODE_ENV=development

:: Set Python environment variables
set PYTHONPATH=%~dp0..\python_ocr
set VIRTUAL_ENV=%~dp0..\python_ocr\venv
set PATH=%VIRTUAL_ENV%\Scripts;%PATH%

:: Set Tesseract paths
set TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
set TESSDATA_PREFIX=C:\Program Files\Tesseract-OCR\tessdata

:: Set Poppler path
set POPPLER_PATH=C:\Program Files\poppler\Library\bin

:: Print environment for debugging
echo Python environment:
echo PYTHONPATH=%PYTHONPATH%
echo VIRTUAL_ENV=%VIRTUAL_ENV%
echo TESSERACT_PATH=%TESSERACT_PATH%
echo TESSDATA_PREFIX=%TESSDATA_PREFIX%
echo POPPLER_PATH=%POPPLER_PATH%

:: Start the server
echo Starting server...
npm start