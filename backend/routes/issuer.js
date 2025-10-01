const express = require("express");
const path = require("path");
const fs = require("fs").promises;
const { uploadDynamicCertificates } = require("../middleware/upload");
const { validateUnivId, generateSessionReport } = require("../utils/fileUtils");
const RobustProcessingPipeline = require("../utils/robustProcessingPipeline");

const router = express.Router();

// Initialize robust processing pipeline
const processingPipeline = new RobustProcessingPipeline();

// Get certified certificates
router.get("/certified-certificates/:univId", async (req, res) => {
  try {
    const { univId } = req.params;
    const certifiedDir = path.resolve(
      __dirname,
      "../../python_ocr/certified_certificates"
    );

    console.log("Accessing certified directory:", certifiedDir);
    console.log("Current working directory:", process.cwd());

    try {
      await fs.access(certifiedDir);
    } catch (err) {
      console.error("Directory access error:", err);
      return res.status(500).json({
        success: false,
        error: "DIRECTORY_ERROR",
        message: "Certified certificates directory not accessible",
      });
    }

    const files = await fs.readdir(certifiedDir);
    console.log("Found files:", files);

    const certificates = [];

    for (const file of files) {
      if (file.endsWith("_certified.pdf")) {
        try {
          const filePath = path.join(certifiedDir, file);
          const stats = await fs.stat(filePath);

          // Check if optimized version exists
          const optimizedFileName = file.replace(
            "_certified.pdf",
            "_certified_optimized_qr.pdf"
          );
          const optimizedPath = path.join(certifiedDir, optimizedFileName);
          let hasOptimized = false;
          let optimizedSize = 0;

          try {
            const optimizedStats = await fs.stat(optimizedPath);
            hasOptimized = true;
            optimizedSize = optimizedStats.size;
          } catch (optimizedError) {
            // Optimized version doesn't exist
          }

          certificates.push({
            fileName: file,
            size: stats.size,
            createdAt: stats.birthtime,
            downloadUrl: `/api/issuer/download/${file}`,
            optimizedDownloadUrl: `/api/issuer/download-optimized/${file}`,
            hasOptimized,
            optimizedSize,
            qrOptimized: hasOptimized,
          });
        } catch (statError) {
          console.error("Error getting file stats:", file, statError);
        }
      }
    }

    console.log("Processed certificates:", certificates);

    res.status(200).json({
      success: true,
      data: {
        certificates: certificates.sort((a, b) => b.createdAt - a.createdAt),
      },
    });
  } catch (error) {
    console.error("Error fetching certified certificates:", error);
    console.error("Stack trace:", error.stack);
    res.status(500).json({
      success: false,
      error: "FETCH_ERROR",
      message: error.message || "Failed to fetch certified certificates",
    });
  }
});

// Download certified certificate (automatically serves optimized version when available)
router.get("/download/:fileName", async (req, res) => {
  try {
    const { fileName } = req.params;
    const originalPath = path.resolve(
      __dirname,
      "../../python_ocr/certified_certificates",
      fileName
    );

    // Generate optimized filename
    const optimizedFileName = fileName.replace(
      "_certified.pdf",
      "_certified_optimized_qr.pdf"
    );
    const optimizedPath = path.resolve(
      __dirname,
      "../../python_ocr/certified_certificates",
      optimizedFileName
    );

    console.log("Attempting to download file:", originalPath);
    console.log("Checking for optimized version:", optimizedPath);

    try {
      // Try to serve optimized version first
      await fs.access(optimizedPath);

      console.log("✅ Serving optimized certificate:", optimizedFileName);
      res.setHeader("Content-Type", "application/pdf");
      res.setHeader(
        "Content-Disposition",
        `attachment; filename=${optimizedFileName}`
      );

      const fileStream = require("fs").createReadStream(optimizedPath);
      fileStream.pipe(res);
    } catch (optimizedError) {
      // If optimized version doesn't exist, serve original
      console.log("⚠️  Optimized version not found, serving original");

      await fs.access(originalPath);

      res.setHeader("Content-Type", "application/pdf");
      res.setHeader("Content-Disposition", `attachment; filename=${fileName}`);

      const fileStream = require("fs").createReadStream(originalPath);
      fileStream.pipe(res);
    }
  } catch (error) {
    console.error("Error downloading certificate:", error);
    console.error("Stack trace:", error.stack);
    res.status(500).json({
      success: false,
      error: "DOWNLOAD_ERROR",
      message: "Failed to download certificate",
    });
  }
});

