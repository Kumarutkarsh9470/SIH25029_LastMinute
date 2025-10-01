#!/usr/bin/env python3
"""
Bulk Certificate QR Optimizer
============================

This script optimizes QR codes for all existing issued certificates
and integrates with the issuer system to provide optimized downloads.

Features:
1. Bulk optimize all existing certificates
2. Update issuer system to generate optimized QR codes
3. Provide optimized certificates as downloads
"""

import os
import json
from pathlib import Path
import sys

# Add the current directory to path to import our modules
sys.path.append(str(Path(__file__).parent))

from qr_optimizer import QROptimizer

class BulkCertificateOptimizer:
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.certs_dir = self.base_dir / "certified_certificates"
        self.tokens_dir = self.base_dir / "tokens"
        self.optimizer = QROptimizer()
        
    def get_all_issued_certificates(self):
        """Get all issued certificates that need optimization"""
        certificates = []
        
        # Look for all certificates (but not already optimized ones)
        for cert_file in self.certs_dir.glob("*_certified.pdf"):
            cert_name = cert_file.stem
            
            # Skip if already optimized
            optimized_file = self.certs_dir / f"{cert_name}_optimized_qr.pdf"
            if optimized_file.exists():
                print(f"⏭️  Skipping {cert_name} (already optimized)")
                continue
                
            # Extract cert_id from filename
            if "_certified" in cert_name:
                cert_id = cert_name.replace("_certified", "")
                
                # Check if token exists
                token_file = self.tokens_dir / f"{cert_id}_token.json"
                if token_file.exists():
                    certificates.append({
                        'cert_id': cert_id,
                        'cert_file': cert_file,
                        'token_file': token_file
                    })
                    print(f"📋 Found certificate: {cert_id}")
                else:
                    print(f"⚠️  No token found for {cert_id}")
        
        return certificates
    
    def optimize_all_certificates(self):
        """Optimize QR codes for all issued certificates"""
        certificates = self.get_all_issued_certificates()
        
        if not certificates:
            print("📭 No certificates found to optimize")
            return []
        
        print(f"\n🚀 Starting bulk optimization for {len(certificates)} certificates...")
        print("=" * 80)
        
        optimized_certificates = []
        failed_certificates = []
        
        for i, cert_info in enumerate(certificates, 1):
            cert_id = cert_info['cert_id']
            print(f"\n[{i}/{len(certificates)}] Optimizing: {cert_id}")
            print("-" * 60)
            
            try:
                success = self.optimizer.optimize_certificate(cert_id)
                if success:
                    optimized_certificates.append(cert_info)
                    print(f"✅ Successfully optimized: {cert_id}")
                else:
                    failed_certificates.append(cert_info)
                    print(f"❌ Failed to optimize: {cert_id}")
                    
            except Exception as e:
                failed_certificates.append(cert_info)
                print(f"❌ Error optimizing {cert_id}: {e}")
        
        # Summary
        print("\n" + "=" * 80)
        print("🏁 BULK OPTIMIZATION COMPLETE")
        print("=" * 80)
        print(f"✅ Successfully optimized: {len(optimized_certificates)} certificates")
        print(f"❌ Failed to optimize: {len(failed_certificates)} certificates")
        
        if optimized_certificates:
            print(f"\n📁 Optimized certificates available at:")
            for cert_info in optimized_certificates:
                cert_id = cert_info['cert_id']
                optimized_path = self.certs_dir / f"{cert_id}_certified_optimized_qr.pdf"
                print(f"   {optimized_path}")
        
        if failed_certificates:
            print(f"\n⚠️  Failed certificates:")
            for cert_info in failed_certificates:
                print(f"   {cert_info['cert_id']}")
        
        return optimized_certificates, failed_certificates
    
    def create_download_manifest(self, optimized_certificates):
        """Create a manifest file for the web application to know which optimized certificates are available"""
        manifest = {
            "timestamp": "2025-09-30T21:30:00Z",
            "total_optimized": len(optimized_certificates),
            "certificates": {}
        }
        
        for cert_info in optimized_certificates:
            cert_id = cert_info['cert_id']
            optimized_path = self.certs_dir / f"{cert_id}_certified_optimized_qr.pdf"
            
            manifest["certificates"][cert_id] = {
                "original_file": f"{cert_id}_certified.pdf",
                "optimized_file": f"{cert_id}_certified_optimized_qr.pdf",
                "file_size": optimized_path.stat().st_size if optimized_path.exists() else 0,
                "qr_optimized": True
            }
        
        # Save manifest
        manifest_file = self.certs_dir / "optimized_certificates_manifest.json"
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"📄 Download manifest created: {manifest_file}")
        return manifest_file

def main():
    print("🔧 Bulk Certificate QR Optimizer")
    print("=" * 50)
    
    optimizer = BulkCertificateOptimizer()
    
    # Get command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "optimize":
            # Optimize all certificates
            optimized, failed = optimizer.optimize_all_certificates()
            
            # Create download manifest
            if optimized:
                optimizer.create_download_manifest(optimized)
                
                print(f"\n🎯 Next Steps:")
                print(f"1. Optimized certificates are ready for download")
                print(f"2. Update your issuer system to use optimized certificates")
                print(f"3. Web application can now provide optimized downloads")
        
        elif command == "list":
            # List all certificates that can be optimized
            certificates = optimizer.get_all_issued_certificates()
            print(f"\n📊 Found {len(certificates)} certificates to optimize:")
            for cert_info in certificates:
                print(f"   - {cert_info['cert_id']}")
        
        elif command == "manifest":
            # Create manifest for existing optimized certificates
            optimized_files = list(optimizer.certs_dir.glob("*_optimized_qr.pdf"))
            optimized_certificates = []
            
            for opt_file in optimized_files:
                cert_id = opt_file.stem.replace("_certified_optimized_qr", "")
                optimized_certificates.append({'cert_id': cert_id})
            
            optimizer.create_download_manifest(optimized_certificates)
        
        else:
            print(f"❌ Unknown command: {command}")
            print_usage()
    else:
        print_usage()

def print_usage():
    print("Usage:")
    print("  python bulk_optimizer.py optimize   - Optimize all certificates")
    print("  python bulk_optimizer.py list       - List certificates to optimize")
    print("  python bulk_optimizer.py manifest   - Create download manifest")
    print()
    print("Examples:")
    print("  python bulk_optimizer.py optimize")

if __name__ == "__main__":
    main()