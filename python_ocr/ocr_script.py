import os
import sys
import json
import re
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import logging
from schema_registry.schema_validator import SchemaRegistry

import pytesseract
from pdf2image import convert_from_path
from PIL import Image
import cv2
import numpy as np
import fitz
from dotenv import load_dotenv

# Import QR-aware OCR
from qr_aware_enhanced_ocr import QRAwareEnhancedOCR

# Load environment variables
load_dotenv()

# Configure paths

# Always use absolute paths relative to this script's location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TESSERACT_PATH = os.getenv('TESSERACT_PATH', r'C:\Program Files\Tesseract-OCR\tesseract.exe')
POPPLER_PATH = os.getenv('POPPLER_PATH', None)
UPLOAD_DIR = os.getenv('UPLOAD_DIR', os.path.abspath(os.path.join(BASE_DIR, '../backend/uploads/tmp')))
OUTPUT_DIR = os.getenv('OUTPUT_DIR', os.path.abspath(os.path.join(BASE_DIR, './extracted_data')))
LOG_DIR = os.getenv('LOG_DIR', os.path.abspath(os.path.join(BASE_DIR, './logs')))

# Set tesseract path and verify it exists
if not os.path.exists(TESSERACT_PATH):
    raise RuntimeError(f"Tesseract not found at: {TESSERACT_PATH}")

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
print(f"Using Tesseract at: {TESSERACT_PATH}")

# Create necessary directories
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Configure logging with UTF-8 encoding and proper buffer handling
log_file = os.path.join(LOG_DIR, f'ocr_log_{datetime.now().strftime("%Y%m%d")}.log')

# Clear any existing handlers to prevent conflicts
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# Create logger with file handler only to prevent buffer conflicts
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8')
    ]
)

# Configure encoding for Windows console compatibility
if sys.platform.startswith('win'):
    try:
        # Force UTF-8 encoding for Windows console output
        import codecs
        sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())
        sys.stderr = codecs.getwriter("utf-8")(sys.stderr.detach())
    except:
        # Fallback for older Python versions or when stdout is already wrapped
        pass
logger = logging.getLogger(__name__)


