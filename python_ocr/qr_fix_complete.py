#!/usr/bin/env python3
"""
QR Code Complete Fix
===================

This script fixes QR code embedding and detection issues by:
1. Creating smaller, detectable QR codes
2. Improving QR detection algorithms
3. Testing the complete workflow
"""

import os
import sys
import json
import qrcode
import fitz  # PyMuPDF
from PIL import Image
import cv2
import numpy as np
import base64
import io
from pathlib import Path

class QRCodeFixer:
    def __init__(self, tokens_dir="tokens", certs_dir="certified_certificates"):
        self.tokens_dir = Path(tokens_dir)
        self.certs_dir = Path(certs_dir)
        
    def create_compact_qr_data(self, token_data: dict) -> str:
        """Create a compact version of token data for QR"""
        # Extract only essential data to keep QR code small and readable
        compact_data = {
            "certID": token_data["data"]["certID"],
            "transactionID": token_data["data"]["transactionID"], 
            "universityID": token_data["data"]["universityID"],
            "signature": token_data["signature"][:64]  # Truncate signature for QR
        }
        
        # Convert to compact JSON string
        compact_json = json.dumps(compact_data, separators=(',', ':'))
        
        # Base64 encode for QR
        qr_data = base64.b64encode(compact_json.encode()).decode()
        
        print(f"📏 QR data length: {len(qr_data)} characters")
        return qr_data
    
    def generate_readable_qr(self, qr_data: str, size: int = 150) -> Image.Image:
        """Generate a QR code optimized for detection"""
        # Create QR code with optimal settings for readability
        qr = qrcode.QRCode(
            version=1,  # Start with smallest version
            error_correction=qrcode.constants.ERROR_CORRECT_M,  # Medium error correction
            box_size=12,  # Larger box size for better detection
            border=4,     # Standard border
        )
        
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        print(f"🔢 QR Version: {qr.version}")
        print(f"📐 QR Matrix size: {qr.modules_count}x{qr.modules_count}")
        
        # Create high contrast QR image
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Resize to desired size with proper interpolation
        qr_image = qr_image.resize((size, size), Image.Resampling.NEAREST)
        
        return qr_image
    
    def embed_qr_optimized(self, pdf_path: str, qr_image: Image.Image, cert_id: str) -> str:
        """Embed QR code with optimal positioning and settings"""
        print(f"📄 Processing: {pdf_path}")
        
        # Open the PDF
        doc = fitz.open(pdf_path)
        page = doc[0]
        
        # Convert PIL Image to bytes
        img_stream = io.BytesIO()
        qr_image.save(img_stream, format='PNG')
        img_bytes = img_stream.getvalue()
        
        # Get page dimensions
        page_rect = page.rect
        
        # Position QR code in top-right corner with better positioning
        qr_size = 120
        margin = 15
        qr_rect = fitz.Rect(
            page_rect.width - qr_size - margin,  # X position
            margin,  # Y position  
            page_rect.width - margin,  # Right edge
            margin + qr_size  # Bottom edge
        )
        
        print(f"📍 QR position: ({qr_rect.x0}, {qr_rect.y0}) to ({qr_rect.x1}, {qr_rect.y1})")
        
        # Insert QR code image with proper settings
        page.insert_image(qr_rect, stream=img_bytes, keep_proportion=False)
        
        # Save the modified PDF
        output_path = pdf_path.replace('.pdf', '_fixed_qr.pdf')
        doc.save(output_path, garbage=4, deflate=True)
        doc.close()
        
        print(f"✅ QR code embedded: {output_path}")
        return output_path
    
    def test_qr_detection(self, pdf_path: str) -> bool:
        """Test QR detection on the PDF"""
        print(f"🔍 Testing QR detection on: {pdf_path}")
        
        doc = fitz.open(pdf_path)
        page = doc[0]
        
        # Test multiple resolution scales
        scales = [1.0, 1.5, 2.0, 3.0, 4.0]
        
        for scale in scales:
            try:
                # Convert page to image
                mat = fitz.Matrix(scale, scale)
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.pil_tobytes(format="PNG")
                
                # Convert to OpenCV
                nparr = np.frombuffer(img_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                
                # Try QR detection
                qr_detector = cv2.QRCodeDetector()
                decoded_data, bbox, decoded_info = qr_detector.detectAndDecode(gray)
                
                if decoded_data and len(decoded_data.strip()) > 0:
                    print(f"✅ QR detected at scale {scale}!")
                    print(f"📏 Data length: {len(decoded_data)}")
                    print(f"📝 Data preview: {decoded_data[:50]}...")
                    doc.close()
                    return True
                    
                # Try with different preprocessing
                _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
                decoded_data, bbox, decoded_info = qr_detector.detectAndDecode(thresh)
                
                if decoded_data and len(decoded_data.strip()) > 0:
                    print(f"✅ QR detected at scale {scale} with thresholding!")
                    print(f"📏 Data length: {len(decoded_data)}")
                    doc.close()
                    return True
                    
            except Exception as e:
                print(f"⚠️ Error at scale {scale}: {e}")
                continue
        
        doc.close()
        print("❌ QR detection failed at all scales")
        return False
    
    def fix_certificate_qr(self, cert_id: str) -> bool:
        """Fix QR code for a specific certificate"""
        print(f"\n🔧 Fixing QR for certificate: {cert_id}")
        print("=" * 60)
        
        # Find token file
        token_file = self.tokens_dir / f"{cert_id}_token.json"
        if not token_file.exists():
            print(f"❌ Token file not found: {token_file}")
            return False
            
        # Find certificate file
        cert_file = self.certs_dir / f"{cert_id}_certified.pdf"
        if not cert_file.exists():
            print(f"❌ Certificate file not found: {cert_file}")
            return False
            
        try:
            # Load token data
            with open(token_file, 'r') as f:
                token_data = json.load(f)
            
            print(f"🔐 Token data loaded")
            
            # Create compact QR data
            qr_data = self.create_compact_qr_data(token_data)
            
            # Generate optimized QR code
            qr_image = self.generate_readable_qr(qr_data)
            
            # Embed QR code
            output_path = self.embed_qr_optimized(str(cert_file), qr_image, cert_id)
            
            # Test detection
            detection_success = self.test_qr_detection(output_path)
            
            if detection_success:
                print(f"🎉 QR fix successful for {cert_id}!")
                return True
            else:
                print(f"⚠️ QR embedded but detection failed for {cert_id}")
                return False
                
        except Exception as e:
            print(f"❌ Error fixing QR for {cert_id}: {e}")
            return False

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python qr_fix_complete.py <cert_id>       # Fix specific certificate")
        print("  python qr_fix_complete.py test            # Test one certificate")
        print("")
        print("Example:")
        print("  python qr_fix_complete.py 5_1759236117185_407728473")
        return
    
    fixer = QRCodeFixer()
    
    if sys.argv[1] == "test":
        # Test with certificate 5
        cert_id = "5_1759236117185_407728473"
        success = fixer.fix_certificate_qr(cert_id)
    else:
        cert_id = sys.argv[1]
        success = fixer.fix_certificate_qr(cert_id)
    
    if success:
        print(f"\n🎯 QR fix completed successfully!")
        print(f"📋 Certificate {cert_id} now has working QR code verification")
    else:
        print(f"\n❌ QR fix failed for {cert_id}")

if __name__ == "__main__":
    main()