#!/usr/bin/env python3
"""
Script to replace Unicode print statements with safe_print calls
"""
import re

# Read the file
with open('certificate_verifier.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Unicode characters to look for
unicode_chars = ['✅', '⚠️', '❌', '📁', '📄', '📝', '📋', '🔍', '🔐', '🔑', '🌳', '🛡️', '💾', '🚀', '⚙️', '🔄', '🔤', '🏛️', '🆔']

# Create a pattern to match print statements with Unicode characters
unicode_pattern = '|'.join(re.escape(char) for char in unicode_chars)
pattern = rf'print\(f"([^"]*(?:{unicode_pattern})[^"]*)"\)'

# Replace with safe_print
updated_content = re.sub(pattern, r'safe_print(f"\1")', content)

# Also handle regular print statements with Unicode
pattern2 = rf'print\("([^"]*(?:{unicode_pattern})[^"]*)"\)'
updated_content = re.sub(pattern2, r'safe_print("\1")', updated_content)

# Write back to file
with open('certificate_verifier.py', 'w', encoding='utf-8') as f:
    f.write(updated_content)

print("Unicode print statements replaced with safe_print calls")