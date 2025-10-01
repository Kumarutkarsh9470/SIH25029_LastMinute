"""
Enhanced OCR Script with Schema-Aware Extraction
Replaces the old pattern-matching approach with university-specific schemas
"""

import pytesseract
from pdf2image import convert_from_path
import json
import hashlib
import os
import sys

# Add utils to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

def extract_certificate_data_schema_aware(pdf_path, university_id="TEST123"):
    """Extract certificate data using schema-aware patterns"""
    
    # Convert PDF to image and extract raw text
    pages = convert_from_path(pdf_path)
    raw_text = pytesseract.image_to_string(pages[0])
    
    print(f"Schema-aware extraction for university: {university_id}")
    print("Raw OCR text:")
    print(repr(raw_text))
    print("="*50)
    
    # University-specific extraction patterns
    if university_id == "TEST123":
        extraction_patterns = {
            'studentName': 'Name — ',
            'rollNumber': 'Roll no. — ',
            'courseName': 'Course — ',
            'department': 'Department — ',
            'grade': 'Grade — '
        }
        canonical_order = [
            'universityID',
            'studentName', 
            'rollNumber',
            'courseName',
            'department',
            'grade',
            'dateOfIssue'
        ]
    else:
        # Add more university patterns here
        raise ValueError(f"No schema defined for university: {university_id}")
    
    # Extract each field
    extracted_data = {}
    
    for field_name, pattern in extraction_patterns.items():
        if pattern in raw_text:
            start_idx = raw_text.find(pattern) + len(pattern)
            end_idx = raw_text.find('\n', start_idx)
            
            if end_idx == -1:
                value = raw_text[start_idx:].strip()
            else:
                value = raw_text[start_idx:end_idx].strip()
            
            # Convert grade to number
            if field_name == 'grade':
                try:
                    value = float(value)
                except ValueError:
                    pass
            
            extracted_data[field_name] = value
            print(f"✓ Extracted {field_name}: {repr(value)}")
        else:
            print(f"✗ Pattern '{pattern}' not found for {field_name}")
    
    # Add university-specific defaults
    extracted_data['universityID'] = university_id
    extracted_data['dateOfIssue'] = '2025-10-01'
    
    # Create canonical order for consistent hashing
    canonical_data = {}
    for field in canonical_order:
        if field in extracted_data:
            canonical_data[field] = extracted_data[field]
    
    return canonical_data

def compute_hash_from_data(data):
    """Compute SHA-256 hash from canonical data"""
    # Create deterministic string representation
    canonical_string = json.dumps(data, sort_keys=True, separators=(',', ':'))
    print(f"Canonical string for hashing: {canonical_string}")
    
    # Compute hash
    hash_value = hashlib.sha256(canonical_string.encode('utf-8')).hexdigest()
    print(f"Computed hash: {hash_value}")
    
    return hash_value

def main():
    """Test the enhanced extraction"""
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        pdf_path = "certified_certificates/1_1759257963089_463851031_certified_optimized_qr.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"Error: File not found: {pdf_path}")
        return
    
    print("Enhanced Schema-Aware OCR Extraction")
    print("="*60)
    
    try:
        # Extract data
        data = extract_certificate_data_schema_aware(pdf_path)
        
        print("\nExtracted Data:")
        print(json.dumps(data, indent=2))
        
        # Compute hash
        print("\n" + "="*50)
        hash_value = compute_hash_from_data(data)
        
        print(f"\n✅ SUCCESS: Schema-aware extraction complete")
        print(f"Hash: {hash_value}")
        
        return data, hash_value
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()