// Download optimized certificate (with optimized QR code)
router.get("/download-optimized/:fileName", async (req, res) => {
  try {
    const { fileName } = req.params;

    // Convert original filename to optimized filename
    let optimizedFileName = fileName;
    if (fileName.endsWith("_certified.pdf")) {
      optimizedFileName = fileName.replace(
        "_certified.pdf",
        "_certified_optimized_qr.pdf"
      );
    }

    const optimizedPath = path.resolve(
      __dirname,
      "../../python_ocr/certified_certificates",
      optimizedFileName
    );
    const originalPath = path.resolve(
      __dirname,
      "../../python_ocr/certified_certificates",
      fileName
    );

    console.log("Attempting to download optimized file:", optimizedPath);

    try {
      // Try to access optimized version first
      await fs.access(optimizedPath);

      res.setHeader("Content-Type", "application/pdf");
      res.setHeader(
        "Content-Disposition",
        `attachment; filename=${optimizedFileName}`
      );

      const fileStream = require("fs").createReadStream(optimizedPath);
      fileStream.pipe(res);

      console.log("Served optimized certificate:", optimizedFileName);
    } catch (optimizedError) {
      console.log("Optimized version not found, attempting to create it...");

      // Try to create optimized version on-demand
      const { execSync } = require("child_process");
      const pythonExecutable =
        "C:/Users/My/AppData/Local/Programs/Python/Python311/python.exe";
      const pythonDir = path.join(__dirname, "../../python_ocr");

      try {
        // Extract cert ID from filename
        const certIdMatch = fileName.match(/(\d+_\d+_\d+)/);
        if (certIdMatch) {
          const certId = certIdMatch[1];
          console.log(`Creating optimized version for cert ID: ${certId}`);

          const optimizeCommand = `"${pythonExecutable}" qr_optimizer.py optimize "${certId}"`;
          execSync(optimizeCommand, { cwd: pythonDir, timeout: 60000 });

          // Check if optimized version was created
          await fs.access(optimizedPath);

          res.setHeader("Content-Type", "application/pdf");
          res.setHeader(
            "Content-Disposition",
            `attachment; filename=${optimizedFileName}`
          );

          const fileStream = require("fs").createReadStream(optimizedPath);
          fileStream.pipe(res);

          console.log(
            "Created and served optimized certificate:",
            optimizedFileName
          );
        } else {
          throw new Error("Could not extract cert ID from filename");
        }
      } catch (createError) {
        console.log(
          "Failed to create optimized version, serving original:",
          createError.message
        );

        // Fallback to original file
        await fs.access(originalPath);

        res.setHeader("Content-Type", "application/pdf");
        res.setHeader(
          "Content-Disposition",
          `attachment; filename=${fileName}`
        );

        const fileStream = require("fs").createReadStream(originalPath);
        fileStream.pipe(res);
      }
    }
  } catch (error) {
    console.error("Error downloading certificate:", error);
    console.error("Stack trace:", error.stack);
    res.status(500).json({
      success: false,
      error: "DOWNLOAD_ERROR",
      message: "Failed to download certificate",
    });
  }
});

