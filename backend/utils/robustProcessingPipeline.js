const { spawn, execSync } = require("child_process");
const path = require("path");
const fs = require("fs").promises;

/**
 * Robust Processing Pipeline with QR-Aware OCR
 * Automatically triggers the complete certificate processing workflow
 */
class RobustProcessingPipeline {
  constructor() {
    this.pythonExecutable =
      "C:/Users/My/AppData/Local/Programs/Python/Python311/python.exe";
    this.pythonDir = path.join(__dirname, "../../python_ocr");
  }

  /**
   * Run complete processing pipeline for a session
   * @param {string} sessionDir - Full path to session directory
   * @returns {Promise<Object>} - Processing results
   */
  async runPipeline(sessionDir) {
    console.log(`🚀 Starting robust processing pipeline for: ${sessionDir}`);

    try {
      const results = {
        success: true,
        steps: {},
        errors: [],
      };

      // Step 1: OCR Text Extraction with QR-Aware OCR
      console.log("📄 Step 1: QR-Aware OCR Text Extraction...");
      const ocrResult = await this.runOCRExtraction(sessionDir);
      results.steps.ocr = ocrResult;

      if (!ocrResult.success) {
        throw new Error(`OCR extraction failed: ${ocrResult.error}`);
      }

      // Step 2: Hash & Merkle Tree Generation
      console.log("🔐 Step 2: Hash & Merkle Tree Generation...");
      const hashResult = await this.runHashGeneration(sessionDir);
      results.steps.hash = hashResult;

      if (!hashResult.success) {
        throw new Error(`Hash generation failed: ${hashResult.error}`);
      }

      // Step 3: Token Generation & Signing
      console.log("🎫 Step 3: Token Generation & Signing...");
      const tokenResult = await this.runTokenGeneration(sessionDir);
      results.steps.token = tokenResult;

      if (!tokenResult.success) {
        throw new Error(`Token generation failed: ${tokenResult.error}`);
      }

      // Step 4: QR Code Generation & Embedding
      console.log("📱 Step 4: QR Code Generation & Embedding...");
      const qrResult = await this.runQRProcessing(sessionDir);
      results.steps.qr = qrResult;

      if (!qrResult.success) {
        throw new Error(`QR processing failed: ${qrResult.error}`);
      }

      // Step 5: QR Code Optimization
      console.log("⚡ Step 5: QR Code Optimization...");
      const optimizeResult = await this.runQROptimization(sessionDir);
      results.steps.optimize = optimizeResult;

      if (!optimizeResult.success) {
        console.warn(`QR optimization failed: ${optimizeResult.error}`);
        // Don't fail entire pipeline for optimization issues
      }

      console.log("✅ Pipeline completed successfully!");
      return results;
    } catch (error) {
      console.error("❌ Pipeline failed:", error.message);
      return {
        success: false,
        error: error.message,
        steps: {},
      };
    }
  }

  /**
   * Run OCR extraction using QR-aware enhanced OCR
   */
  async runOCRExtraction(sessionDir) {
    try {
      const command = `"${this.pythonExecutable}" ocr_script.py "${sessionDir}"`;
      const result = execSync(command, {
        cwd: this.pythonDir,
        timeout: 300000, // 5 minutes timeout
        encoding: "utf8",
      });

      // Check if extracted_data directory exists
      const extractedDataDir = path.join(this.pythonDir, "extracted_data");
      await fs.access(extractedDataDir);

      return {
        success: true,
        output: result.toString(),
        message: "QR-aware OCR extraction completed",
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        output: error.stdout?.toString() || "",
      };
    }
  }

  /**
   * Run hash generation and Merkle tree creation
   */
  async runHashGeneration(sessionDir) {
    try {
      const command = `"${this.pythonExecutable}" hash_processor.py "${sessionDir}"`;
      const result = execSync(command, {
        cwd: this.pythonDir,
        timeout: 120000, // 2 minutes timeout
        encoding: "utf8",
      });

      // Check if IPFS and polygon directories exist
      const ipfsDir = path.join(this.pythonDir, "IPFS");
      const polygonDir = path.join(this.pythonDir, "polygon");
      await fs.access(ipfsDir);
      await fs.access(polygonDir);

      return {
        success: true,
        output: result.toString(),
        message: "Hash generation and Merkle tree creation completed",
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        output: error.stdout?.toString() || "",
      };
    }
  }

