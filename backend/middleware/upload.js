const multer = require("multer");
const path = require("path");
const fs = require("fs");
const { promisify } = require("util");

const mkdir = promisify(fs.mkdir);
const access = promisify(fs.access);

// Simple global variable to lock session for duration of upload
let currentUploadSession = null;

// File filter to only allow PDFs and images
const fileFilter = (req, file, cb) => {
  const allowedTypes = [
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/gif",
    "image/bmp",
    "image/tiff",
    "image/webp",
  ];

  if (allowedTypes.includes(file.mimetype)) {
    cb(null, true);
  } else {
    cb(
      new Error(
        `Invalid file type: ${file.mimetype}. Only PDF and image files are allowed.`
      ),
      false
    );
  }
};

// Storage configuration with forced session reuse
const storage = multer.diskStorage({
  destination: async (req, file, cb) => {
    try {
      const { univId } = req.body;

      if (!univId) {
        return cb(new Error("University ID is required"), null);
      }

      // If we already have a session for this upload, reuse it
      if (currentUploadSession) {
        console.log(
          `REUSING session ${currentUploadSession.sessionId} for file ${file.originalname}`
        );
        req.uploadDir = currentUploadSession.uploadDir;
        req.sessionId = currentUploadSession.sessionId;
        cb(null, currentUploadSession.uploadDir);
        return;
      }

      // Create a new session for this upload batch
      const timestamp = Date.now();
      const sessionId = `${univId}_${timestamp}`;
      const uploadDir = path.join(
        process.env.UPLOAD_DIR || "./uploads/tmp",
        sessionId
      );

      // Ensure upload directory exists
      try {
        await access(uploadDir);
      } catch {
        await mkdir(uploadDir, { recursive: true });
      }

      // Store session globally for reuse
      currentUploadSession = { uploadDir, sessionId };

      req.uploadDir = uploadDir;
      req.sessionId = sessionId;

      console.log(
        `CREATED NEW session ${sessionId} for file ${file.originalname}`
      );
      cb(null, uploadDir);
    } catch (error) {
      console.error("Error creating upload destination:", error);
      cb(error);
    }
  },

  filename: (req, file, cb) => {
    // Extract original filename and extension
    const originalName = path.parse(file.originalname).name;
    const extension = path.parse(file.originalname).ext;

    // Create unique filename with timestamp
    const timestamp = Date.now();
    const random = Math.floor(Math.random() * 1000000000);
    const filename = `${originalName}_${timestamp}_${random}${extension}`;

    cb(null, filename);
  },
});

// Configure multer with file size and count limits
const upload = multer({
  storage: storage,
  fileFilter: fileFilter,
  limits: {
    fileSize: parseInt(process.env.MAX_FILE_SIZE) || 10 * 1024 * 1024, // 10MB default
    files: parseInt(process.env.MAX_FILES) || 10, // 10 files default
  },
});

// Alternative upload handler for dynamic field names (certificate_0, certificate_1, etc.)
const uploadDynamicCertificates = (req, res, next) => {
  // PRE-CREATE session before multer starts processing
  const { univId } = req.body || {};
  const sessionId = `${univId || "TEST123"}_${Date.now()}`;
  const uploadDir = path.join(
    process.env.UPLOAD_DIR || "./uploads/tmp",
    sessionId
  );

  // Ensure directory exists
  if (!fs.existsSync(uploadDir)) {
    fs.mkdirSync(uploadDir, { recursive: true });
  }

  // LOCK the session globally before any file processing
  currentUploadSession = { uploadDir, sessionId };

  console.log(`PRE-CREATED session ${sessionId} before multer processing`);

  const uploadHandler = upload.any();

  uploadHandler(req, res, (err) => {
    // Clear session after upload completes
    currentUploadSession = null;

    if (err) {
      console.error("Upload error:", err);
      // Handle errors similar to above
      if (err instanceof multer.MulterError) {
        switch (err.code) {
          case "LIMIT_FILE_SIZE":
            return res.status(400).json({
              success: false,
              error: "FILE_TOO_LARGE",
              message: `File size exceeds ${
                (parseInt(process.env.MAX_FILE_SIZE) || 10485760) / 1024 / 1024
              }MB limit`,
            });

          case "LIMIT_FILE_COUNT":
            return res.status(400).json({
              success: false,
              error: "TOO_MANY_FILES",
              message: `Cannot upload more than ${process.env.MAX_FILES} files`,
            });

          default:
            return res.status(400).json({
              success: false,
              error: "UPLOAD_ERROR",
              message: err.message,
            });
        }
      }

      return res.status(400).json({
        success: false,
        error: "INVALID_FILE_TYPE",
        message: err.message,
      });
    }

    console.log(
      `Upload completed. Total files received: ${
        req.files ? req.files.length : 0
      }`
    );

    // Filter only certificate files (those with fieldnames starting with 'certificate_')
    const certificateFiles = req.files.filter((file) =>
      file.fieldname.startsWith("certificate_")
    );

    console.log(
      `Certificate files after filtering: ${certificateFiles.length}`
    );
    certificateFiles.forEach((file, index) => {
      console.log(
        `  ${index + 1}. ${file.originalname} -> ${file.filename} (${
          file.size
        } bytes)`
      );
    });

    if (certificateFiles.length === 0) {
      return res.status(400).json({
        success: false,
        error: "NO_CERTIFICATE_FILES",
        message:
          "No certificate files found. Use field names like certificate_0, certificate_1, etc.",
      });
    }

    // Replace req.files with only certificate files
    req.files = certificateFiles;

    // Add file metadata
    req.fileMetadata = {
      totalFiles: certificateFiles.length,
      totalSize: certificateFiles.reduce((sum, file) => sum + file.size, 0),
      sessionId: req.sessionId,
      uploadDir: req.uploadDir,
      files: certificateFiles.map((file) => ({
        originalName: file.originalname,
        filename: file.filename,
        fieldname: file.fieldname,
        size: file.size,
        mimetype: file.mimetype,
        path: file.path,
      })),
    };

    console.log(
      `Session created: ${req.sessionId} with ${certificateFiles.length} files`
    );

    next();
  });
};

module.exports = {
  upload,
  uploadDynamicCertificates,
};
