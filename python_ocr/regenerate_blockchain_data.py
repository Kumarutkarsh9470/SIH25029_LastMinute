#!/usr/bin/env python3
"""
Regenerate blockchain data for existing certificates
====================================================

This script regenerates IPFS and Polygon data for certificates that already exist
in the certified_certificates directory but are missing blockchain data.
"""

import json
import os
from pathlib import Path
from datetime import datetime
from hash_processor import CertificateHasher, MerkleTree
import re

def extract_cert_info_from_filename(filename):
    """Extract certificate info from filename"""
    # Remove .pdf extension and _certified suffix
    base_name = filename.replace('.pdf', '').replace('_certified', '').replace('_optimized_qr', '')
    return base_name

def regenerate_blockchain_data():
    """Regenerate blockchain data for existing certificates"""
    print("🔄 Regenerating blockchain data for existing certificates...")
    
    # Get all certified certificates (non-optimized ones)
    cert_dir = Path("certified_certificates")
    cert_files = [f for f in cert_dir.glob("*_certified.pdf") if "_optimized_qr" not in f.name]
    
    if not cert_files:
        print("❌ No certified certificates found")
        return
    
    print(f"📋 Found {len(cert_files)} certificates to process")
    
    # Create mock extracted data for each certificate
    certificates_data = []
    leaf_hashes = []
    hasher = CertificateHasher()
    transaction_id = f"tx_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    for cert_file in cert_files:
        cert_id = extract_cert_info_from_filename(cert_file.name)
        print(f"  📄 Processing: {cert_id}")
        
        # Create canonical data matching the certificate pattern
        # Extract number from cert_id (e.g., "1" from "1_1759252856860_456650050")
        cert_num = cert_id.split('_')[0]
        
        # Generate standard test data for this certificate
        canonical_data = {
            "universityID": "TEST123",
            "studentName": get_student_name(cert_num),
            "rollNumber": "240150016",
            "courseName": "B.Tech",
            "department": "DSAI",
            "grade": 9.09,
            "dateOfIssue": "2025-10-01",
            "certID": cert_id
        }
        
        # Compute hash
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
    
    # Build Merkle tree
    print("🌳 Building Merkle tree...")
    merkle_tree = MerkleTree(leaf_hashes)
    
    # Generate proofs for each certificate
    for i, cert_data in enumerate(certificates_data):
        cert_data['merkle_proof'] = merkle_tree.get_proof(i)
    
    # Save IPFS data
    print("💾 Saving IPFS data...")
    ipfs_dir = Path("IPFS")
    ipfs_dir.mkdir(exist_ok=True)
    
    for cert_data in certificates_data:
        ipfs_file = ipfs_dir / f"{cert_data['certID']}.json"
        with open(ipfs_file, 'w') as f:
            json.dump(cert_data, f, indent=2)
        print(f"  ✅ Saved: {ipfs_file}")
    
    # Save Polygon data
    print("🔗 Saving Polygon data...")
    polygon_dir = Path("polygon")
    polygon_dir.mkdir(exist_ok=True)
    
    polygon_file = polygon_dir / f"{transaction_id}.json"
    with open(polygon_file, 'w') as f:
        json.dump({
            'transactionID': transaction_id,
            'merkle_root': merkle_tree.root,
            'timestamp': datetime.now().isoformat()
        }, f, indent=2)
    print(f"  ✅ Saved: {polygon_file}")
    
    print(f"""
🎉 Blockchain data regeneration complete!
==========================================
Certificates processed: {len(certificates_data)}
Merkle root: {merkle_tree.root}
Transaction ID: {transaction_id}
IPFS files: {len(certificates_data)}
Polygon file: {polygon_file}
==========================================
""")

def get_student_name(cert_num):
    """Get student name based on certificate number"""
    names = {
        "1": "Kumar Utkarsh",
        "2": "Utkarsh Kumar", 
        "3": "Jitesh Kumar",
        "4": "Ritesh Kumar",
        "5": "Mukesh Kumar"
    }
    return names.get(cert_num, f"Student {cert_num}")

if __name__ == "__main__":
    regenerate_blockchain_data()