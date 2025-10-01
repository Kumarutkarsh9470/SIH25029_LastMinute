#!/usr/bin/env python3
"""
QR Code Repair Tool
==================

This script adds QR codes to existing certificates that were issued without them.
It reads the token data and embeds the QR code into the PDF.
"""

import os
import sys
import json
import qrcode
import fitz  # PyMuPDF
from PIL import Image
from pathlib import Path
import base64
import io

class QRRepairTool:
    def __init__(self, tokens_dir="tokens", certs_dir="certified_certificates"):
        self.tokens_dir = Path(tokens_dir)
        self.certs_dir = Path(certs_dir)
        
    def generate_qr_code(self, token_data: dict, size: int = 120) -> Image.Image:
        """Generate QR code from token data"""
        # Convert token data to string
        token_str = base64.b64encode(json.dumps(token_data).encode()).decode()
        
        # Create QR code
        qr = qrcode.QRCode(
            version=None,  # Auto-size
            error_correction=qrcode.constants.ERROR_CORRECT_H,  # High error correction
            box_size=8,    # Smaller box size
            border=2,      # Smaller border
        )
        qr.add_data(token_str)
        qr.make(fit=True)
        
        # Create QR image
        qr_image = qr.make_image(fill_color="black", back_color="white")
        
        # Resize to desired size
        qr_image = qr_image.resize((size, size), Image.Resampling.LANCZOS)
        
        return qr_image
    
    def embed_qr_in_pdf(self, pdf_path: str, qr_image: Image.Image, cert_id: str) -> str:
        """Embed QR code into PDF certificate"""
        print(f"📄 Processing: {pdf_path}")
        
        # Open the PDF
        doc = fitz.open(pdf_path)
        page = doc[0]  # Assume QR goes on first page
        
        # Convert PIL Image to bytes
        img_stream = io.BytesIO()
        qr_image.save(img_stream, format='PNG')
        img_bytes = img_stream.getvalue()
        
        # Get page dimensions
        page_rect = page.rect
        
        # Position QR code in top-right corner with more prominent size
        qr_size = 150  # Larger size for better detection
        margin = 10
        qr_rect = fitz.Rect(
            page_rect.width - qr_size - margin,  # Left edge
            margin,  # Top edge  
            page_rect.width - margin,  # Right edge
            margin + qr_size  # Bottom edge
        )
        
        # Insert QR code image with higher quality
        page.insert_image(qr_rect, stream=img_bytes, keep_proportion=True)
        
        # Add a border around QR code for better visibility
        border_rect = fitz.Rect(
            qr_rect.x0 - 2, qr_rect.y0 - 2,
            qr_rect.x1 + 2, qr_rect.y1 + 2
        )
        page.draw_rect(border_rect, color=(0, 0, 0), width=1)
        
        # Add text label below QR code
        text_rect = fitz.Rect(
            qr_rect.x0, qr_rect.y1 + 5,
            qr_rect.x1, qr_rect.y1 + 20
        )
        page.insert_text(text_rect.tl, "Verification QR", fontsize=8, color=(0, 0, 0))
        
        # Save the modified PDF
        output_path = pdf_path.replace('.pdf', '_with_qr.pdf')
        doc.save(output_path, garbage=4, deflate=True)
        doc.close()
        
        print(f"✅ QR code added successfully: {output_path}")
        
        # Verify QR was embedded by testing detection
        self._verify_qr_embedding(output_path)
        
        return output_path
    
    def _verify_qr_embedding(self, pdf_path: str):
        """Verify that QR code was properly embedded"""
        try:
            import cv2
            import numpy as np
            
            doc = fitz.open(pdf_path)
            page = doc[0]
            
            # Test QR detection
            for scale in [2.0, 3.0, 4.0]:
                mat = fitz.Matrix(scale, scale)
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.tobytes('png')
                
                img = Image.open(io.BytesIO(img_data))
                img_array = np.array(img)
                
                if len(img_array.shape) == 3:
                    gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
                else:
                    gray = img_array
                
                qr_detector = cv2.QRCodeDetector()
                data, bbox, decoded_info = qr_detector.detectAndDecode(gray)
                
                if data:
                    print(f"✅ QR verification successful - detected at scale {scale}")
                    doc.close()
                    return True
            
            print("⚠️ QR embedded but not detectable - may need manual verification")
            doc.close()
            return False
            
        except Exception as e:
            print(f"⚠️ QR verification failed: {e}")
            return False
    
    def repair_certificate(self, cert_id: str):
        """Add QR code to a specific certificate"""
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
                
            print(f"🔐 Token data loaded for: {cert_id}")
            
            # Generate QR code
            qr_image = self.generate_qr_code(token_data)
            print(f"📱 QR code generated")
            
            # Embed QR code in PDF
            output_path = self.embed_qr_in_pdf(str(cert_file), qr_image, cert_id)
            
            return True
            
        except Exception as e:
            print(f"❌ Error processing {cert_id}: {e}")
            return False
    
    def repair_all_certificates(self):
        """Add QR codes to all certificates"""
        print("🔧 Starting QR Code Repair for All Certificates")
        print("=" * 60)
        
        success_count = 0
        total_count = 0
        
        # Find all certificate files
        cert_files = list(self.certs_dir.glob("*_certified.pdf"))
        
        for cert_file in cert_files:
            # Extract cert ID from filename
            cert_id = cert_file.stem.replace('_certified', '')
            print(f"\n📋 Processing certificate: {cert_id}")
            
            total_count += 1
            if self.repair_certificate(cert_id):
                success_count += 1
                
        print(f"\n" + "=" * 60)
        print(f"🎯 QR Code Repair Complete!")
        print(f"✅ Success: {success_count}/{total_count} certificates")
        print(f"❌ Failed: {total_count - success_count}/{total_count} certificates")
        
        return success_count, total_count

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python qr_repair.py all                    # Repair all certificates")
        print("  python qr_repair.py <cert_id>             # Repair specific certificate")
        print("")
        print("Examples:")
        print("  python qr_repair.py all")
        print("  python qr_repair.py 5_1759236117185_407728473")
        return
        
    repair_tool = QRRepairTool()
    
    if sys.argv[1] == "all":
        repair_tool.repair_all_certificates()
    else:
        cert_id = sys.argv[1]
        success = repair_tool.repair_certificate(cert_id)
        if success:
            print(f"\n✅ QR code repair completed for: {cert_id}")
        else:
            print(f"\n❌ QR code repair failed for: {cert_id}")

if __name__ == "__main__":
    main()