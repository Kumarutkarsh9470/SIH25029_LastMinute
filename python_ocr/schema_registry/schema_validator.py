import json
import os
import re
from datetime import datetime
from typing import Dict, Any, List, Optional

class SchemaRegistry:
    def __init__(self, schema_path: str):
        self.schema_path = schema_path
        self.schemas = self._load_schemas()
        if not self.schemas:
            raise RuntimeError(f"Failed to load schemas from {schema_path}")

    def _load_schemas(self) -> Dict[str, Any]:
        """Load all certificate schemas from the registry."""
        try:
            if not os.path.exists(self.schema_path):
                raise FileNotFoundError(f"Schema file not found: {self.schema_path}")
            
            with open(self.schema_path, 'r') as f:
                schemas = json.load(f)
                
            # Validate that TEST123 schema exists
            if 'TEST123' not in schemas:
                raise ValueError("Required schema 'TEST123' not found in schema registry")
                
            print(f"Loaded schemas for universities: {', '.join(schemas.keys())}")
            return schemas
                
        except Exception as e:
            print(f"Error loading schemas: {str(e)}")
            raise

    def get_schema(self, university_id: str) -> Optional[Dict[str, Any]]:
        """Get schema for a specific university ID."""
        return self.schemas.get(university_id)

    def validate_field(self, field_def: Dict[str, Any], value: Any) -> tuple[bool, str]:
        """Validate a single field against its schema definition."""
        if field_def['required'] and (value is None or value == ''):
            return False, f"{field_def['name']} is required"

        if value is None or value == '':
            return True, ""  # Optional field with no value is valid

        # Type validation and conversion
        try:
            if field_def['type'] == 'string':
                # Convert to string if it's not already
                str_value = str(value).strip()
                if 'regex' in field_def and not re.match(field_def['regex'], str_value):
                    return False, f"{field_def['name']} does not match required format"
                value = str_value

            elif field_def['type'] == 'number':
                # Convert string to float if needed
                if isinstance(value, str):
                    value = float(value.strip())
                else:
                    value = float(value)
                
                if 'min' in field_def and value < field_def['min']:
                    return False, f"{field_def['name']} must be greater than {field_def['min']}"
                if 'max' in field_def and value > field_def['max']:
                    return False, f"{field_def['name']} must be less than {field_def['max']}"

            elif field_def['type'] == 'date':
                if isinstance(value, str):
                    try:
                        # Try parsing with the specified format
                        format_str = field_def['format'].replace('YYYY', '%Y').replace('MM', '%m').replace('DD', '%d')
                        parsed_date = datetime.strptime(value, format_str)
                        value = parsed_date.strftime('%Y-%m-%d')
                    except ValueError as e:
                        return False, f"{field_def['name']} must be a valid date in format {field_def['format']}"
                elif isinstance(value, datetime):
                    value = value.strftime('%Y-%m-%d')
                else:
                    return False, f"{field_def['name']} must be a date"

            return True, ""
            
        except (ValueError, TypeError) as e:
            return False, f"{field_def['name']} validation failed: {str(e)}"

    def validate_certificate_data(self, university_id: str, data: Dict[str, Any]) -> tuple[bool, List[str]]:
        """Validate certificate data against the schema."""
        schema = self.get_schema(university_id)
        if not schema:
            return False, [f"No schema found for university ID: {university_id}"]

        errors = []
        
        # Validate each field according to schema
        for field_def in schema['fields']:
            field_name = field_def['name']
            field_value = data.get(field_name)
            is_valid, error = self.validate_field(field_def, field_value)
            if not is_valid:
                errors.append(error)

        return len(errors) == 0, errors

    def canonicalize_data(self, university_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Arrange certificate data in canonical order according to schema."""
        schema = self.get_schema(university_id)
        if not schema:
            return None

        canonical_data = {}
        for field_name in schema['canonicalOrder']:
            value = data.get(field_name)
            
            # Try to convert types according to schema
            try:
                field_def = next(f for f in schema['fields'] if f['name'] == field_name)
                if field_def['type'] == 'number' and isinstance(value, str):
                    value = float(value)
                elif field_def['type'] == 'date' and isinstance(value, str):
                    # Try to parse date in various formats
                    date_formats = ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y/%m/%d', '%d-%m-%Y', '%m-%d-%Y']
                    for fmt in date_formats:
                        try:
                            parsed_date = datetime.strptime(value, fmt)
                            value = parsed_date.strftime('%Y-%m-%d')
                            break
                        except ValueError:
                            continue
            except Exception:
                pass  # Keep original value if conversion fails
                
            canonical_data[field_name] = value

        return canonical_data

# Usage example:
if __name__ == "__main__":
    # Initialize schema registry
    schema_registry = SchemaRegistry("schema_registry/certificate_schemas.json")
    
    # Example certificate data
    test_data = {
        "studentName": "John Doe",
        "universityID": "TEST123",
        "rollNumber": "240150016",
        "courseName": "Computer Science",
        "grade": "9.5",
        "dateOfIssue": "2025-09-29"
    }
    
    # Validate the data
    is_valid, errors = schema_registry.validate_certificate_data("TEST123", test_data)
    if is_valid:
        print("Certificate data is valid")
        # Get canonical form
        canonical_data = schema_registry.canonicalize_data("TEST123", test_data)
        print("Canonical form:", json.dumps(canonical_data, indent=2))
    else:
        print("Validation errors:", errors)