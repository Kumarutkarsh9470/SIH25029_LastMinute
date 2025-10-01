#!/usr/bin/env python3
"""
Quick Fix: Update IPFS data with correct dates
==============================================

Manually update the IPFS data to use the correct date (2025-10-01) that matches 
what's actually in the certificates.
"""

import json
from pathlib import Path
from hash_processor import CertificateHasher, MerkleTree

def quick_fix_dates():
    """Quickly fix the date mismatch by updating IPFS data"""
    print("🔧 Quick fix: Updating IPFS data with correct dates...")
    
    # Certificate data with correct dates (what's actually in the certificates)
    certificates_data = [
        {
            'certID': '1_1759257963089_463851031',
            'canonical_data': {
                'universityID': 'TEST123',
                'studentName': 'Kumar Utkarsh',
                'rollNumber': '240150016',
                'courseName': 'B.Tech',
                'grade': 9.09,
                'dateOfIssue': '2025-10-01',  # Correct date
                'certID': '1_1759257963089_463851031'
            }
        },
        {
            'certID': '2_1759257963090_711430934',
            'canonical_data': {
                'universityID': 'TEST123',
                'studentName': 'Utkarsh Kumar',
                'rollNumber': '240150016',
                'courseName': 'B.Tech',
                'grade': 9.09,
                'dateOfIssue': '2025-10-01',  # Correct date
                'certID': '2_1759257963090_711430934'
            }
        },
        {
            'certID': '3_1759257963092_72284081',
            'canonical_data': {
                'universityID': 'TEST123',
                'studentName': 'Jitesh Kumar',
                'rollNumber': '240150016',
                'courseName': 'B.Tech',
                'grade': 9.09,
                'dateOfIssue': '2025-10-01',  # Correct date
                'certID': '3_1759257963092_72284081'
            }
        },
        {
            'certID': '4_1759257963094_911270654',
            'canonical_data': {
                'universityID': 'TEST123',
                'studentName': 'Ritesh Kumar',
                'rollNumber': '240150016',
                'courseName': 'B.Tech',
                'grade': 9.09,
                'dateOfIssue': '2025-10-01',  # Correct date
                'certID': '4_1759257963094_911270654'
            }
        },
        {
            'certID': '5_1759257963101_119900929',
            'canonical_data': {
                'universityID': 'TEST123',
                'studentName': 'Mukesh Kumar',
                'rollNumber': '240150016',
                'courseName': 'B.Tech',
                'grade': 9.09,
                'dateOfIssue': '2025-10-01',  # Correct date
                'certID': '5_1759257963101_119900929'
            }
        }
    ]
    
    hasher = CertificateHasher()
    transaction_id = "tx_20251001001630"
    
    # Compute hashes and build Merkle tree
    leaf_hashes = []
    for cert_data in certificates_data:
        cert_hash = hasher.compute_hash(cert_data['canonical_data'])
        cert_data['certificate_hash'] = cert_hash
        cert_data['source_file'] = f"{cert_data['certID']}.pdf"
        cert_data['timestamp'] = "2025-10-01T00:16:30.120745"
        cert_data['transactionID'] = transaction_id
        leaf_hashes.append(cert_hash)
        print(f"  ✅ {cert_data['certID']}: {cert_hash[:16]}...")
    
    # Build Merkle tree
    merkle_tree = MerkleTree(leaf_hashes)
    print(f"🌳 Merkle root: {merkle_tree.root}")
    
    # Generate proofs
    for i, cert_data in enumerate(certificates_data):
        proof = merkle_tree.get_proof(i)
        cert_data['merkle_proof'] = proof
    
    # Save IPFS data
    ipfs_dir = Path("IPFS")
    ipfs_dir.mkdir(exist_ok=True)
    
    for cert_data in certificates_data:
        ipfs_file = ipfs_dir / f"{cert_data['certID']}.json"
        with open(ipfs_file, 'w') as f:
            json.dump(cert_data, f, indent=2)
        print(f"  💾 Saved: {ipfs_file}")
    
    # Update Polygon data
    polygon_dir = Path("polygon")
    polygon_dir.mkdir(exist_ok=True)
    
    polygon_file = polygon_dir / f"{transaction_id}.json"
    with open(polygon_file, 'w') as f:
        json.dump({
            'transactionID': transaction_id,
            'merkle_root': merkle_tree.root,
            'timestamp': "2025-10-01T00:16:30.317015"
        }, f, indent=2)
    print(f"  🔗 Updated: {polygon_file}")
    
    print(f"""
🎉 Quick fix complete!
=====================
Merkle root: {merkle_tree.root}
All certificates now use dateOfIssue: 2025-10-01
=====================
""")

if __name__ == "__main__":
    quick_fix_dates()