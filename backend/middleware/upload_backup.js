const multer = require("multer");
const path = require("path");
const fs = require("fs");
const { promisify } = require("util");

const mkdir = promisify(fs.mkdir);
const access = promisify(fs.access);

// Global session store for the current upload batch
const activeUploadSessions = new Map();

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

// Storage configuration with bulletproof session handling
const storage = multer.diskStorage({
  destination: async (req, file, cb) => {
    try {
      const { univId } = req.body;

      if (!univId) {
        return cb(new Error("University ID is required"), null);
      }

      // Create a unique key for this specific upload request
      // Using multiple factors to ensure uniqueness per upload batch
      const uploadKey = `${req.ip}_${univId}_${req.headers['user-agent']}_${Math.floor(Date.now() / 1000)}`;
      
      // Check if we already have a session for this upload batch
      if (activeUploadSessions.has(uploadKey)) {
        const session = activeUploadSessions.get(uploadKey);
        console.log(`REUSING session ${session.sessionId} for file ${file.originalname}`);
        
        req.uploadDir = session.uploadDir;
        req.sessionId = session.sessionId;
        
        cb(null, session.uploadDir);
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

      // Store session information
      const sessionInfo = { uploadDir, sessionId };
      activeUploadSessions.set(uploadKey, sessionInfo);
      
      // Auto-cleanup after 10 minutes
      setTimeout(() => {
        activeUploadSessions.delete(uploadKey);
      }, 10 * 60 * 1000);

      req.uploadDir = uploadDir;
      req.sessionId = sessionId;

      console.log(`CREATED NEW session ${sessionId} for file ${file.originalname}`);
      console.log(`Upload key: ${uploadKey}`);

      cb(null, uploadDir);
    } catch (error) {
      console.error('Storage destination error:', error);
      cb(error, null);
    }
  },

  filename: (req, file, cb) => {
    // Extract original filename and extension
    const originalName = path.parse(file.originalname);
    const timestamp = Date.now();
    const randomSuffix = Math.round(Math.random() * 1e9);

    // Create filename with timestamp to avoid conflicts
    const filename = `${originalName.name}_${timestamp}_${randomSuffix}${originalName.ext}`;

    cb(null, filename);
  },
});

// Multer configuration for bulk upload
const upload = multer({
  storage: storage,
  fileFilter: fileFilter,
  limits: {
    fileSize: parseInt(process.env.MAX_FILE_SIZE) || 10 * 1024 * 1024, // 10MB default
    files: parseInt(process.env.MAX_FILES) || 10000, // 10000 files default
  },
});

// Middleware to handle bulk certificate upload
const uploadCertificates = (req, res, next) => {
  const uploadHandler = upload.array(
    "certificates",
    parseInt(process.env.MAX_FILES) || 10000
  );

  uploadHandler(req, res, (err) => {
    if (err) {
      // Handle Multer-specific errors
      if (err instanceof multer.MulterError) {
        switch (err.code) {
          case "LIMIT_FILE_SIZE":
            return res.status(400).json({
              success: false,
              error: "FILE_TOO_LARGE",
              message: `File size exceeds ${
                (parseInt(process.env.MAX_FILE_SIZE) || 10485760) / 1024 / 1024
              }MB limit`,
              details: { maxSize: process.env.MAX_FILE_SIZE },
            });

          case "LIMIT_FILE_COUNT":
            return res.status(400).json({
              success: false,
              error: "TOO_MANY_FILES",
              message: `Cannot upload more than ${process.env.MAX_FILES} files`,
              details: { maxFiles: process.env.MAX_FILES },
            });

          case "LIMIT_UNEXPECTED_FILE":
            return res.status(400).json({
              success: false,
              error: "UNEXPECTED_FIELD",
              message:
                'Unexpected file field. Use "certificates" as field name',
            });

          default:
            return res.status(400).json({
              success: false,
              error: "UPLOAD_ERROR",
              message: err.message,
            });
        }
      }

      // Handle custom file filter errors
      return res.status(400).json({
        success: false,
        error: "INVALID_FILE_TYPE",
        message: err.message,
      });
    }

    // Validate that files were uploaded
    if (!req.files || req.files.length === 0) {
      return res.status(400).json({
        success: false,
        error: "NO_FILES",
        message: "No certificate files were uploaded",
      });
    }

    // Add file metadata to request
    req.fileMetadata = {
      totalFiles: req.files.length,
      totalSize: req.files.reduce((sum, file) => sum + file.size, 0),
      sessionId: req.sessionId,
      uploadDir: req.uploadDir,
      files: req.files.map((file) => ({
        originalName: file.originalname,
        filename: file.filename,
        size: file.size,
        mimetype: file.mimetype,
        path: file.path,
      })),
    };

    next();
  });
};

// Alternative upload handler for dynamic field names (certificate_0, certificate_1, etc.)
const uploadDynamicCertificates = (req, res, next) => {
  const uploadHandler = upload.any();

  uploadHandler(req, res, (err) => {
    if (err) {
      console.error('Upload error:', err);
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

    console.log(`Upload completed. Total files received: ${req.files ? req.files.length : 0}`);
    
    // Filter only certificate files (those with fieldnames starting with 'certificate_')
    const certificateFiles = req.files.filter((file) =>
      file.fieldname.startsWith("certificate_")
    );

    console.log(`Certificate files after filtering: ${certificateFiles.length}`);
    certificateFiles.forEach((file, index) => {
      console.log(`  ${index + 1}. ${file.originalname} -> ${file.filename} (${file.size} bytes)`);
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

    console.log(`Session created: ${req.sessionId} with ${certificateFiles.length} files`);

    next();
  });
};

module.exports = {
  uploadCertificates,
  uploadDynamicCertificates,
  upload,
};
