import hashlib
import json
import sys
from typing import List, Dict, Any
from pathlib import Path
import os
from datetime import datetime

class CertificateHasher:
    @staticmethod
    def compute_hash(data: Dict[str, Any]) -> str:
        """Compute SHA256 hash of canonical certificate data"""
        # Sort the dictionary to ensure consistent ordering
        sorted_data = json.dumps(data, sort_keys=True)
        return hashlib.sha256(sorted_data.encode()).hexdigest()

class MerkleTree:
    def __init__(self, leaves: List[str]):
        self.leaves = leaves
        self.layers = self._build_tree()
        
    def _build_tree(self) -> List[List[str]]:
        """Build the Merkle tree from leaf nodes up"""
        if not self.leaves:
            return [[]]
            
        layers = [self.leaves]
        
        while len(layers[-1]) > 1:
            layer = layers[-1]
            next_layer = []
            
            # Process pairs of nodes
            for i in range(0, len(layer), 2):
                if i + 1 < len(layer):
                    # Hash the pair of nodes
                    combined = layer[i] + layer[i + 1]
                    next_hash = hashlib.sha256(combined.encode()).hexdigest()
                else:
                    # If odd number of nodes, promote the last one
                    next_hash = layer[i]
                next_layer.append(next_hash)
            
            layers.append(next_layer)
            
        return layers
    
    @property
    def root(self) -> str:
        """Get the Merkle root hash"""
        return self.layers[-1][0] if self.layers[-1] else ""
    
    def get_proof(self, leaf_index: int) -> List[Dict[str, str]]:
        """Generate Merkle proof for a leaf node"""
        if leaf_index < 0 or leaf_index >= len(self.leaves):
            return []
            
        proof = []
        current_index = leaf_index
        
        for layer in self.layers[:-1]:  # Exclude root layer
            is_left = current_index % 2 == 0
            pair_index = current_index + 1 if is_left else current_index - 1
            
            if pair_index < len(layer):
                proof.append({
                    'position': 'right' if is_left else 'left',
                    'hash': layer[pair_index]
                })
            
            current_index //= 2
            
        return proof

def get_next_cert_id(ipfs_dir: Path) -> str:
    """Generate next sequential certID"""
    existing_files = list(ipfs_dir.glob('cert_*.json'))
    if not existing_files:
        return "cert_1"
    existing_ids = [int(f.stem.split('_')[1]) for f in existing_files]
    return f"cert_{max(existing_ids) + 1}"

