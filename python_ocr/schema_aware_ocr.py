"""
Schema-Aware OCR Extractor
Uses university-specific text patterns for precise field extraction
"""

import json
import re
import pytesseract
from pdf2image import convert_from_path
import os

class SchemaAwareOCR:
    def __init__(self, schema_registry_path="schema_registry/certificate_schemas_fixed.json"):
        self.schema_registry = self.load_schema_registry(schema_registry_path)
    
    def load_schema_registry(self, path):
        """Load the schema registry from JSON file"""
        with open(path, 'r') as f:
            return json.load(f)
    
    def extract_with_schema(self, pdf_path, university_id):
        """Extract fields using university-specific schema patterns"""
        
        # Get the schema for this university
        if university_id not in self.schema_registry:
            raise ValueError(f"No schema found for university: {university_id}")
        
        schema = self.schema_registry[university_id]
        
        # Convert PDF to image and extract raw text
        pages = convert_from_path(pdf_path)
        raw_text = pytesseract.image_to_string(pages[0])
        
        print(f"DEBUG - Raw OCR text for {university_id}:")
        print(repr(raw_text))
        print("="*50)
        
        # Extract fields using schema patterns
        extracted_data = {}
        
        # Use extraction rules if available (new schema format)
        if 'extractionRules' in schema:
            extracted_data = self.extract_using_rules(raw_text, schema['extractionRules'])
        else:
            # Fallback to pattern matching
            extracted_data = self.extract_using_patterns(raw_text, schema)
        
        # Apply defaults for missing fields
        for field in schema['fields']:
            field_name = field['name']
            if field_name not in extracted_data and 'defaultValue' in field:
                extracted_data[field_name] = field['defaultValue']
        
        # Convert types
        extracted_data = self.convert_types(extracted_data, schema['fields'])
        
        # Canonicalize order
        canonical_data = {}
        for field_name in schema['canonicalOrder']:
            if field_name in extracted_data:
                canonical_data[field_name] = extracted_data[field_name]
        
        print(f"DEBUG - Extracted fields:")
        for key, value in canonical_data.items():
            print(f"  {key}: {repr(value)}")
        
        return canonical_data
    
    def extract_using_rules(self, raw_text, extraction_rules):
        """Extract fields using specific extraction rules"""
        extracted = {}
        
        for field_name, rule in extraction_rules.items():
            try:
                # Find the search pattern - handle character variations
                search_pattern = rule['searchAfter']
                
                # Try multiple variations of the pattern to handle encoding issues
                patterns_to_try = [
                    search_pattern,
                    search_pattern.replace('—', '—'),  # Try em-dash
                    search_pattern.replace('—', '-'),   # Try regular dash
                    search_pattern.replace('—', '–'),   # Try en-dash
                    search_pattern + ' ',               # Try with space
                    search_pattern.strip() + ' '        # Try trimmed + space
                ]
                
                start_idx = -1
                matched_pattern = None
                
                for pattern in patterns_to_try:
                    start_idx = raw_text.find(pattern)
                    if start_idx != -1:
                        matched_pattern = pattern
                        break
                
                if start_idx == -1:
                    print(f"WARNING: No variation of pattern '{search_pattern}' found for field '{field_name}'")
                    print(f"  Raw text around area: {repr(raw_text[:100])}")
                    continue
                
                print(f"DEBUG - Found pattern '{matched_pattern}' for field '{field_name}' at position {start_idx}")
                
                # Move past the search pattern
                start_idx += len(matched_pattern)
                
                # Find the end pattern
                end_pattern = rule['endAt']
                if end_pattern == '\n':
                    end_idx = raw_text.find('\n', start_idx)
                else:
                    end_idx = raw_text.find(end_pattern, start_idx)
                
                if end_idx == -1:
                    # Take rest of string if end pattern not found
                    field_value = raw_text[start_idx:].strip()
                else:
                    field_value = raw_text[start_idx:end_idx].strip()
                
                # Apply trimming if specified
                if rule.get('trim', False):
                    field_value = field_value.strip()
                
                extracted[field_name] = field_value
                print(f"DEBUG - Extracted {field_name}: '{field_value}'")
                
            except Exception as e:
                print(f"ERROR extracting {field_name}: {str(e)}")
                
        return extracted
    
    def extract_using_patterns(self, raw_text, schema):
        """Fallback pattern matching for older schema format"""
        extracted = {}
        
        # Basic pattern matching (simplified)
        patterns = {
            'studentName': r'Name[^A-Za-z]*([A-Za-z\s]+)',
            'rollNumber': r'Roll\s*no[^0-9]*(\d+)',
            'courseName': r'Course[^A-Za-z]*([A-Za-z\.\-\s]+)',
            'grade': r'Grade[^0-9\.]*(\d+\.?\d*)'
        }
        
        for field_name, pattern in patterns.items():
            match = re.search(pattern, raw_text, re.IGNORECASE)
            if match:
                extracted[field_name] = match.group(1).strip()
        
        return extracted
    
    def convert_types(self, data, field_definitions):
        """Convert extracted strings to proper types"""
        for field_def in field_definitions:
            field_name = field_def['name']
            if field_name not in data:
                continue
                
            field_type = field_def['type']
            try:
                if field_type == 'number':
                    data[field_name] = float(data[field_name])
                elif field_type == 'string':
                    data[field_name] = str(data[field_name])
                # Add other type conversions as needed
            except (ValueError, TypeError):
                print(f"WARNING: Could not convert {field_name} to {field_type}")
        
        return data

def test_schema_aware_extraction():
    """Test the schema-aware extraction"""
    extractor = SchemaAwareOCR()
    
    # Test with the problematic certificate
    test_pdf = "certified_certificates/1_1759257963089_463851031_certified_optimized_qr.pdf"
    
    if os.path.exists(test_pdf):
        print("Testing Schema-Aware OCR Extraction...")
        print("="*60)
        
        try:
            result = extractor.extract_with_schema(test_pdf, "TEST123")
            print("\nFINAL RESULT:")
            print(json.dumps(result, indent=2))
            
            # Compare with old extraction
            print("\n" + "="*60)
            print("COMPARISON WITH OLD METHOD:")
            
            # Quick old method test
            pages = convert_from_path(test_pdf)
            raw_text = pytesseract.image_to_string(pages[0])
            
            old_patterns = {
                'rollNumber': r'Roll\s*no[^0-9]*(\d+)',
                'courseName': r'Course[^A-Za-z]*([A-Za-z\.\-\s]+)',
                'grade': r'Grade[^0-9\.]*(\d+\.?\d*)'
            }
            
            old_result = {}
            for field, pattern in old_patterns.items():
                match = re.search(pattern, raw_text, re.IGNORECASE)
                if match:
                    old_result[field] = match.group(1).strip()
            
            print("Old method result:", old_result)
            print("New method result:", {k:v for k,v in result.items() if k in old_patterns})
            
        except Exception as e:
            print(f"ERROR: {str(e)}")
    else:
        print(f"Test file not found: {test_pdf}")

if __name__ == "__main__":
    test_schema_aware_extraction()