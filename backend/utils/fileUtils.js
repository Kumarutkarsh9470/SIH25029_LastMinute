const path = require("path");
const fs = require("fs").promises;

/**
 * Validate University ID format
 * @param {string} univId - University ID to validate
 * @returns {boolean} - Whether the univId is valid
 */
const validateUnivId = (univId) => {
  if (!univId || typeof univId !== "string") {
    return false;
  }

  const trimmed = univId.trim();

  // Basic validation: must be alphanumeric, 3-20 characters
  const univIdRegex = /^[A-Za-z0-9_-]{3,20}$/;
  return univIdRegex.test(trimmed);
};

/**
 * Generate a summary report from upload manifest
 * @param {Object} manifest - Upload manifest object
 * @returns {Object} - Summary report
 */
const generateSessionReport = (manifest) => {
  const fileTypes = {};
  const fileSizes = [];

  manifest.files.forEach((file) => {
    // Count file types
    const extension = path.extname(file.originalName).toLowerCase();
    fileTypes[extension] = (fileTypes[extension] || 0) + 1;

    // Collect file sizes for statistics
    fileSizes.push(file.size);
  });

  // Calculate size statistics
  const totalSize = fileSizes.reduce((sum, size) => sum + size, 0);
  const avgSize = totalSize / fileSizes.length;
  const minSize = Math.min(...fileSizes);
  const maxSize = Math.max(...fileSizes);

  return {
    fileTypes,
    sizeStatistics: {
      total: `${(totalSize / 1024 / 1024).toFixed(2)} MB`,
      average: `${(avgSize / 1024 / 1024).toFixed(2)} MB`,
      minimum: `${(minSize / 1024 / 1024).toFixed(2)} MB`,
      maximum: `${(maxSize / 1024 / 1024).toFixed(2)} MB`,
    },
    counts: {
      totalFiles: manifest.totalFiles,
      pdfFiles: fileTypes[".pdf"] || 0,
      imageFiles: Object.keys(fileTypes)
        .filter((ext) =>
          [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"].includes(
            ext
          )
        )
        .reduce((sum, ext) => sum + fileTypes[ext], 0),
    },
  };
};

/**
 * Get file info without reading the entire file
 * @param {string} filePath - Path to the file
 * @returns {Object} - File information
 */
const getFileInfo = async (filePath) => {
  try {
    const stats = await fs.stat(filePath);
    const parsedPath = path.parse(filePath);

    return {
      name: parsedPath.name,
      extension: parsedPath.ext,
      size: stats.size,
      sizeMB: (stats.size / 1024 / 1024).toFixed(2),
      created: stats.birthtime,
      modified: stats.mtime,
      isFile: stats.isFile(),
      isDirectory: stats.isDirectory(),
    };
  } catch (error) {
    throw new Error(
      `Failed to get file info for ${filePath}: ${error.message}`
    );
  }
};

/**
 * Clean up old upload directories (older than specified days)
 * @param {number} daysOld - Number of days after which to clean up
 * @returns {Object} - Cleanup results
 */
const cleanupOldUploads = async (daysOld = 7) => {
  const uploadBaseDir = process.env.UPLOAD_DIR || "./uploads/tmp";
  const cutoffDate = new Date();
  cutoffDate.setDate(cutoffDate.getDate() - daysOld);

  let cleanedCount = 0;
  let failedCount = 0;
  let totalSizeCleared = 0;

  try {
    const dirEntries = await fs.readdir(uploadBaseDir, { withFileTypes: true });

    for (const entry of dirEntries) {
      if (!entry.isDirectory()) continue;

      const dirPath = path.join(uploadBaseDir, entry.name);
      const stats = await fs.stat(dirPath);

      if (stats.birthtime < cutoffDate) {
        try {
          // Calculate directory size before deletion
          const dirSize = await getDirectorySize(dirPath);
          await fs.rmdir(dirPath, { recursive: true });

          cleanedCount++;
          totalSizeCleared += dirSize;

          console.log(`🧹 Cleaned up old upload directory: ${entry.name}`);
        } catch (cleanupError) {
          failedCount++;
          console.error(
            `❌ Failed to cleanup ${entry.name}:`,
            cleanupError.message
          );
        }
      }
    }

    return {
      success: true,
      cleaned: cleanedCount,
      failed: failedCount,
      totalSizeCleared: `${(totalSizeCleared / 1024 / 1024).toFixed(2)} MB`,
      cutoffDate: cutoffDate.toISOString(),
    };
  } catch (error) {
    return {
      success: false,
      error: error.message,
      cleaned: cleanedCount,
      failed: failedCount,
    };
  }
};

/**
 * Calculate total size of a directory
 * @param {string} dirPath - Directory path
 * @returns {number} - Total size in bytes
 */
const getDirectorySize = async (dirPath) => {
  let totalSize = 0;

  const entries = await fs.readdir(dirPath, { withFileTypes: true });

  for (const entry of entries) {
    const entryPath = path.join(dirPath, entry.name);

    if (entry.isFile()) {
      const stats = await fs.stat(entryPath);
      totalSize += stats.size;
    } else if (entry.isDirectory()) {
      totalSize += await getDirectorySize(entryPath);
    }
  }

  return totalSize;
};

