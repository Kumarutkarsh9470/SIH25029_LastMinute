# Manual Certificate Processing Pipeline

## Overview

This is a complete certificate processing pipeline that runs manually via command line. Each step must be run in sequence after uploading certificates via the web frontend.

## Quick Start

### 1. Find Your Session ID

```bash
cd python_ocr
python list_sessions.py
```

This will show all available sessions and their paths.

### 2. Run Complete Pipeline

```bash
python run_pipeline.py uploads/tmp/SESSION_ID
```

Example:

```bash
python run_pipeline.py uploads/tmp/TEST123_1759223760772
```

## Manual Pipeline Steps

### 1. Upload Certificates (Frontend)

- Upload bulk certificates via the web interface
- Note the session folder path from `list_sessions.py`

### 2. OCR Text Extraction

```bash
python ocr_script.py uploads/tmp/SESSION_ID
```

**Output:** `extracted_data/combined_results_YYYYMMDD_HHMMSS.json`

### 3. Hash & Merkle Tree Generation

```bash
python hash_processor.py uploads/tmp/SESSION_ID
```

**Output:**

- `IPFS/certID.json` (hash + merkle proof for each certificate)
- `polygon/tx_TIMESTAMP.json` (merkle root for the batch)

### 4. Token Generation & Signing

```bash
python token_generator.py uploads/tmp/SESSION_ID
```

**Output:** `tokens/certID_token.json` (signed token for each certificate)

### 5. QR Code Generation & Embedding

```bash
python qr_processor.py uploads/tmp/SESSION_ID
```

**Output:** `certified_certificates/certID_certified.pdf` (final certificates with QR codes)

### 6. Download Certificates (Frontend)

- Use the web interface to download the certified PDFs

## Helper Scripts

### List Available Sessions

```bash
python list_sessions.py              # All sessions
python list_sessions.py TEST123      # Sessions for specific university
```

### Run Complete Pipeline

```bash
python run_pipeline.py uploads/tmp/SESSION_ID
```

## File Structure

```
python_ocr/
├── extracted_data/          # OCR results
├── IPFS/                    # Certificate hashes and merkle proofs
├── polygon/                 # Merkle roots per transaction
├── tokens/                  # Signed tokens
├── certified_certificates/  # Final PDFs with QR codes
├── keys/                    # University private/public keys
├── schema_registry/         # Certificate validation schemas
├── list_sessions.py         # Helper to find session IDs
└── run_pipeline.py          # Complete pipeline runner
```

## Troubleshooting

- If any step fails, check the console output for error messages
- Ensure each step produces the expected output before proceeding
- OCR requires Tesseract to be installed and configured
- All dependencies must be installed: `pip install -r requirements.txt`

## Schema Configuration

Edit `schema_registry/certificate_schemas.json` to add new universities or modify field validation rules.
