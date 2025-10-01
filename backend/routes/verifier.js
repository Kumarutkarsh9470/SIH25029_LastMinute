const express = require("express");
const path = require("path");
const fs = require("fs").promises;
const multer = require("multer");
const { execSync } = require("child_process");

const router = express.Router();

// Configure multer for verifier uploads
const verifierStorage = multer.diskStorage({
  destination: async (req, file, cb) => {
    const uploadDir = path.join(__dirname, "../uploads/verifier");

    try {
      await fs.access(uploadDir);
    } catch {
      await fs.mkdir(uploadDir, { recursive: true });
    }

    cb(null, uploadDir);
  },
  filename: (req, file, cb) => {
    const timestamp = Date.now();
    const random = Math.floor(Math.random() * 1000000);
    const filename = `verify_${timestamp}_${random}_${file.originalname}`;
    cb(null, filename);
  },
});

const verifierUpload = multer({
  storage: verifierStorage,
  fileFilter: (req, file, cb) => {
    if (file.mimetype === "application/pdf") {
      cb(null, true);
    } else {
      cb(new Error("Only PDF files are allowed for verification"), false);
    }
  },
  limits: {
    fileSize: 10 * 1024 * 1024, // 10MB limit
  },
});

// POST: Verify Certificate
router.post(
  "/verify",
  verifierUpload.single("certificate"),
  async (req, res) => {
    try {
      if (!req.file) {
        return res.status(400).json({
          success: false,
          error: "NO_FILE",
          message: "No certificate file uploaded",
        });
      }

      const uploadedFile = req.file.path;
      const fileName = req.file.filename;

      console.log(`Starting verification for: ${fileName}`);
      console.log(`File path: ${uploadedFile}`);

      // Create verification session data
      const verificationSession = {
        fileName,
        filePath: uploadedFile,
        uploadTime: new Date().toISOString(),
        status: "processing",
        sessionId: `verify_${Date.now()}`,
      };

      // Return immediate response with session info
      res.json({
        success: true,
        message: "Certificate uploaded for verification",
        data: {
          sessionId: verificationSession.sessionId,
          fileName: verificationSession.fileName,
          status: "processing",
        },
      });

      // Start verification process in background
      setImmediate(async () => {
        try {
          await processCertificateVerification(
            uploadedFile,
            verificationSession.sessionId
          );
        } catch (error) {
          console.error("Background verification failed:", error);
        }
      });
    } catch (error) {
      console.error("Verification upload error:", error);

      if (error instanceof multer.MulterError) {
        return res.status(400).json({
          success: false,
          error: "UPLOAD_ERROR",
          message: error.message,
        });
      }

      res.status(500).json({
        success: false,
        error: "SERVER_ERROR",
        message: "Failed to process verification request",
      });
    }
  }
);

// GET: Check verification status
router.get("/status/:sessionId", async (req, res) => {
  try {
    const { sessionId } = req.params;

    // Check if verification results exist
    const resultsDir = path.join(
      __dirname,
      "../../python_ocr/verification_results"
    );
    const resultFile = path.join(resultsDir, `${sessionId}_result.json`);

    try {
      await fs.access(resultFile);
      const resultData = await fs.readFile(resultFile, "utf8");
      const result = JSON.parse(resultData);

      res.json({
        success: true,
        data: {
          sessionId,
          status: "completed",
          result,
        },
      });
    } catch {
      // Still processing
      res.json({
        success: true,
        data: {
          sessionId,
          status: "processing",
          message: "Verification in progress...",
        },
      });
    }
  } catch (error) {
    console.error("Status check error:", error);
    res.status(500).json({
      success: false,
      error: "SERVER_ERROR",
      message: "Failed to check verification status",
    });
  }
});

// Function to process certificate verification
async function processCertificateVerification(filePath, sessionId) {
  try {
    console.log(`Processing verification for session: ${sessionId}`);

    const pythonDir = path.join(__dirname, "../../python_ocr");
    const pythonExecutable =
      "C:/Users/My/AppData/Local/Programs/Python/Python311/python.exe";

    // First, try to optimize QR code if possible (for better detection)
    console.log(`Attempting QR optimization for better detection...`);
    try {
      // Extract cert ID from filename if possible for optimization
      const filename = path.basename(filePath);
      const certIdMatch = filename.match(/(\d+_\d+_\d+)/);

      if (certIdMatch) {
        const certId = certIdMatch[1];
        console.log(`Found cert ID: ${certId}, attempting optimization...`);

        const optimizeCommand = `"${pythonExecutable}" qr_optimizer.py optimize "${certId}"`;
        console.log(`Optimization command: ${optimizeCommand}`);

        const optimizeResult = execSync(optimizeCommand, {
          cwd: pythonDir,
          encoding: "utf8",
          timeout: 60000, // 1 minute timeout
        });

        console.log(`QR optimization result: ${optimizeResult}`);

        // Check if optimized version exists and use it
        const optimizedPath = path.join(
          pythonDir,
          "certified_certificates",
          `${certId}_certified_optimized_qr.pdf`
        );
        try {
          await fs.access(optimizedPath);
          console.log(`Using optimized QR version: ${optimizedPath}`);
          filePath = optimizedPath; // Use optimized version for verification
        } catch {
          console.log(`Optimized version not found, using original file`);
        }
      }
    } catch (optimizeError) {
      console.log(
        `QR optimization failed, proceeding with original file: ${optimizeError.message}`
      );
    }

    const pythonScriptPath = path.join(
      __dirname,
      "../../python_ocr/certificate_verifier.py"
    );

    // Run the Python verification script with full path
    const command = `"${pythonExecutable}" "${pythonScriptPath}" "${filePath}" "${sessionId}"`;

    console.log(`Executing: ${command}`);
    console.log(`Working directory: ${pythonDir}`);

    const result = execSync(command, {
      cwd: pythonDir,
      encoding: "utf8",
      timeout: 120000, // 2 minute timeout
    });

    console.log(`Verification completed for session: ${sessionId}`);
    console.log(`Python output: ${result}`);
  } catch (error) {
    console.error(`Verification failed for session ${sessionId}:`, error);

    // Save error result
    const resultsDir = path.join(
      __dirname,
      "../../python_ocr/verification_results"
    );
    const resultFile = path.join(resultsDir, `${sessionId}_result.json`);

    try {
      await fs.mkdir(resultsDir, { recursive: true });
      await fs.writeFile(
        resultFile,
        JSON.stringify({
          success: false,
          error: "VERIFICATION_FAILED",
          message: error.message,
          timestamp: new Date().toISOString(),
        })
      );
    } catch (saveError) {
      console.error("Failed to save error result:", saveError);
    }
  }
}

module.exports = router;
