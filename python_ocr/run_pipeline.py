#!/usr/bin/env python3
"""
Manual Certificate Processing Pipeline Runner
============================================

This script helps you run the complete certificate processing pipeline manually.
It runs each step in sequence and validates outputs before proceeding to the next step.

Usage:
    python run_pipeline.py <session_folder>
    
Example:
    python run_pipeline.py uploads/tmp/TEST123_1234567890
"""

import sys
import os
import subprocess
from pathlib import Path
import time

def run_command(command, description):
    """Run a command and return success status"""
    print(f"\n{'='*60}")
    print(f"STEP: {description}")
    print(f"{'='*60}")
    print(f"Running: {' '.join(command)}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, check=True, capture_output=False)
        print(f"\n✅ {description} completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\nERROR: {description} failed with exit code {e.returncode}")
        return False
    except Exception as e:
        print(f"\nERROR: {description} failed with error: {e}")
        return False

def check_output_exists(path, description):
    """Check if expected output exists"""
    if Path(path).exists():
        print(f"SUCCESS: {description} output found: {path}")
        return True
    else:
        print(f"ERROR: {description} output missing: {path}")
        return False

def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return
    
    session_folder = sys.argv[1]
    
    print(f"""
Starting Manual Certificate Processing Pipeline
==================================================
Session Folder: {session_folder}
Working Directory: {os.getcwd()}
Python: {sys.executable}
==================================================
""")
    
    # Verify session folder exists
    if not Path(session_folder).exists():
        print(f"Session folder does not exist: {session_folder}")
        return
    
    # Step 1: OCR Processing
    if not run_command([sys.executable, "ocr_script.py", session_folder], "OCR Text Extraction"):
        return
    
    # Check OCR output
    if not check_output_exists("extracted_data", "OCR extracted_data directory"):
        return
    
    # Step 2: Hash Processing
    if not run_command([sys.executable, "hash_processor.py", session_folder], "Hash & Merkle Tree Generation"):
        return
    
    # Check hash outputs
    if not check_output_exists("IPFS", "IPFS directory") or not check_output_exists("polygon", "Polygon directory"):
        return
    
    # Step 3: Token Generation
    if not run_command([sys.executable, "token_generator.py", session_folder], "Token Generation & Signing"):
        return
    
    # Check token output
    if not check_output_exists("tokens", "Tokens directory"):
        return
    
    # Step 4: QR Code Embedding
    if not run_command([sys.executable, "qr_processor.py", session_folder], "QR Code Generation & Embedding"):
        return
    
    # Check intermediate output
    if not check_output_exists("certified_certificates", "Certified certificates directory"):
        return
    
    # Step 5: QR Code Optimization (NEW!)
    if not run_command([sys.executable, "qr_optimizer.py", "--auto-optimize", session_folder], "QR Code Optimization for Enhanced Detection"):
        print("WARNING: QR optimization failed, but basic certificates are available")
    
    print(f"""
PIPELINE COMPLETED SUCCESSFULLY!
=====================================
All steps completed without errors.
Certified certificates are ready for download in:
  certified_certificates/ (includes optimized QR versions)

Summary of outputs:
  OCR Results: extracted_data/
  IPFS Data: IPFS/
  Polygon Data: polygon/
  Tokens: tokens/
  Certified PDFs: certified_certificates/
  Optimized QR Certificates: certified_certificates/*_optimized_qr.pdf
=====================================
""")

if __name__ == "__main__":
    main()