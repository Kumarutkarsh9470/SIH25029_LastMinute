const fs = require("fs").promises;
const path = require("path");

async function cleanupExtractedData() {
  const extractedDataDir = path.join(__dirname, "..", "extracted_data");
  try {
    // List all session folders
    const sessions = await fs.readdir(extractedDataDir);
    for (const session of sessions) {
      const sessionPath = path.join(extractedDataDir, session);
      const ocr_results = path.join(sessionPath, "ocr_results.json");

      try {
        const stats = await fs.stat(ocr_results);
        const resultData = JSON.parse(await fs.readFile(ocr_results, "utf8"));

        // If the OCR results are invalid (no canonical data), delete the session folder
        if (
          resultData.certificates &&
          resultData.certificates.length > 0 &&
          !resultData.certificates[0].canonical_data
        ) {
          console.log(`Removing invalid session: ${session}`);
          await fs.rm(sessionPath, { recursive: true });
        }
      } catch (err) {
        // If there's an error reading the file or it doesn't exist, delete the session folder
        console.log(`Error with session ${session}, removing: ${err.message}`);
        await fs.rm(sessionPath, { recursive: true });
      }
    }
  } catch (err) {
    console.error("Error during cleanup:", err);
  }
}

module.exports = { cleanupExtractedData };
