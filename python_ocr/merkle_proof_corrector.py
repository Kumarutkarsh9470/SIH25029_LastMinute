#!/usr/bin/env python3
"""
Merkle Proof Generator and Verifier
===================================

This module provides correct Merkle tree construction and proof generation
for future certificate issuance.
"""

import hashlib
import json
from typing import List, Dict, Any, Optional, Tuple

class MerkleTree:
    def __init__(self):
        self.leaves = []
        self.tree = []
        self.root = None
    
    def add_certificate(self, cert_hash: str):
        """Add a certificate hash to the tree"""
        self.leaves.append(cert_hash)
    
    def _hash_pair(self, left: str, right: str) -> str:
        """Hash two values together"""
        combined = left + right
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def build_tree(self) -> str:
        """Build the Merkle tree and return the root hash"""
        if not self.leaves:
            raise ValueError("No certificates to build tree")
        
        # Start with the leaf hashes
        current_level = self.leaves.copy()
        self.tree = [current_level.copy()]
        
        # Build tree level by level
        while len(current_level) > 1:
            next_level = []
            
            # Process pairs
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                
                # If odd number of nodes, duplicate the last one
                if i + 1 < len(current_level):
                    right = current_level[i + 1]
                else:
                    right = left
                
                # Hash the pair
                parent = self._hash_pair(left, right)
                next_level.append(parent)
            
            current_level = next_level
            self.tree.append(current_level.copy())
        
        self.root = current_level[0]
        return self.root
    
    def generate_proof(self, cert_hash: str) -> List[Dict[str, Any]]:
        """Generate Merkle proof for a specific certificate"""
        if cert_hash not in self.leaves:
            raise ValueError(f"Certificate hash {cert_hash} not found in tree")
        
        if not self.tree:
            raise ValueError("Tree not built yet. Call build_tree() first")
        
        proof = []
        
        # Find the index of our certificate in the leaves
        cert_index = self.leaves.index(cert_hash)
        
        # Work our way up the tree
        for level_index in range(len(self.tree) - 1):
            level = self.tree[level_index]
            
            # Find sibling hash
            if cert_index % 2 == 0:
                # We're on the left, sibling is on the right
                if cert_index + 1 < len(level):
                    sibling_hash = level[cert_index + 1]
                    position = "right"
                else:
                    # No sibling (odd number), duplicate ourselves
                    sibling_hash = level[cert_index]
                    position = "right"
            else:
                # We're on the right, sibling is on the left
                sibling_hash = level[cert_index - 1]
                position = "left"
            
            proof.append({
                "hash": sibling_hash,
                "position": position
            })
            
            # Move to parent index for next level
            cert_index = cert_index // 2
        
        return proof
    
    def verify_proof(self, cert_hash: str, proof: List[Dict[str, Any]], expected_root: str) -> bool:
        """Verify a Merkle proof"""
        current_hash = cert_hash
        
        for proof_step in proof:
            sibling_hash = proof_step["hash"]
            position = proof_step["position"]
            
            if position == "left":
                # Sibling is on the left
                current_hash = self._hash_pair(sibling_hash, current_hash)
            else:
                # Sibling is on the right
                current_hash = self._hash_pair(current_hash, sibling_hash)
        
        return current_hash == expected_root

class CertificateBatch:
    """Manages a batch of certificates for Merkle tree processing"""
    
    def __init__(self):
        self.certificates = []
        self.merkle_tree = MerkleTree()
        self.root_hash = None
    
    def add_certificate(self, cert_data: Dict[str, Any]) -> str:
        """Add a certificate to the batch and return its hash"""
        # Compute certificate hash
        cert_hash = hashlib.sha256(json.dumps(cert_data, sort_keys=True).encode()).hexdigest()
        
        # Add to our batch
        cert_info = {
            "cert_data": cert_data,
            "hash": cert_hash
        }
        self.certificates.append(cert_info)
        
        # Add to Merkle tree
        self.merkle_tree.add_certificate(cert_hash)
        
        return cert_hash
    
    def finalize_batch(self) -> str:
        """Finalize the batch and generate Merkle root"""
        self.root_hash = self.merkle_tree.build_tree()
        return self.root_hash
    
    def get_certificate_proof(self, cert_hash: str) -> Dict[str, Any]:
        """Get complete certificate data with Merkle proof"""
        if not self.root_hash:
            raise ValueError("Batch not finalized. Call finalize_batch() first")
        
        # Find certificate
        cert_info = None
        for cert in self.certificates:
            if cert["hash"] == cert_hash:
                cert_info = cert
                break
        
        if not cert_info:
            raise ValueError(f"Certificate with hash {cert_hash} not found")
        
        # Generate proof
        proof = self.merkle_tree.generate_proof(cert_hash)
        
        return {
            "hash": cert_hash,
            "merkle_proof": proof,
            "merkle_root": self.root_hash,
            "cert_data": cert_info["cert_data"]
        }

