const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs").promises;

const setupEnvironment = require("./setupEnvironment");

async function checkPythonEnvironment() {
  return new Promise(async (resolve) => {
    try {
      console.log("🔍 Checking Python environment...");
      // Set up environment variables
      const envVars = setupEnvironment();
      console.log("Environment variables:", envVars);

      // List of possible Python paths in priority order
      const pythonPaths = [
        process.env.VIRTUAL_ENV
          ? path.join(process.env.VIRTUAL_ENV, "Scripts", "python.exe")
          : null,
        path.join(__dirname, "../../python_ocr/venv/Scripts/python.exe"),
        path.join(__dirname, "../../python_ocr/venv/bin/python"),
        path.join(process.cwd(), "../python_ocr/venv/Scripts/python.exe"),
        "python3",
        "python",
      ].filter(Boolean); // Remove null entries

      let pythonPath;
      for (const testPath of pythonPaths) {
        try {
          console.log(`Testing Python path: ${testPath}`);
          const python = spawn(testPath, ["--version"]);
          const version = await new Promise((resolve) => {
            python.stdout.on("data", (data) => resolve(data.toString()));
            python.on("error", () => resolve(null));
          });
          if (version) {
            pythonPath = testPath;
            console.log(`✅ Found Python at: ${testPath}`);
            console.log(`   Version: ${version.trim()}`);
            break;
          }
        } catch (err) {
          console.log(`Failed to use Python at ${testPath}:`, err.message);
          continue;
        }
      }

      if (!pythonPath) {
        throw new Error("No Python installation found");
      }

      // Check required packages
      const reqPath = path.join(__dirname, "../../python_ocr/requirements.txt");
      console.log("Reading requirements from:", reqPath);
      const requirements = await fs.readFile(reqPath, "utf8");
      const requiredPackages = requirements
        .split("\n")
        .map((line) => line.trim())
        .filter((line) => line && !line.startsWith("#"))
        .map((pkg) => pkg.replace("Pillow", "PIL")); // Convert Pillow to PIL for importing

      console.log("📦 Checking required packages...");

      for (const pkg of requiredPackages) {
        const packageName = pkg.split("==")[0];
        console.log(`Checking package: ${packageName}`);

        // Special handling for packages with different import names
        let importCommand;
        switch (packageName) {
          case "Pillow":
            importCommand =
              'from PIL import Image; print(f"Pillow: {Image.__version__}")';
            break;
          case "opencv-python":
            importCommand =
              'import cv2; print(f"opencv-python: {cv2.__version__}")';
            break;
          case "python-dotenv":
            importCommand =
              'from dotenv import load_dotenv; print("python-dotenv: installed")';
            break;
          default:
            importCommand =
              "import sys; " +
              `pkg = "${packageName}"; ` +
              "mod = __import__(pkg); " +
              'version = getattr(mod, "__version__", "unknown"); ' +
              'print(f"{pkg}: {version}")';
        }

        const check = spawn(pythonPath, ["-c", importCommand]);

        const packageStatus = await new Promise((resolve) => {
          let output = "";
          check.stdout.on("data", (data) => {
            output += data.toString();
            resolve({ installed: true, version: output.trim() });
          });
          check.stderr.on("data", (data) => {
            output += data.toString();
            resolve({ installed: false, error: output });
          });
          check.on("error", (err) =>
            resolve({ installed: false, error: err.message })
          );
        });

        if (packageStatus.installed) {
          console.log(`✅ ${packageStatus.version}`);
        } else {
          console.log(`❌ ${packageName} not found:`, packageStatus.error);
          throw new Error(
            `Required package not found: ${packageName}\nError: ${packageStatus.error}`
          );
        }
      }

      // Check Tesseract installation
      console.log("Checking Tesseract installation...");
      const tesseractPath = process.env.TESSERACT_PATH || "tesseract";
      const tesseractCheck = spawn(tesseractPath, ["--version"]);

      const tesseractStatus = await new Promise((resolve) => {
        let output = "";
        tesseractCheck.stdout.on("data", (data) => {
          output += data.toString();
          resolve({ installed: true, version: output });
        });
        tesseractCheck.stderr.on("data", (data) => {
          output += data.toString();
          resolve({ installed: false, error: output });
        });
        tesseractCheck.on("error", (err) =>
          resolve({ installed: false, error: err.message })
        );
      });

      if (!tesseractStatus.installed) {
        console.error("Tesseract error:", tesseractStatus.error);
        throw new Error(
          `Tesseract OCR not found or not working. Error: ${tesseractStatus.error}`
        );
      }

      console.log(
        `✅ Tesseract OCR version: ${tesseractStatus.version.trim()}`
      );

      // All checks passed
      resolve({
        status: "ready",
        pythonPath,
        message: "Python environment is ready",
      });
    } catch (error) {
      console.error("❌ Python environment check failed:", error.message);
      resolve({
        status: "error",
        error: error.message,
        message: "Python environment is not properly configured",
      });
    }
  });
}

module.exports = { checkPythonEnvironment };
