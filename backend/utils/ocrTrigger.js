// Python automation removed. This file is now a placeholder for Python environment checks only.

/**
 * Check if Python and required packages are installed
 * @returns {Promise<Object>} - Status of Python environment
 */
const checkPythonEnvironment = async () => {
  return new Promise((resolve) => {
    const pythonProcess = spawn("python", ["--version"]);

    let version = "";

    pythonProcess.stdout.on("data", (data) => {
      version += data.toString();
    });

    pythonProcess.stderr.on("data", (data) => {
      version += data.toString();
    });

    pythonProcess.on("close", (code) => {
      if (code === 0) {
        resolve({
          installed: true,
          version: version.trim(),
          message: "Python is installed and accessible",
        });
      } else {
        resolve({
          installed: false,
          message: "Python is not installed or not in PATH",
        });
      }
    });

    pythonProcess.on("error", () => {
      resolve({
        installed: false,
        message: "Python is not installed or not in PATH",
      });
    });
  });
};

module.exports = {
  checkPythonEnvironment,
};
