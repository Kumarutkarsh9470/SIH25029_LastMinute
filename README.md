## 💻 System Requirements

Before starting, ensure you have:

- **Windows 10/11** (PowerShell available)
- **Node.js** (version 14 or higher) - [Download here](https://nodejs.org/)
- **Python** (version 3.8 or higher) - [Download here](https://python.org/)
- **Git** (optional) - [Download here](https://git-scm.com/)
- **Web Browser** (Chrome, Firefox, Edge, Safari)

## 📥 Installation Guide

### Step 1: Download the Project

**Option A: Download ZIP (Recommended)**

1. Download the project ZIP file from GitHub
2. Extract it to your desired location (e.g., `C:\Users\YourName\Desktop\`)
3. Rename the extracted folder to `Certificate-Verification-System`

**Option B: Clone with Git**

```bash
git clone <repository-url>
cd Certificate-Verification-System
```

### Step 2: Install Node.js Dependencies

**For Backend:**

1. Open **PowerShell** as Administrator
2. Navigate to the backend folder:
   ```powershell
   cd "C:\Users\YourName\Desktop\Certificate-Verification-System\backend"
   ```
3. Install backend dependencies:
   ```powershell
   npm install
   ```

**For Frontend:**

1. In the same PowerShell window, navigate to frontend:
   ```powershell
   cd ..\frontend
   ```
2. Install frontend dependencies:
   ```powershell
   npm install
   ```

### Step 3: Install Python Dependencies

1. Navigate to the Python OCR folder:

   ```powershell
   cd ..\python_ocr
   ```

2. **Create a Python Virtual Environment (Recommended):**

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

   If you get an execution policy error, run:

   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```

3. **Install Python packages:**

   ```powershell
   pip install -r requirements.txt
   ```

4. **Install additional required packages:**
   ```powershell
   pip install opencv-python pytesseract pillow qrcode pymongo cryptography
   ```

### Step 4: Install Tesseract OCR

1. **Download Tesseract:**

   - Go to: https://github.com/UB-Mannheim/tesseract/wiki
   - Download the Windows installer
   - Install to default location: `C:\Program Files\Tesseract-OCR`

2. **Add Tesseract to System PATH:**

   - Press `Win + R`, type `sysdm.cpl`, press Enter
   - Click "Environment Variables"
   - Under "System variables", find "Path", click "Edit"
   - Click "New" and add: `C:\Program Files\Tesseract-OCR`
   - Click "OK" on all windows

3. **Verify Tesseract installation:**
   ```powershell
   tesseract --version
   ```

### Step 5: Create Required Directories

Navigate back to the python_ocr folder and create missing directories:

```powershell
cd "C:\Users\YourName\Desktop\Certificate-Verification-System\python_ocr"
mkdir certified_certificates, tokens, verification_results, extracted_data -Force
```

## 📁 Project Structure

```
Certificate-Verification-System/
├── backend/                    # Node.js Express server
│   ├── routes/                # API endpoints
│   ├── middleware/            # File upload handling
│   ├── utils/                 # Processing pipeline
│   └── uploads/               # Temporary file storage
├── frontend/                  # React web application
│   ├── src/                   # React components
│   ├── public/                # Static files
│   └── build/                 # Production build
├── python_ocr/                # Python processing scripts
│   ├── certified_certificates/ # Generated certificates
│   ├── tokens/                # Verification tokens
│   ├── verification_results/  # Verification outputs
│   ├── keys/                  # Cryptographic keys
│   ├── schema_registry/       # Certificate schemas
│   └── utils/                 # Utility functions
└── README.md                  # This file
```

## 🚀 Running the Application

### Step 1: Start the Backend Server

1. Open **PowerShell** and navigate to backend:
   ```powershell
   cd "C:\Users\YourName\Desktop\Certificate-Verification-System\backend"
   npm start
   ```
2. You should see:
   ```
   Server running on port 5000
   Backend ready for certificate processing
   ```

### Step 2: Start the Frontend Application

1. Open a **new PowerShell window** and navigate to frontend:

   ```powershell
   cd "C:\Users\YourName\Desktop\Certificate-Verification-System\frontend"
   npm start
   ```

2. Your browser should automatically open to: `http://localhost:3000`

### Step 3: Verify Python Environment

1. Open a **third PowerShell window** and navigate to python_ocr:
   ```powershell
   cd "C:\Users\YourName\Desktop\Certificate-Verification-System\python_ocr"
   .\venv\Scripts\Activate.ps1
   python --version
   ```

Now you're ready to use the system!

## 📖 Usage Guide

### For Certificate Issuers (Universities/Institutions)

1. **Access the Issuer Interface:**

   - Open your browser to `http://localhost:3000`
   - Click on "Certificate Issuer"

2. **Upload Certificates:**
   NOTE : Here, Only Universityid - TEST123 and those certificatess in testing folder given will work because in schem registry we have registered that only for now.
   \*\* In University Id enter TEST123. While uploading certificates only upload testing folder certificates. (testing folder is given, please download it.)

   - Enter your University ID. (TEST123)
   - Select PDF certificate files to upload(testing folder given, use that only)
   - Click "Upload Certificates"

3. **Python Script run:**
   Once you upload thee certificates , it will direct you to a different web page where loading will be occuring. You have to return to your codebase, open a new terminal/command prompt(preferred) and do the following :
   1.Go to project root directory(if you are not)
   2.Go to python_ocr directory using - cd python_ocr (inside root directory's terminal)
   3.Then run, python list_sessions.py
   4.List of commands will appear something like this : Process latest session:
   python run_pipeline.py ..\backend\uploads\tmp\TEST123_1759299710440

Process individual steps:
python ocr_script.py ..\backend\uploads\tmp\TEST123_1759299710440
python hash_processor.py ..\backend\uploads\tmp\TEST123_1759299710440
python token_generator.py ..\backend\uploads\tmp\TEST123_1759299710440
python qr_processor.py ..\backend\uploads\tmp\TEST123_1759299710440

You have to look into Process latest session: , there you will see something like this- python run_pipeline.py ..\backend\uploads\tmp\TEST123_1759299710440
Just copy it and paste inside same terminal. The frontend will now show the issued certificates, download them. 4. **Download Results:**

- Wait for processing to complete
- Download the certified PDFs with embedded QR codes
- Share these with certificate holders

### For Certificate Verification

1. **Access the Verifier Interface:**

   - Go to `http://localhost:3000`
   - Click on "Certificate Verifier"

2. **Upload Certificate for Verification:**

   - Select a certified PDF file
   - Click "Verify Certificate"

3. **View Verification Results:**
   - QR Code verification status
   - OCR hash verification
   - Merkle proof validation
   - Overall authenticity result

## 🛠️ Troubleshooting

### Common Issues and Solutions

**1. "npm is not recognized"**

- Install Node.js from nodejs.org
- Restart PowerShell after installation

**2. "python is not recognized"**

- Install Python from python.org
- Check "Add Python to PATH" during installation
- Restart PowerShell

**3. "tesseract is not recognized"**

- Install Tesseract OCR
- Add `C:\Program Files\Tesseract-OCR` to system PATH
- Restart PowerShell

**4. "Execution policy" error with PowerShell**

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**5. "Module not found" Python errors**

```powershell
cd python_ocr
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**6. Backend fails to start**

- Check if port 5000 is available
- Close other applications using port 5000
- Try running: `netstat -ano | findstr :5000`

**7. Frontend fails to start**

- Check if port 3000 is available
- Try deleting `node_modules` and running `npm install` again

**8. OCR processing fails**

- Ensure Tesseract is installed and in PATH
- Check that input PDFs are readable
- Verify Python packages are installed