// Bulk certificate upload endpoint
router.post("/bulk-upload", uploadDynamicCertificates, async (req, res) => {
  try {
    const { univId, certificateCount } = req.body;
    const { fileMetadata } = req;

    console.log("\n" + "=".repeat(80));
    console.log("BULK UPLOAD REQUEST RECEIVED");
    console.log("=".repeat(80));

    // Validate university ID
    if (!univId || typeof univId !== "string" || univId.trim().length === 0) {
      console.error("Validation failed: Invalid University ID");
      return res.status(400).json({
        success: false,
        error: "INVALID_UNIV_ID",
        message: "Valid University ID is required",
      });
    }

    // Validate certificate count (if provided)
    if (
      certificateCount &&
      parseInt(certificateCount) !== fileMetadata.totalFiles
    ) {
      console.warn(
        `Certificate count mismatch: expected ${certificateCount}, got ${fileMetadata.totalFiles}`
      );
    }

    // Log upload details
    console.log("Upload Details:");
    console.log(`   University ID: ${univId}`);
    console.log(`   Session ID: ${fileMetadata.sessionId}`);
    console.log(`   Total Files: ${fileMetadata.totalFiles}`);
    console.log(
      `   Total Size: ${(fileMetadata.totalSize / 1024 / 1024).toFixed(2)} MB`
    );
    console.log(`   Upload Directory: ${fileMetadata.uploadDir}`);

    // Generate file manifest
    const manifest = {
      univId: univId.trim(),
      sessionId: fileMetadata.sessionId,
      uploadTimestamp: new Date().toISOString(),
      totalFiles: fileMetadata.totalFiles,
      totalSizeBytes: fileMetadata.totalSize,
      totalSizeMB: (fileMetadata.totalSize / 1024 / 1024).toFixed(2),
      uploadDirectory: fileMetadata.uploadDir,
      files: fileMetadata.files.map((file, index) => ({
        index,
        originalName: file.originalName,
        storedName: file.filename,
        size: file.size,
        sizeMB: (file.size / 1024 / 1024).toFixed(2),
        type: file.mimetype,
        fieldname: file.fieldname,
        relativePath: path.relative(process.cwd(), file.path),
        absolutePath: file.path,
      })),
      status: "uploaded",
      processingStage: "pending_ocr",
    };

    // Save manifest file
    const manifestPath = path.join(
      fileMetadata.uploadDir,
      "upload_manifest.json"
    );
    await fs.writeFile(manifestPath, JSON.stringify(manifest, null, 2));
    console.log(`Manifest saved: ${manifestPath}`);

    // Generate summary report
    const summary = generateSessionReport(manifest);

    // Send success response FIRST
    res.status(200).json({
      success: true,
      message: "Certificates uploaded successfully",
      data: {
        sessionId: fileMetadata.sessionId,
        univId: univId.trim(),
        uploadSummary: {
          totalFiles: fileMetadata.totalFiles,
          totalSize: `${(fileMetadata.totalSize / 1024 / 1024).toFixed(2)} MB`,
          uploadDirectory: fileMetadata.uploadDir,
          manifestPath: manifestPath,
        },
        fileTypes: summary.fileTypes,
        nextSteps: [
          "Files are temporarily stored for OCR processing",
          "OCR text extraction will begin shortly",
          "Hash generation and blockchain storage will follow",
          "Signed tokens and QR codes will be generated",
        ],
        apiEndpoints: {
          getStatus: `/api/issuer/status/${fileMetadata.sessionId}`,
          processOCR: `/api/issuer/process-ocr/${fileMetadata.sessionId}`,
          generateHashes: `/api/issuer/generate-hashes/${fileMetadata.sessionId}`,
        },
      },
    });

    console.log("Response sent to client");
    console.log("=".repeat(80));

    // Trigger robust processing pipeline automatically
    console.log("🚀 Triggering automatic processing pipeline...");

    // Run processing in background (don't wait for completion)
    setImmediate(async () => {
      try {
        const pipelineResult = await processingPipeline.runPipeline(
          fileMetadata.uploadDir
        );
        if (pipelineResult.success) {
          console.log(
            "✅ Automatic processing pipeline completed successfully"
          );
        } else {
          console.error(
            "❌ Automatic processing pipeline failed:",
            pipelineResult.error
          );
        }
      } catch (error) {
        console.error("❌ Pipeline execution error:", error.message);
      }
    });
  } catch (error) {
    console.error("\n" + "=".repeat(80));
    console.error("BULK UPLOAD ERROR");
    console.error("=".repeat(80));
    console.error("Error:", error);
    console.error("Stack:", error.stack);
    console.error("=".repeat(80));

    // Clean up uploaded files on error
    if (req.fileMetadata && req.fileMetadata.uploadDir) {
      try {
        await fs.rmdir(req.fileMetadata.uploadDir, { recursive: true });
        console.log("Cleaned up uploaded files after error");
      } catch (cleanupError) {
        console.error("Failed to cleanup uploaded files:", cleanupError);
      }
    }

    res.status(500).json({
      success: false,
      error: "UPLOAD_PROCESSING_ERROR",
      message: "Failed to process uploaded certificates",
      details:
        process.env.NODE_ENV === "development" ? error.message : undefined,
    });
  }
});

// Manual pipeline trigger endpoint removed. User must run scripts manually.

// Get processing pipeline status
router.get("/pipeline-status/:sessionId", async (req, res) => {
  try {
    const { sessionId } = req.params;
    const uploadBaseDir = process.env.UPLOAD_DIR || "./uploads/tmp";
    const sessionDir = path.join(uploadBaseDir, sessionId);

    const status = await processingPipeline.getPipelineStatus(sessionDir);

    res.json({
      success: true,
      sessionId,
      pipeline: status,
    });
  } catch (error) {
    res.status(500).json({
      success: false,
      error: "PIPELINE_STATUS_ERROR",
      message: error.message,
    });
  }
});