def generate_transaction_id() -> str:
    """Generate a unique transaction ID based on timestamp and random suffix"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    return f"tx_{timestamp}"

def process_certificates(combined_results_path: str) -> Dict:
    """Process certificates to generate hashes and Merkle tree"""
    # Load combined results
    with open(combined_results_path, 'r') as f:
        results = json.load(f)
    
    # Initialize hasher
    hasher = CertificateHasher()
    
    # Process each certificate
    certificates_data = []
    leaf_hashes = []
    
    # Generate transaction ID for this batch
    transaction_id = generate_transaction_id()
    
    for cert in results:
        # Accept both old and new formats: if it's a dict with 'certificates', use that; if it's a cert, use directly
        if isinstance(cert, dict) and 'certificates' in cert:
            for c in cert['certificates']:
                if c.get('canonical_data'):
                    # Use existing certID from OCR results, don't generate new one
                    cert_id = c['canonical_data'].get('certID') or c.get('raw_data', {}).get('certID') or f"cert_{len(certificates_data) + 1}"
                    cert_hash = hasher.compute_hash(c['canonical_data'])
                    cert_data = {
                        'certID': cert_id,
                        'certificate_hash': cert_hash,
                        'canonical_data': c['canonical_data'],
                        'source_file': c['source_file'],
                        'timestamp': c['timestamp'],
                        'transactionID': transaction_id
                    }
                    certificates_data.append(cert_data)
                    leaf_hashes.append(cert_hash)
        elif isinstance(cert, dict) and cert.get('canonical_data'):
            # Use existing certID from OCR results, don't generate new one
            cert_id = cert['canonical_data'].get('certID') or cert.get('raw_data', {}).get('certID') or f"cert_{len(certificates_data) + 1}"
            cert_hash = hasher.compute_hash(cert['canonical_data'])
            cert_data = {
                'certID': cert_id,
                'certificate_hash': cert_hash,
                'canonical_data': cert['canonical_data'],
                'source_file': cert['source_file'],
                'timestamp': cert['timestamp'],
                'transactionID': transaction_id
            }
            certificates_data.append(cert_data)
            leaf_hashes.append(cert_hash)
    
    # Build Merkle tree
    merkle_tree = MerkleTree(leaf_hashes)
    
    # Generate proofs for each certificate
    for i, cert_data in enumerate(certificates_data):
        cert_data['merkle_proof'] = merkle_tree.get_proof(i)
    
    return {
        'merkle_root': merkle_tree.root,
        'certificates': certificates_data,
        'timestamp': datetime.now().isoformat()
    }

def save_to_ipfs_folder(certificates_data: List[Dict], base_path: str):
    """Save certificate hashes and proofs to IPFS folder"""
    ipfs_dir = Path(base_path) / 'IPFS'
    ipfs_dir.mkdir(exist_ok=True)
    
    # Save each certificate's data
    for cert in certificates_data:
        filename = f"{cert['certID']}.json"
        filepath = ipfs_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump({
                'certID': cert['certID'],
                'certificate_hash': cert['certificate_hash'],
                'canonical_data': cert['canonical_data'],
                'merkle_proof': cert['merkle_proof'],
                'source_file': cert['source_file'],
                'timestamp': cert['timestamp'],
                'transactionID': cert['transactionID']
            }, f, indent=2)

def save_merkle_root(merkle_root: str, transaction_id: str, base_path: str):
    """Save Merkle root to polygon folder"""
    polygon_dir = Path(base_path) / 'polygon'
    polygon_dir.mkdir(exist_ok=True)
    
    # Save Merkle root with transactionID
    filename = f"{transaction_id}.json"
    filepath = polygon_dir / filename
    
    with open(filepath, 'w') as f:
        json.dump({
            'transactionID': transaction_id,
            'merkle_root': merkle_root,
            'timestamp': datetime.now().isoformat()
        }, f, indent=2)

def main():
    """Main function to process certificates and generate hashes"""
    if len(sys.argv) != 2:
        print("Usage: python hash_processor.py <session_folder_path>")
        print("Example: python hash_processor.py uploads/tmp/TEST123_1234567890")
        return
    
    session_folder = sys.argv[1]
    print(f"Processing hash generation for session: {session_folder}")
    
    base_path = Path(__file__).parent
    combined_results_files = sorted(
        Path(base_path / 'extracted_data').glob('combined_results_*.json')
    )
    if not combined_results_files:
        print("No combined_results_*.json files found in extracted_data. Please run OCR script first.")
        return
    
    latest_results = combined_results_files[-1]
    print(f"Using extracted data: {latest_results}")

    # Process certificates
    result = process_certificates(str(latest_results))

    if not result['certificates']:
        print("No valid certificates found in the latest combined results. Exiting.")
        return

    # Get transaction ID from first certificate (all certificates in batch share same transaction ID)
    transaction_id = result['certificates'][0]['transactionID']

    # Save certificate hashes and proofs to IPFS folder
    save_to_ipfs_folder(result['certificates'], base_path)

    # Save Merkle root to polygon folder
    save_merkle_root(result['merkle_root'], transaction_id, base_path)

    print(f"Processed {len(result['certificates'])} certificates")
    print(f"Merkle root: {result['merkle_root']}")
    print(f"Transaction ID: {transaction_id}")

if __name__ == "__main__":
    main()