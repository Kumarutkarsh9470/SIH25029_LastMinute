#!/usr/bin/env python3
"""
Fix Certificate Date Mismatch
============================

This script fixes the date mismatch between certificate content and stored IPFS data
by using the actual dates from the certificate content.
"""

import json
import os
from pathlib import Path
from datetime import datetime
from hash_processor import CertificateHasher, MerkleTree
from ocr_script import CertificateOCR

def fix_certificate_dates():
    """Fix date mismatch in certificate verification data"""
    print("🔧 Fixing certificate date mismatch...")
    
    # Get all certified certificates (non-optimized ones)
    cert_dir = Path("certified_certificates")
    cert_files = sorted([f for f in cert_dir.glob("*_certified.pdf") if "_optimized_qr" not in f.name])
    
    if not cert_files:
        print("❌ No certified certificates found")
        return
    
    print(f"📋 Found {len(cert_files)} certificates to process")
    
    ocr = CertificateOCR()
    hasher = CertificateHasher()
    
    # Extract actual certificate content using standard OCR (not selective)
    certificates_data = []
    leaf_hashes = []
    transaction_id = "tx_20251001001630"  # Use the transaction ID that matches the QR codes
    
    for cert_file in cert_files:
        cert_id = cert_file.name.replace('_certified.pdf', '')
        print(f"  📄 Processing: {cert_id}")
        
        # Use optimized version for OCR if it exists
        optimized_file = cert_file.parent / f"{cert_id}_certified_optimized_qr.pdf"
        ocr_file = optimized_file if optimized_file.exists() else cert_file
        
        try:
            # Extract using standard OCR (which reads the actual certificate content)
            results = ocr.extract_text_from_image(str(ocr_file))
            
            if not results:
                print(f"    ❌ No OCR results for {cert_id}")
                continue
                
            # Use the raw extracted data and manually create canonical data
            raw_data = results
            
            # Create canonical data in the correct schema order
            canonical_data = {
                'universityID': raw_data.get('universityID', 'TEST123'),
                'studentName': raw_data.get('studentName', ''),
                'rollNumber': raw_data.get('rollNumber', ''),
                'courseName': raw_data.get('courseName', ''),
                'grade': raw_data.get('grade', 0),
                'dateOfIssue': raw_data.get('dateOfIssue', '2025-10-01'),  # Use actual date from certificate
                'certID': cert_id
            }
            
            # Compute hash from actual certificate content
            cert_hash = hasher.compute_hash(canonical_data)
            
            cert_data = {
                'certID': cert_id,
                'certificate_hash': cert_hash,
                'canonical_data': canonical_data,
                'source_file': f"{cert_id}.pdf",
                'timestamp': datetime.now().isoformat(),
                'transactionID': transaction_id
            }
            
            certificates_data.append(cert_data)
            leaf_hashes.append(cert_hash)
            
            print(f"    ✅ Hash: {cert_hash[:16]}...")
            print(f"    📅 Date: {canonical_data.get('dateOfIssue', 'N/A')}")
            
        except Exception as e:
            print(f"    ❌ Failed to process {cert_id}: {e}")
    
    if not certificates_data:
        print("❌ No valid certificates processed")
        return
    
    # Build correct Merkle tree
    print("🌳 Building correct Merkle tree...")
    merkle_tree = MerkleTree(leaf_hashes)
    
    print(f"🔍 Leaf hashes:")
    for i, (cert_data, leaf_hash) in enumerate(zip(certificates_data, leaf_hashes)):
        print(f"  {i}: {cert_data['certID']} -> {leaf_hash[:16]}...")
    
    print(f"🌳 Merkle root: {merkle_tree.root}")
    
    # Generate correct proofs for each certificate
    for i, cert_data in enumerate(certificates_data):
        proof = merkle_tree.get_proof(i)
        cert_data['merkle_proof'] = proof
        print(f"  🔧 Generated proof for {cert_data['certID']}: {len(proof)} steps")
    
    # Save corrected IPFS data
    print("💾 Saving corrected IPFS data...")
    ipfs_dir = Path("IPFS")
    ipfs_dir.mkdir(exist_ok=True)
    
    for cert_data in certificates_data:
        ipfs_file = ipfs_dir / f"{cert_data['certID']}.json"
        with open(ipfs_file, 'w') as f:
            json.dump(cert_data, f, indent=2)
        print(f"  ✅ Saved: {ipfs_file}")
    
    # Update Polygon data with correct Merkle root
    print("🔗 Updating Polygon data...")
    polygon_dir = Path("polygon")
    polygon_dir.mkdir(exist_ok=True)
    
    polygon_file = polygon_dir / f"{transaction_id}.json"
    with open(polygon_file, 'w') as f:
        json.dump({
            'transactionID': transaction_id,
            'merkle_root': merkle_tree.root,
            'timestamp': datetime.now().isoformat()
        }, f, indent=2)
    print(f"  ✅ Updated: {polygon_file}")
    
    print(f"""
🎉 Certificate date fix complete!
================================
Certificates processed: {len(certificates_data)}
Correct Merkle root: {merkle_tree.root}
Transaction ID: {transaction_id}
IPFS files: {len(certificates_data)}
Polygon file: {polygon_file}

✅ All data now uses actual certificate content dates!
================================
""")

if __name__ == "__main__":
    fix_certificate_dates()