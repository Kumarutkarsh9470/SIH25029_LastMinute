import os
import sys
import json
import qrcode
import fitz  # PyMuPDF
from PIL import Image
from pathlib import Path
import base64
from datetime import datetime

class QRCertificateProcessor:
    def __init__(self, token_dir="tokens", output_dir="certified_certificates"):
        self.token_dir = Path(token_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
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
        # Open the PDF
        doc = fitz.open(pdf_path)
        page = doc[0]  # Assume QR goes on first page
        
        # Convert PIL Image to bytes
        import io
        img_stream = io.BytesIO()
        qr_image.save(img_stream, format='PNG')
        img_bytes = img_stream.getvalue()
        
        # Calculate position for QR code (bottom right corner with padding)
        page_width = page.rect.width
        page_height = page.rect.height
        qr_size = qr_image.size[0]
        padding = 15  # Smaller padding
        
        # Position QR code in bottom right with padding
        x0 = page_width - qr_size - padding
        y0 = page_height - qr_size - padding
        x1 = page_width - padding
        y1 = page_height - padding
        
        # Insert QR code
        page.insert_image((x0, y0, x1, y1), stream=img_bytes)
        
        # Save the new PDF
        output_path = self.output_dir / f"{cert_id}_certified.pdf"
        doc.save(str(output_path))
        doc.close()
        
        return str(output_path)
    
    def process_certificate(self, cert_id: str, source_pdf_path: str) -> str:
        """Process a single certificate - generate QR and embed it"""
        # Load token
        token_file = self.token_dir / f"{cert_id}_token.json"
        if not token_file.exists():
            raise FileNotFoundError(f"Token file not found: {token_file}")
            
        with open(token_file, 'r') as f:
            token_data = json.load(f)
        
        # Generate QR code
        qr_image = self.generate_qr_code(token_data)
        
        # Embed QR in certificate
        certified_pdf_path = self.embed_qr_in_pdf(source_pdf_path, qr_image, cert_id)
        
        return certified_pdf_path

def main():
    """Main function to process QR embedding for certificates"""
    if len(sys.argv) != 2:
        print("Usage: python qr_processor.py <session_folder_path>")
        print("Example: python qr_processor.py uploads/tmp/TEST123_1234567890")
        return
    
    session_folder = sys.argv[1]
    print(f"Processing QR embedding for session: {session_folder}")
    
    # Initialize processor
    processor = QRCertificateProcessor()
    
    # Find latest combined results
    results_dir = Path("extracted_data")
    combined_files = sorted(results_dir.glob("combined_results_*.json"), reverse=True)
    if not combined_files:
        print("No combined_results_*.json found in extracted_data. Please run OCR script first.")
        return
    
    latest_results = combined_files[0]
    print(f"Using extracted data: {latest_results}")
    
    with open(latest_results, 'r') as f:
        results = json.load(f)
    
    processed_certs = []
    session_path = Path(session_folder)
    
    # Process each certificate from the results
    for cert in results:
        try:
            cert_id = cert.get('raw_data', {}).get('certID')
            if not cert_id:
                cert_id = cert.get('source_file') or f"cert_{cert.get('page_number','unknown')}"
            
            source_file = cert.get('source_file')
            if not source_file:
                print(f"No source file found for certificate {cert_id}")
                continue
            
            source_pdf = session_path / source_file
            if not source_pdf.exists():
                print(f"Source PDF not found: {source_pdf}")
                continue
            
            print(f"Processing certificate {cert_id} from {source_file}")
            certified_path = processor.process_certificate(cert_id, str(source_pdf))
            
            processed_certs.append({
                "cert_id": cert_id,
                "source_file": source_file,
                "certified_file": certified_path,
                "status": "success"
            })
            print(f"Successfully processed certificate {cert_id}")
            
        except Exception as e:
            processed_certs.append({
                "cert_id": cert_id if 'cert_id' in locals() else "unknown",
                "source_file": source_file if 'source_file' in locals() else "unknown",
                "status": "failed",
                "error": str(e)
            })
            print(f"Failed to process certificate: {e}")
    
    # Save processing report
    report = {
        "timestamp": datetime.now().isoformat(),
        "session_folder": session_folder,
        "total_processed": len(processed_certs),
        "successful": sum(1 for c in processed_certs if c["status"] == "success"),
        "failed": sum(1 for c in processed_certs if c["status"] == "failed"),
        "certificates": processed_certs
    }
    
    processor.output_dir.mkdir(exist_ok=True)
    report_file = processor.output_dir / f"processing_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=4)
    
    print(f"\nQR processing complete!")
    print(f"Total processed: {report['total_processed']}")
    print(f"Successful: {report['successful']}")
    print(f"Failed: {report['failed']}")
    print(f"Report saved to: {report_file}")
    if report['successful'] > 0:
        print(f"Certified PDFs available in: {processor.output_dir}")

if __name__ == "__main__":
    main()