/**
 * Create a safe filename from user input
 * @param {string} filename - Original filename
 * @returns {string} - Sanitized filename
 */
const sanitizeFilename = (filename) => {
  if (!filename || typeof filename !== "string") {
    return "unnamed_file";
  }

  // Remove or replace unsafe characters
  let sanitized = filename
    .replace(/[<>:"/\\|?*]/g, "_") // Replace unsafe characters with underscore
    .replace(/\s+/g, "_") // Replace spaces with underscore
    .replace(/_{2,}/g, "_") // Replace multiple underscores with single
    .replace(/^_+|_+$/g, ""); // Remove leading/trailing underscores

  // Ensure filename is not empty and not too long
  if (sanitized.length === 0) {
    sanitized = "unnamed_file";
  } else if (sanitized.length > 100) {
    const ext = path.extname(sanitized);
    const name = path.basename(sanitized, ext);
    sanitized = name.substring(0, 100 - ext.length) + ext;
  }

  return sanitized;
};

/**
 * Check if file is a valid certificate type
 * @param {string} mimetype - File mimetype
 * @param {string} filename - File name
 * @returns {boolean} - Whether file is valid certificate type
 */
const isValidCertificateFile = (mimetype, filename) => {
  const validMimetypes = [
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/gif",
    "image/bmp",
    "image/tiff",
    "image/webp",
  ];

  const validExtensions = [
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".tiff",
    ".tiff",
    ".webp",
  ];

  const hasValidMimetype = validMimetypes.includes(mimetype);
  const hasValidExtension = validExtensions.some((ext) =>
    filename.toLowerCase().endsWith(ext)
  );

  return hasValidMimetype && hasValidExtension;
};

/**
 * Generate unique session ID
 * @param {string} univId - University ID
 * @returns {string} - Unique session ID
 */
const generateSessionId = (univId) => {
  const timestamp = Date.now();
  const random = Math.random().toString(36).substring(2, 8);
  return `${univId}_${timestamp}_${random}`;
};

/**
 * Parse session ID to extract components
 * @param {string} sessionId - Session ID to parse
 * @returns {Object} - Parsed components
 */
const parseSessionId = (sessionId) => {
  const parts = sessionId.split("_");

  if (parts.length < 2) {
    throw new Error("Invalid session ID format");
  }

  return {
    univId: parts[0],
    timestamp: parseInt(parts[1]),
    random: parts[2] || null,
    date: new Date(parseInt(parts[1])),
    isValid: !isNaN(parseInt(parts[1])),
  };
};

/**
 * Format file size in human readable format
 * @param {number} bytes - Size in bytes
 * @returns {string} - Formatted size string
 */
const formatFileSize = (bytes) => {
  if (bytes === 0) return "0 B";

  const units = ["B", "KB", "MB", "GB", "TB"];
  const k = 1024;
  const decimals = 2;

  const i = Math.floor(Math.log(bytes) / Math.log(k));
  const size = parseFloat((bytes / Math.pow(k, i)).toFixed(decimals));

  return `${size} ${units[i]}`;
};

/**
 * Validate upload manifest structure
 * @param {Object} manifest - Manifest object to validate
 * @returns {Object} - Validation result
 */
const validateManifest = (manifest) => {
  const errors = [];
  const warnings = [];

  // Required fields
  const requiredFields = [
    "univId",
    "sessionId",
    "uploadTimestamp",
    "totalFiles",
    "files",
  ];

  requiredFields.forEach((field) => {
    if (!manifest.hasOwnProperty(field)) {
      errors.push(`Missing required field: ${field}`);
    }
  });

  // Validate files array
  if (manifest.files && Array.isArray(manifest.files)) {
    if (manifest.files.length !== manifest.totalFiles) {
      warnings.push(
        `File count mismatch: manifest says ${manifest.totalFiles}, but ${manifest.files.length} files listed`
      );
    }

    manifest.files.forEach((file, index) => {
      if (!file.originalName || !file.storedName) {
        errors.push(`File ${index} missing required name fields`);
      }

      if (!file.size || typeof file.size !== "number") {
        errors.push(`File ${index} missing or invalid size`);
      }
    });
  } else {
    errors.push("Files must be an array");
  }

  // Validate timestamp
  if (manifest.uploadTimestamp) {
    const timestamp = new Date(manifest.uploadTimestamp);
    if (isNaN(timestamp.getTime())) {
      errors.push("Invalid upload timestamp format");
    }
  }

  return {
    isValid: errors.length === 0,
    errors,
    warnings,
    hasWarnings: warnings.length > 0,
  };
};

module.exports = {
  validateUnivId,
  generateSessionReport,
  getFileInfo,
  cleanupOldUploads,
  getDirectorySize,
  sanitizeFilename,
  isValidCertificateFile,
  generateSessionId,
  parseSessionId,
  formatFileSize,
  validateManifest,
};
