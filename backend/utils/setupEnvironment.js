const path = require("path");
const fs = require("fs");
const os = require("os");

function setupEnvironment() {
  const projectRoot = path.resolve(__dirname, "../..");
  const pythonOcrPath = path.join(projectRoot, "python_ocr");
  const venvPath = path.join(pythonOcrPath, "venv");

  // Set up environment variables
  process.env.VIRTUAL_ENV = venvPath;
  process.env.PYTHONPATH = pythonOcrPath;
  process.env.TESSERACT_PATH =
    "C:\\Program Files\\Tesseract-OCR\\tesseract.exe";
  process.env.TESSDATA_PREFIX = "C:\\Program Files\\Tesseract-OCR\\tessdata";
  process.env.POPPLER_PATH = "C:\\Program Files\\poppler\\Library\\bin";

  // Add Python Scripts directory to PATH
  const pythonScripts = path.join(venvPath, "Scripts");
  const currentPath = process.env.PATH || "";
  if (!currentPath.includes(pythonScripts)) {
    process.env.PATH = `${pythonScripts}${path.delimiter}${currentPath}`;
  }

  // Verify the environment
  const envCheck = {
    VIRTUAL_ENV: process.env.VIRTUAL_ENV,
    PYTHONPATH: process.env.PYTHONPATH,
    TESSERACT_PATH: process.env.TESSERACT_PATH,
    TESSDATA_PREFIX: process.env.TESSDATA_PREFIX,
    POPPLER_PATH: process.env.POPPLER_PATH,
  };

  console.log("Environment variables set:", envCheck);

  // Verify directories exist
  const requiredDirs = [
    pythonOcrPath,
    venvPath,
    path.join(venvPath, "Scripts"),
    path.join(pythonOcrPath, "certified_certificates"),
  ];

  for (const dir of requiredDirs) {
    if (!fs.existsSync(dir)) {
      console.error(`Required directory not found: ${dir}`);
      throw new Error(`Required directory not found: ${dir}`);
    }
  }

  return envCheck;
}

module.exports = setupEnvironment;