def create_test_batch():
    """Create a test batch to demonstrate correct Merkle proof generation"""
    print("🧪 Creating Test Merkle Tree Batch")
    print("=" * 50)
    
    batch = CertificateBatch()
    
    # Add test certificates (similar to your existing ones)
    test_certs = [
        {
            "certID": "1_1759236117170_54245695",
            "universityID": "TEST123",
            "studentName": "Kumar Utkarsh",
            "rollNumber": "240150016",
            "courseName": "B.Tech",
            "grade": 9.09,
            "dateOfIssue": "2025-09-30"
        },
        {
            "certID": "2_1759236117171_895422413", 
            "universityID": "TEST123",
            "studentName": "Student Two",
            "rollNumber": "240150017",
            "courseName": "B.Tech",
            "grade": 8.5,
            "dateOfIssue": "2025-09-30"
        },
        {
            "certID": "3_1759236117180_399348921",
            "universityID": "TEST123", 
            "studentName": "Student Three",
            "rollNumber": "240150018",
            "courseName": "B.Tech",
            "grade": 9.2,
            "dateOfIssue": "2025-09-30"
        },
        {
            "certID": "4_1759236117183_356438379",
            "universityID": "TEST123",
            "studentName": "Student Four", 
            "rollNumber": "240150019",
            "courseName": "B.Tech",
            "grade": 8.8,
            "dateOfIssue": "2025-09-30"
        },
        {
            "certID": "5_1759236117185_407728473",
            "universityID": "TEST123",
            "studentName": "Mukesh Kumar",
            "rollNumber": None,
            "courseName": "B.Tech",
            "grade": 9.09,
            "dateOfIssue": "2025-09-30"
        }
    ]
    
    # Add certificates to batch
    cert_hashes = []
    for cert in test_certs:
        cert_hash = batch.add_certificate(cert)
        cert_hashes.append(cert_hash)
        print(f"📋 Added cert {cert['certID']}: {cert_hash[:16]}...")
    
    # Finalize batch
    root_hash = batch.finalize_batch()
    print(f"\n🌳 Merkle Root: {root_hash}")
    
    # Generate proofs for each certificate
    print(f"\n🔍 Generating Proofs:")
    for i, cert_hash in enumerate(cert_hashes):
        cert_proof = batch.get_certificate_proof(cert_hash)
        cert_id = test_certs[i]["certID"]
        
        print(f"\n📜 Certificate {cert_id}:")
        print(f"   Hash: {cert_hash}")
        print(f"   Proof steps: {len(cert_proof['merkle_proof'])}")
        
        # Verify the proof
        is_valid = batch.merkle_tree.verify_proof(
            cert_hash, 
            cert_proof['merkle_proof'], 
            root_hash
        )
        print(f"   Proof valid: {'✅' if is_valid else '❌'}")
        
        # Show proof details
        for j, step in enumerate(cert_proof['merkle_proof']):
            print(f"   Step {j+1}: {step['hash'][:16]}... (position: {step['position']})")
    
    return batch, root_hash

if __name__ == "__main__":
    # Demonstrate correct Merkle proof generation
    batch, root = create_test_batch()
    
    print(f"\n" + "=" * 50)
    print("✅ Correct Merkle Tree Implementation Complete!")
    print("📋 Use this for future certificate batches to ensure")
    print("🔒 proper Merkle proof verification.")
    print(f"=" * 50)