  /**
   * Run token generation and digital signing
   */
  async runTokenGeneration(sessionDir) {
    try {
      const command = `"${this.pythonExecutable}" token_generator.py "${sessionDir}"`;
      const result = execSync(command, {
        cwd: this.pythonDir,
        timeout: 120000, // 2 minutes timeout
        encoding: "utf8",
      });

      // Check if tokens directory exists
      const tokensDir = path.join(this.pythonDir, "tokens");
      await fs.access(tokensDir);

      return {
        success: true,
        output: result.toString(),
        message: "Token generation and signing completed",
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        output: error.stdout?.toString() || "",
      };
    }
  }

  /**
   * Run QR code generation and embedding
   */
  async runQRProcessing(sessionDir) {
    try {
      const command = `"${this.pythonExecutable}" qr_processor.py "${sessionDir}"`;
      const result = execSync(command, {
        cwd: this.pythonDir,
        timeout: 180000, // 3 minutes timeout
        encoding: "utf8",
      });

      // Check if certified_certificates directory exists
      const certifiedDir = path.join(this.pythonDir, "certified_certificates");
      await fs.access(certifiedDir);

      return {
        success: true,
        output: result.toString(),
        message: "QR code generation and embedding completed",
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        output: error.stdout?.toString() || "",
      };
    }
  }

  /**
   * Run QR code optimization for enhanced detection
   */
  async runQROptimization(sessionDir) {
    try {
      const command = `"${this.pythonExecutable}" qr_optimizer.py --auto-optimize "${sessionDir}"`;
      const result = execSync(command, {
        cwd: this.pythonDir,
        timeout: 180000, // 3 minutes timeout
        encoding: "utf8",
      });

      return {
        success: true,
        output: result.toString(),
        message: "QR code optimization completed",
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        output: error.stdout?.toString() || "",
      };
    }
  }

  /**
   * Get pipeline status by checking output directories
   */
  async getPipelineStatus(sessionDir) {
    try {
      const status = {
        sessionExists: false,
        ocrCompleted: false,
        hashCompleted: false,
        tokenCompleted: false,
        qrCompleted: false,
        optimizedCompleted: false,
        errors: [],
      };

      // Check if session directory exists
      try {
        await fs.access(sessionDir);
        status.sessionExists = true;
      } catch (error) {
        status.errors.push("Session directory not found");
        return status;
      }

      // Check OCR completion (extracted_data directory)
      try {
        const extractedDataDir = path.join(this.pythonDir, "extracted_data");
        await fs.access(extractedDataDir);
        status.ocrCompleted = true;
      } catch (error) {
        status.errors.push("OCR extraction not completed");
      }

      // Check hash completion (IPFS and polygon directories)
      try {
        const ipfsDir = path.join(this.pythonDir, "IPFS");
        const polygonDir = path.join(this.pythonDir, "polygon");
        await fs.access(ipfsDir);
        await fs.access(polygonDir);
        status.hashCompleted = true;
      } catch (error) {
        status.errors.push("Hash generation not completed");
      }

      // Check token completion (tokens directory)
      try {
        const tokensDir = path.join(this.pythonDir, "tokens");
        await fs.access(tokensDir);
        status.tokenCompleted = true;
      } catch (error) {
        status.errors.push("Token generation not completed");
      }

      // Check QR completion (certified_certificates directory)
      try {
        const certifiedDir = path.join(
          this.pythonDir,
          "certified_certificates"
        );
        await fs.access(certifiedDir);
        status.qrCompleted = true;
      } catch (error) {
        status.errors.push("QR processing not completed");
      }

      // Check optimization completion (look for optimized files)
      try {
        const certifiedDir = path.join(
          this.pythonDir,
          "certified_certificates"
        );
        const files = await fs.readdir(certifiedDir);
        const optimizedFiles = files.filter((f) =>
          f.includes("_optimized_qr.pdf")
        );
        status.optimizedCompleted = optimizedFiles.length > 0;
      } catch (error) {
        status.errors.push("QR optimization status unknown");
      }

      return status;
    } catch (error) {
      return {
        sessionExists: false,
        error: error.message,
        errors: [error.message],
      };
    }
  }
}

module.exports = RobustProcessingPipeline;