class CertificateOCR:
    """OCR processor for certificate documents with QR-aware schema-based extraction"""
    
    def __init__(self):
        # Initialize QR-aware enhanced OCR
        self.qr_aware_ocr = QRAwareEnhancedOCR()
        
        # Legacy patterns as fallback only (kept for compatibility)
        self.legacy_field_patterns = {
            'studentName': [
                r'Name\s*[-—]\s*([A-Za-z][A-Za-z\s.]+)',  # Greedy, allow dots
                    r'name\s*:?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
                    r'student\s*name\s*:?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
                r'this\s+is\s+to\s+certify\s+that\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            ],
            'rollNumber': [
                r'Roll\s*no\.\s*[-—]\s*(\d+)',
                r'roll\s*(?:no|number|num)\.?\s*:?\s*(\d+)',
                r'registration\s*(?:no|number)\.?\s*:?\s*(\d+)',
                r'reg\.?\s*no\.?\s*:?\s*(\d+)',
                r'student\s*id\s*:?\s*(\d+)',
                r'(\d{8,12})',  # Generic long number pattern for roll numbers
            ],
            'courseName': [
                r'Course\s*[-—]\s*([^\n]+?)(?:\s*Department|$)',
                r'course\s*:?\s*([A-Z][A-Za-z\s]+?)(?:\n|degree|diploma|department)',
                r'program\s*:?\s*([A-Z][A-Za-z\s]+?)(?:\n|degree|department)',
                r'degree\s*in\s+([A-Z][A-Za-z\s]+?)(?:\n|with|department)',
            ],
            'universityID': [
                r'certificate\s*(?:no|number|id)\.?\s*:?\s*(\w+)',
                r'cert\.?\s*(?:no|id)\.?\s*:?\s*(\w+)',
                r'serial\s*(?:no|number)\.?\s*:?\s*(\w+)',
                r'(\bTEST123\b)'  # Add explicit pattern for TEST123
            ],
            'grade': [
                r'Grade\s*[—-]\s*([\d.]+)',
                r'grade\s*:?\s*([A-F][+-]?)',
                r'cgpa\s*:?\s*([\d.]+)',
                r'percentage\s*:?\s*([\d.]+%?)',
                r'marks\s*:?\s*([\d.]+)',
                r'gpa\s*:?\s*([\d.]+)',
            ],
            'dateOfIssue': [
                r'date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'dated\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{2,4})',
            ]
        }
    
    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR results"""
        try:
            # Convert PIL image to OpenCV format
            img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Convert to grayscale
            gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
            
            # Apply adaptive thresholding
            thresh = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 11, 2
            )
            
            # Denoise
            denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)
            
            # Convert back to PIL Image
            processed_image = Image.fromarray(denoised)
            
            return processed_image
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {e}. Using original image.")
            return image
    
    def extract_text_from_image(self, image: Image.Image) -> Dict[str, any]:
        """Extract text from image using OCR with multiple strategies"""
        try:
            start_time = time.time()
            
            # Strategy 1: Try direct OCR with different PSM modes
            psm_modes = [6, 4, 8, 3]  # Different page segmentation modes
            best_result = None
            best_score = 0
            
            for psm in psm_modes:
                try:
                    config = f'--psm {psm}'
                    text = pytesseract.image_to_string(image, config=config)
                    
                    # Score this result based on certificate patterns
                    score = self._score_ocr_result(text)
                    
                    if score > best_score:
                        best_score = score
                        best_result = {
                            'raw_text': text,
                            'confidence': min(95, 70 + score * 5),  # Convert score to confidence
                            'processing_time': round(time.time() - start_time, 2),
                            'method': f'direct_psm_{psm}',
                            'score': score
                        }
                        
                    print(f"   📊 PSM {psm}: score={score:.1f}, patterns found")
                    
                except Exception as e:
                    print(f"   ❌ PSM {psm} failed: {e}")
                    continue
            
            if best_result and best_score >= 3:
                print(f"   ✅ Using best direct result (score={best_score:.1f})")
                return best_result
            
            # Strategy 2: Try preprocessing if direct methods fail
            print(f"   🔧 Trying preprocessing (best_score={best_score:.1f})")
            processed_image = self.preprocess_image(image)
            
            # Perform OCR with detailed data
            ocr_data = pytesseract.image_to_data(
                processed_image, 
                output_type=pytesseract.Output.DICT,
                config='--psm 6'
            )
            
            # Extract text
            raw_text = pytesseract.image_to_string(processed_image)
            
            # Calculate average confidence
            confidences = [conf for conf in ocr_data['conf'] if conf != -1]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            processing_time = time.time() - start_time
            
            return {
                'raw_text': raw_text,
                'confidence': round(avg_confidence, 2),
                'processing_time': round(processing_time, 2),
                'ocr_data': ocr_data,
                'method': 'preprocessed'
            }
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return {
                'raw_text': '',
                'confidence': 0,
                'processing_time': 0,
                'error': str(e)
            }
    
    def _score_ocr_result(self, text: str) -> float:
        """Score OCR result based on certificate patterns"""
        score = 0.0
        
        # Check for key certificate patterns (each worth 1 point)
        patterns = [
            ('Name —', 1.0),
            ('Roll no. —', 1.0), 
            ('Course —', 1.0),
            ('Department —', 1.0),
            ('Grade —', 1.0),
            # Bonus points for finding actual values
            (r'\d{9}', 0.5),  # Roll number
            (r'\d+\.\d+', 0.5),  # Grade
        ]
        
        import re
        for pattern, points in patterns:
            if '—' in pattern:
                # Exact match for em-dash patterns
                if pattern in text:
                    score += points
            else:
                # Regex match for value patterns
                if re.search(pattern, text):
                    score += points
        
        # Penalty for too much noise
        if len(text) > 0:
            noise_chars = [c for c in text if not c.isalnum() and c not in ' \n—.-']
            noise_ratio = len(noise_chars) / len(text)
            if noise_ratio > 0.15:
                score -= noise_ratio * 2
                
        return max(0, score)
    
    def _is_clean_ocr_result(self, text: str) -> bool:
        """Check if OCR result looks clean and structured"""
        # Check for common patterns that indicate clean certificate text
        clean_indicators = [
            'Name —' in text or 'Name — ' in text,
            'Roll no. —' in text or 'Roll no. — ' in text, 
            'Course —' in text or 'Course — ' in text,
            'Department —' in text or 'Department — ' in text,
            'Grade —' in text or 'Grade — ' in text
        ]
        
        # Check for noise patterns that indicate bad OCR
        noise_chars = [c for c in text if not c.isalnum() and c not in ' \n—.-']
        noise_ratio = len(noise_chars) / len(text) if len(text) > 0 else 1
        
        noise_patterns = [
            noise_ratio > 0.2,  # Too many special characters
            text.count('\n') > 20,  # Too many line breaks for a certificate
            len(text.split()) < 5,  # Too few words
            text.count('<=') > 0 or text.count('=}') > 0,  # OCR artifacts
        ]
        
        # Consider clean if we have certificate patterns and minimal noise
        clean_score = sum(clean_indicators)
        has_noise = any(noise_patterns)
        
        print(f"   📊 OCR Quality Check: clean_patterns={clean_score}/5, has_noise={has_noise}, noise_ratio={noise_ratio:.2f}")
        
        return clean_score >= 3 and not has_noise
    
    def extract_fields(self, text: str) -> Dict[str, Optional[str]]:
        """Extract specific fields from text using regex patterns"""
        extracted_fields = {}
        lines = text.split('\n')
        text_normalized = ' '.join(lines)

        # Extract fields using patterns
        for field, patterns in self.field_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, text_normalized, re.IGNORECASE)
                if match:
                    value = match.group(1).strip()
                    # Post-process studentName to remove trailing roll info and numbers
                    if field == 'studentName':
                        # Remove trailing 'Roll', 'Roll no.', 'Roll number', and numbers
                        value = re.split(r'\bRoll(\s*no\.?|\s*number)?\b|\d+', value, flags=re.IGNORECASE)[0].strip()
                        # Remove any trailing non-alpha chars
                        value = re.sub(r'[^A-Za-z\s.]+$', '', value).strip()
                        # Remove leading/trailing dots and extra spaces
                        value = value.strip('. ').replace('  ', ' ')
                        # If still not valid, keep only alphabetic words
                        if not re.match(r'^[A-Za-z\s]+$', value):
                            value = ' '.join([w for w in value.split() if w.isalpha()])
                    # Format fields according to their expected types
                    if field == 'grade':
                        try:
                            value = float(value)
                        except ValueError:
                            continue
                    elif field == 'dateOfIssue':
                        try:
                            parsed_date = datetime.strptime(value, '%Y-%m-%d')
                            value = parsed_date.strftime('%Y-%m-%d')
                        except ValueError:
                            date_formats = ['%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%d-%m-%Y', '%m-%d-%Y']
                            for fmt in date_formats:
                                try:
                                    parsed_date = datetime.strptime(value, fmt)
                                    value = parsed_date.strftime('%Y-%m-%d')
                                    break
                                except ValueError:
                                    continue
                    extracted_fields[field] = value
                    break

        # Fallback for studentName if not found
        if 'studentName' not in extracted_fields:
            for line in lines:
                if line.strip().lower().startswith('name') and '\u2014' in line:
                    possible_name = line.split('\u2014', 1)[1].strip()
                    if possible_name:
                        # Remove trailing roll info and numbers
                        possible_name = re.split(r'\bRoll(\s*no\.?|\s*number)?\b|\d+', possible_name, flags=re.IGNORECASE)[0].strip()
                        possible_name = re.sub(r'[^A-Za-z\s.]+$', '', possible_name).strip()
                        possible_name = possible_name.strip('. ').replace('  ', ' ')
                        if not re.match(r'^[A-Za-z\s]+$', possible_name):
                            possible_name = ' '.join([w for w in possible_name.split() if w.isalpha()])
                        extracted_fields['studentName'] = possible_name
                        break

        # Set default universityID if not found
        if 'universityID' not in extracted_fields:
            extracted_fields['universityID'] = 'TEST123'

        # Set current date for dateOfIssue if not found
        if 'dateOfIssue' not in extracted_fields:
            extracted_fields['dateOfIssue'] = datetime.now().strftime('%Y-%m-%d')

        # Debug log for extracted fields
        logger.info(f"Extracted fields: {extracted_fields}")
        print(f"   ✓ Extracted fields: {extracted_fields}")
        return extracted_fields
    
    def extract_fields_schema_aware(self, text: str, university_id: str) -> Dict[str, Optional[str]]:
        """Extract fields using university-specific schema patterns (enhanced approach)"""
        extracted_fields = {}
        
        # University-specific extraction patterns
        if university_id == "TEST123":
            extraction_patterns = {
                'studentName': 'Name — ',
                'rollNumber': 'Roll no. — ',
                'courseName': 'Course — ',
                'department': 'Department — ',
                'grade': 'Grade — '
            }
            
            # Extract each field using exact patterns
            for field_name, pattern in extraction_patterns.items():
                if pattern in text:
                    start_idx = text.find(pattern) + len(pattern)
                    end_idx = text.find('\n', start_idx)
                    
                    if end_idx == -1:
                        value = text[start_idx:].strip()
                    else:
                        value = text[start_idx:end_idx].strip()
                    
                    # Convert grade to number
                    if field_name == 'grade':
                        try:
                            value = float(value)
                        except ValueError:
                            continue
                    
                    # Clean up extracted values
                    value = self._clean_extracted_value(field_name, value)
                    
                    extracted_fields[field_name] = value
                    print(f"   ✓ Schema-aware extracted {field_name}: {repr(value)}")
                else:
                    print(f"   ✗ Pattern '{pattern}' not found for {field_name}")
            
            # Add university-specific defaults
            extracted_fields['universityID'] = university_id
            extracted_fields['dateOfIssue'] = datetime.now().strftime('%Y-%m-%d')
            
        else:
            # Fallback to legacy pattern matching for other universities
            print(f"   ⚠️  No schema-aware patterns for {university_id}, using legacy extraction")
            extracted_fields = self.extract_fields_legacy(text)
            extracted_fields['universityID'] = university_id
        
        # Set certID if not already set
        if 'certID' not in extracted_fields:
            extracted_fields['certID'] = 'unknown'
            
        logger.info(f"Schema-aware extracted fields for {university_id}: {extracted_fields}")
        return extracted_fields
    
    def _clean_extracted_value(self, field_name: str, value: str) -> str:
        """Clean up extracted values to remove OCR noise"""
        if not isinstance(value, str):
            return value
            
        # General cleanup
        value = value.strip()
        
        # Field-specific cleaning
        if field_name == 'studentName':
            # Keep only alphabetic words and spaces
            words = value.split()
            clean_words = []
            for word in words:
                # Keep words that are mostly alphabetic and reasonable length
                if (len(word) >= 2 and 
                    sum(c.isalpha() for c in word) / len(word) > 0.8 and
                    len(word) <= 15):  # Reasonable name length
                    # Remove any remaining non-alphabetic characters
                    clean_word = ''.join(c for c in word if c.isalpha())
                    if len(clean_word) >= 2:  # Must have at least 2 letters
                        clean_words.append(clean_word)
            return ' '.join(clean_words)
            
        elif field_name == 'rollNumber':
            # Extract only the numeric part
            import re
            numbers = re.findall(r'\d+', value)
            if numbers:
                # Take the longest number (likely the roll number)
                longest_number = max(numbers, key=len)
                # Verify it looks like a reasonable roll number (6-12 digits)
                if 6 <= len(longest_number) <= 12:
                    return longest_number
            return value
            
        elif field_name in ['courseName', 'department']:
            # Remove common OCR noise but keep the main content
            # Split by spaces and keep reasonable words
            words = value.split()
            clean_words = []
            for word in words:
                # Keep words that don't look like OCR noise
                if len(word) >= 2:
                    # Known good patterns
                    if word in ['B.Tech', 'M.Tech', 'Ph.D', 'B.A', 'M.A', 'B.Sc', 'M.Sc', 'DSAI', 'CSE', 'ECE']:
                        clean_words.append(word)
                    # Words that are mostly alphabetic
                    elif (sum(c.isalpha() for c in word) / len(word) > 0.7 and
                          not any(x in word.lower() for x in ['ee', 'fh', 'ic', 'mes', 'ls'])):  # Common OCR noise
                        clean_words.append(word)
            return ' '.join(clean_words)
        
        return value
    
    def extract_fields_legacy(self, text: str) -> Dict[str, Optional[str]]:
        """Legacy field extraction using the old patterns (fallback only)"""
        extracted_fields = {}
        lines = text.split('\n')
        text_normalized = ' '.join(lines)

        # Extract fields using legacy patterns
        for field, patterns in self.legacy_field_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, text_normalized, re.IGNORECASE)
                if match:
                    value = match.group(1).strip()
                    # Post-process studentName to remove trailing roll info and numbers
                    if field == 'studentName':
                        # Remove trailing 'Roll', 'Roll no.', 'Roll number', and numbers
                        value = re.split(r'\bRoll(\s*no\.?|\s*number)?\b|\d+', value, flags=re.IGNORECASE)[0].strip()
                        # Remove any trailing non-alpha chars
                        value = re.sub(r'[^A-Za-z\s.]+$', '', value).strip()
                        # Remove leading/trailing dots and extra spaces
                        value = value.strip('. ').replace('  ', ' ')
                        # If still not valid, keep only alphabetic words
                        if not re.match(r'^[A-Za-z\s]+$', value):
                            value = ' '.join([w for w in value.split() if w.isalpha()])
                    # Format fields according to their expected types
                    if field == 'grade':
                        try:
                            value = float(value)
                        except ValueError:
                            continue
                    elif field == 'dateOfIssue':
                        try:
                            parsed_date = datetime.strptime(value, '%Y-%m-%d')
                            value = parsed_date.strftime('%Y-%m-%d')
                        except ValueError:
                            date_formats = ['%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%d-%m-%Y', '%m-%d-%Y']
                            for fmt in date_formats:
                                try:
                                    parsed_date = datetime.strptime(value, fmt)
                                    value = parsed_date.strftime('%Y-%m-%d')
                                    break
                                except ValueError:
                                    continue
                    extracted_fields[field] = value
                    break

        # Fallback for studentName if not found
        if 'studentName' not in extracted_fields:
            for line in lines:
                if line.strip().lower().startswith('name') and '\u2014' in line:
                    possible_name = line.split('\u2014', 1)[1].strip()
                    if possible_name:
                        # Remove trailing roll info and numbers
                        possible_name = re.split(r'\bRoll(\s*no\.?|\s*number)?\b|\d+', possible_name, flags=re.IGNORECASE)[0].strip()
                        possible_name = re.sub(r'[^A-Za-z\s.]+$', '', possible_name).strip()
                        possible_name = possible_name.strip('. ').replace('  ', ' ')
                        if not re.match(r'^[A-Za-z\s]+$', possible_name):
                            possible_name = ' '.join([w for w in possible_name.split() if w.isalpha()])
                        extracted_fields['studentName'] = possible_name
                        break

        # Set default universityID if not found
        if 'universityID' not in extracted_fields:
            extracted_fields['universityID'] = 'TEST123'

        # Set current date for dateOfIssue if not found
        if 'dateOfIssue' not in extracted_fields:
            extracted_fields['dateOfIssue'] = datetime.now().strftime('%Y-%m-%d')

        return extracted_fields
    
    def detect_university_id(self, text: str) -> str:
        """Detect university ID from certificate content"""
        # For now, default to TEST123 but can be extended
        # Could look for specific university patterns, logos, etc.
        if 'TEST123' in text.upper():
            return 'TEST123'
        elif 'UNIV456' in text.upper():
            return 'UNIV456'
        else:
            # Default assumption for our current setup
            return 'TEST123'
    
    def detect_university_id_from_filename(self, filename: str) -> str:
        """
        Detect university ID from filename patterns
        """
        # Extract numeric part if present (e.g., 1_1759257963089_463851031 -> TEST123)
        # For now, default to TEST123 for all certificates
        return 'TEST123'
    
    def process_pdf(self, pdf_path: str, schema_registry: SchemaRegistry) -> List[Dict]:
        """Process PDF file and extract certificate data using QR-aware enhanced OCR"""
        try:
            logger.info(f"Processing PDF: {pdf_path}")
            print(f"   📄 Processing PDF: {os.path.basename(pdf_path)}")
            cert_id = os.path.splitext(os.path.basename(pdf_path))[0]
            
            # Use QR-aware enhanced OCR for clean extraction
            print(f"   🔍 Using QR-aware enhanced OCR...")
            
            # Detect university ID
            university_id = self.detect_university_id_from_filename(cert_id)
            
            # Extract using QR-aware method
            qr_aware_result = self.qr_aware_ocr.extract_certificate_data(pdf_path, university_id)
            
            if not qr_aware_result["success"]:
                print(f"   ❌ QR-aware OCR failed: {qr_aware_result.get('error', 'Unknown error')}")
                logger.error(f"QR-aware OCR failed for {pdf_path}: {qr_aware_result.get('error')}")
                return []
            
            # Get the extracted data
            canonical_data = qr_aware_result["canonical_data"]
            raw_fields = qr_aware_result["raw_fields"]
            
            # Ensure cert_id is set
            canonical_data['certID'] = cert_id
            raw_fields['certID'] = cert_id
            
            print(f"   ✅ QR-aware extraction successful")
            print(f"   📋 Extracted fields: {list(raw_fields.keys())}")
            
            # Validate against schema if available
            schema_validation = None
            if university_id and schema_registry:
                is_valid, errors = schema_registry.validate_certificate_data(
                    university_id,
                    canonical_data
                )
                
                if not is_valid:
                    logger.warning(f"Schema validation failed for {pdf_path}: {errors}")
                    print(f"     ⚠️  Schema validation warning: {errors}")
                else:
                    print(f"     ✅ Schema validation passed")
                    
                schema_validation = {
                    'is_valid': is_valid,
                    'errors': errors
                }
            
            # Create result structure
            result = {
                'page_number': 1,
                'raw_data': raw_fields,
                'canonical_data': canonical_data,
                'schema_validation': schema_validation,
                'raw_text': qr_aware_result.get('extracted_text', ''),
                'confidence': 95,  # High confidence for QR-aware extraction
                'processing_time': 0.5,  # Placeholder
                'timestamp': datetime.now().isoformat(),
                'source_file': os.path.basename(pdf_path),
                'file_type': 'pdf',
                'extraction_method': 'qr_aware_enhanced'
            }
            
            return [result]
            
        except Exception as e:
            logger.error(f"Failed to process PDF {pdf_path}: {e}")
            print(f"   ❌ PDF processing failed: {e}")
            return []


def process_session_folder(session_folder, ocr_processor, schema_registry):
    """
    Process all PDF files in a session folder and return a flat list of results for all pages of all PDFs.
    Handles errors robustly and logs them. Skips non-PDF files.
    """
    session_path = Path(session_folder)
    results = []
    if not session_path.exists() or not session_path.is_dir():
        logger.error(f"Session folder does not exist or is not a directory: {session_folder}")
        return results
    pdf_files = list(session_path.glob("*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in session folder: {session_folder}")
        return results
    for file in pdf_files:
        try:
            cert_results = ocr_processor.process_pdf(str(file), schema_registry)
            if cert_results:
                results.extend(cert_results)
            else:
                logger.warning(f"No results extracted from PDF: {file.name}")
        except Exception as e:
            logger.error(f"Failed to process {file.name}: {e}")
    return results


def main():
    """Main function to process session folder from command line"""
    if len(sys.argv) != 2:
        print("Usage: python ocr_script.py <session_folder_path>")
        print("Example: python ocr_script.py uploads/tmp/TEST123_1234567890")
        return
    
    session_folder = sys.argv[1]
    
    print("🔍 Starting OCR text extraction...")
    print(f"📁 Processing session: {session_folder}")
    
    logger.info("Starting OCR processing...")
    logger.info(f"Processing session: {session_folder}")
    
    # Initialize OCR processor and schema registry
    ocr_processor = CertificateOCR()
    schema_path = os.path.join(os.path.dirname(__file__), "schema_registry", "certificate_schemas.json")
    schema_registry = SchemaRegistry(schema_path)
    
    print(f"📋 Schema registry loaded from: {os.path.basename(schema_path)}")
    logger.info(f"Loaded schema registry from: {schema_path}")
    
    # Process the specific session folder
    try:
        print("📊 Starting certificate extraction...")
        results = process_session_folder(session_folder, ocr_processor, schema_registry)
        
        if not results:
            print("❌ No results extracted from session folder")
            logger.warning("No results extracted from session folder")
            return
        
        print(f"✅ Successfully extracted {len(results)} certificate records")
        
        # Save combined results to python_ocr/extracted_data
        script_dir = os.path.dirname(os.path.abspath(__file__))
        combined_output_dir = os.path.join(script_dir, 'extracted_data')
        os.makedirs(combined_output_dir, exist_ok=True)
        combined_output = os.path.join(combined_output_dir, f'combined_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
        
        with open(combined_output, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Combined results saved to: {os.path.basename(combined_output)}")
        print(f"🎉 OCR processing completed! Processed {len(results)} certificates.")
        
        logger.info(f"Combined results saved to: {combined_output}")
        logger.info(f"OCR processing completed! Processed {len(results)} certificates.")
        
    except Exception as e:
        print(f"❌ Failed to process session {session_folder}: {e}")
        logger.error(f"Failed to process session {session_folder}: {e}")
        return


if __name__ == "__main__":
    main()