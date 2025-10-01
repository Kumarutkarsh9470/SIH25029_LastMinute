const fs = require("fs").promises;
const path = require("path");

/**
 * Updates the processing stage in the upload manifest
 * @param {string} sessionId - The session ID
 * @param {string} stage - The current processing stage
 * @returns {Promise<void>}
 */
const updateProcessingStage = async (sessionId, stage) => {
  const uploadBaseDir = process.env.UPLOAD_DIR || "./uploads/tmp";
  const manifestPath = path.join(
    uploadBaseDir,
    sessionId,
    "upload_manifest.json"
  );

  try {
    // Read current manifest
    const manifestData = await fs.readFile(manifestPath, "utf8");
    const manifest = JSON.parse(manifestData);

    // Update the processing stage
    manifest.processingStage = stage;
    manifest.status = "processing";

    if (stage === "qr_complete") {
      manifest.status = "completed";
    }

    // Write back the updated manifest
    await fs.writeFile(manifestPath, JSON.stringify(manifest, null, 2));
    console.log(`Updated processing stage for ${sessionId} to ${stage}`);
  } catch (error) {
    console.error(`Failed to update processing stage for ${sessionId}:`, error);
    throw error;
  }
};

module.exports = { updateProcessingStage };