// Get upload session status
router.get("/status/:sessionId", async (req, res) => {
  try {
    const { sessionId } = req.params;

    res.set("Cache-Control", "no-store, no-cache, must-revalidate, private");
    res.set("Expires", "0");
    res.set("Pragma", "no-cache");

    const uploadBaseDir = process.env.UPLOAD_DIR || "./uploads/tmp";
    const sessionDir = path.join(uploadBaseDir, sessionId);
    const manifestPath = path.join(sessionDir, "upload_manifest.json");

    try {
      const stats = await fs.stat(manifestPath);
      const manifestData = await fs.readFile(manifestPath, "utf8");
      const manifest = JSON.parse(manifestData);

      manifest.lastModified = stats.mtime.toISOString();

      let stageMessage = "";
      switch (manifest.processingStage) {
        case "pending_ocr":
          stageMessage = "Extracting text from certificates...";
          break;
        case "ocr_complete":
          stageMessage = "Text extraction complete, generating hashes...";
          break;
        case "pending_hash":
          stageMessage = "Generating secure hashes...";
          break;
        case "hash_complete":
          stageMessage = "Hash generation complete, creating tokens...";
          break;
        case "pending_token":
          stageMessage = "Creating secure tokens...";
          break;
        case "token_complete":
          stageMessage = "Token creation complete, embedding QR codes...";
          break;
        case "pending_qr":
          stageMessage = "Embedding QR codes in certificates...";
          break;
        case "qr_complete":
        case "processing_complete":
          stageMessage =
            "All processing complete! Certificates ready for download.";
          break;
        case "processing_failed":
        case "failed_ocr":
        case "failed_hash":
        case "failed_token":
        case "failed_qr":
          stageMessage = "Processing failed. Please check logs.";
          break;
        default:
          stageMessage = "Processing certificates...";
      }

      res.status(200).json({
        success: true,
        data: {
          sessionId,
          status: manifest.status,
          processingStage: manifest.processingStage,
          stageMessage,
          univId: manifest.univId,
          uploadTimestamp: manifest.uploadTimestamp,
          totalFiles: manifest.totalFiles,
          totalSize: `${manifest.totalSizeMB} MB`,
          error: manifest.error || null,
          summary: generateSessionReport(manifest),
        },
      });
    } catch (fileError) {
      res.status(404).json({
        success: false,
        error: "SESSION_NOT_FOUND",
        message: `Upload session ${sessionId} not found or manifest file missing`,
      });
    }
  } catch (error) {
    console.error("Status Check Error:", error);
    res.status(500).json({
      success: false,
      error: "STATUS_CHECK_ERROR",
      message: "Failed to check upload status",
    });
  }
});

// List all upload sessions for a university
router.get("/sessions/:univId", async (req, res) => {
  try {
    const { univId } = req.params;
    const uploadBaseDir = process.env.UPLOAD_DIR || "./uploads/tmp";

    const dirEntries = await fs.readdir(uploadBaseDir, { withFileTypes: true });
    const sessions = [];

    for (const entry of dirEntries) {
      if (entry.isDirectory() && entry.name.startsWith(`${univId}_`)) {
        const manifestPath = path.join(
          uploadBaseDir,
          entry.name,
          "upload_manifest.json"
        );

        try {
          const manifestData = await fs.readFile(manifestPath, "utf8");
          const manifest = JSON.parse(manifestData);

          sessions.push({
            sessionId: manifest.sessionId,
            uploadTimestamp: manifest.uploadTimestamp,
            totalFiles: manifest.totalFiles,
            totalSize: `${manifest.totalSizeMB} MB`,
            status: manifest.status,
            processingStage: manifest.processingStage,
          });
        } catch {
          continue;
        }
      }
    }

    sessions.sort(
      (a, b) => new Date(b.uploadTimestamp) - new Date(a.uploadTimestamp)
    );

    res.status(200).json({
      success: true,
      data: {
        univId,
        totalSessions: sessions.length,
        sessions,
      },
    });
  } catch (error) {
    console.error("Sessions List Error:", error);
    res.status(500).json({
      success: false,
      error: "SESSIONS_LIST_ERROR",
      message: "Failed to retrieve upload sessions",
    });
  }
});

// Health check for issuer service (Python env check removed)
router.get("/health", async (req, res) => {
  res.status(200).json({
    success: true,
    service: "Issuer Service",
    status: "healthy",
    timestamp: new Date().toISOString(),
    capabilities: [
      "bulk_file_upload",
      "pdf_support",
      "image_support",
      "session_management",
      "manifest_generation",
      // "automatic_ocr_processing" removed
    ],
    limits: {
      maxFileSize: `${
        (parseInt(process.env.MAX_FILE_SIZE) || 10485760) / 1024 / 1024
      }MB`,
      maxFiles: process.env.MAX_FILES || 10000,
      uploadDirectory: process.env.UPLOAD_DIR || "./uploads/tmp",
    },
    // pythonEnvironment removed
  });
});

module.exports = router;
