#!/usr/bin/env python3
"""
Fix Merkle Proofs for Existing Certificates
==========================================

This script regenerates correct Merkle proofs for the existing certificates.
"""

import json
import os
from pathlib import Path
from datetime import datetime
from hash_processor import CertificateHasher, MerkleTree
from selective_ocr import SelectiveOCRExtractor

def fix_merkle_proofs():
    """Fix Merkle proofs for existing certificates"""
    print("🔧 Fixing Merkle proofs for existing certificates...")
    
    # Get all certified certificates (non-optimized ones)
    cert_dir = Path("certified_certificates")
    cert_files = sorted([f for f in cert_dir.glob("*_certified.pdf") if "_optimized_qr" not in f.name])
    
    if not cert_files:
        print("❌ No certified certificates found")
        return
    
    print(f"📋 Found {len(cert_files)} certificates to process")
    
    extractor = SelectiveOCRExtractor()
    hasher = CertificateHasher()
    
    # Extract actual canonical data and hashes for each certificate
    certificates_data = []
    leaf_hashes = []
    transaction_id = "tx_20251001001630"  # Use the transaction ID that matches the QR codes
    
    for cert_file in cert_files:
        cert_id = cert_file.name.replace('_certified.pdf', '')
        print(f"  📄 Processing: {cert_id}")
        
        # Extract actual canonical data using OCR
        try:
            result = extractor.extract_canonical_data(str(cert_file), cert_id, 'TEST123')
            canonical_data = result['canonical_data']
            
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
            
            print(f"    ✅ Hash: {cert_hash[:16]}...")
            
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
🎉 Merkle proof correction complete!
====================================
Certificates processed: {len(certificates_data)}
Correct Merkle root: {merkle_tree.root}
Transaction ID: {transaction_id}
IPFS files: {len(certificates_data)}
Polygon file: {polygon_file}
====================================
""")

if __name__ == "__main__":
    fix_merkle_proofs()