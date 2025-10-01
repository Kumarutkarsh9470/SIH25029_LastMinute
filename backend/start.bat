@echo off
:: Set Python virtual environment
set VIRTUAL_ENV=..\python_ocr\venv
set PATH=%VIRTUAL_ENV%\Scripts;%PATH%
set PYTHONPATH=..\python_ocr

:: Set Tesseract path
set TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
set TESSDATA_PREFIX=C:\Program Files\Tesseract-OCR\tessdata

:: Set Poppler path
set POPPLER_PATH=C:\Program Files\poppler\Library\bin

:: Start the Node.js server
npm start