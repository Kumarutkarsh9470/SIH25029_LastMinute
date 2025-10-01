import os
import sys
import json
import base64
from datetime import datetime
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.backends import default_backend

class KeyManager:
    def __init__(self, keys_dir: str = 'keys'):
        self.keys_dir = Path(keys_dir)
        self.keys_dir.mkdir(exist_ok=True)
        self.keys_file = self.keys_dir / 'university_keys.json'
        self.keys_data = self._load_keys()

    def _load_keys(self) -> dict:
        """Load existing keys from file"""
        if self.keys_file.exists():
            with open(self.keys_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_keys(self):
        """Save keys to file"""
        with open(self.keys_file, 'w') as f:
            json.dump(self.keys_data, f, indent=4)

    def generate_key_pair(self, university_id: str, university_name: str):
        """Generate new RSA key pair for a university"""
        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend()
        )
        
        # Get public key
        public_key = private_key.public_key()
        
        # Serialize private key
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        
        # Serialize public key
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        
        # Store keys
        self.keys_data[university_id] = {
            "private_key": private_pem.decode('utf-8'),
            "public_key": public_pem.decode('utf-8'),
            "created_at": datetime.now().isoformat(),
            "university_name": university_name
        }
        
        self._save_keys()
        return private_key, public_key

    def get_keys(self, university_id: str):
        """Get existing keys for a university"""
        if university_id not in self.keys_data:
            return None, None
            
        key_data = self.keys_data[university_id]
        
        private_key = serialization.load_pem_private_key(
            key_data["private_key"].encode('utf-8'),
            password=None,
            backend=default_backend()
        )
        
        public_key = serialization.load_pem_public_key(
            key_data["public_key"].encode('utf-8'),
            backend=default_backend()
        )
        
        return private_key, public_key

class TokenGenerator:
    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager

    def create_token(self, cert_id: str, transaction_id: str, university_id: str) -> dict:
        """Create and sign a token for a certificate"""
        # Get university's private key
        private_key, _ = self.key_manager.get_keys(university_id)
        if not private_key:
            private_key, _ = self.key_manager.generate_key_pair(
                university_id,
                f"University {university_id}"
            )

        # Create token data
        token_data = {
            "certID": cert_id,
            "transactionID": transaction_id,
            "universityID": university_id,
            "timestamp": datetime.now().isoformat()
        }
        
        # Convert token data to string
        token_string = json.dumps(token_data, sort_keys=True)
        
        # Sign the token
        signature = private_key.sign(
            token_string.encode('utf-8'),
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        # Create final token
        token = {
            "data": token_data,
            "signature": base64.b64encode(signature).decode('utf-8')
        }
        
        return token

    def verify_token(self, token: dict, university_id: str) -> bool:
        """Verify a token's signature"""
        try:
            # Get university's public key
            _, public_key = self.key_manager.get_keys(university_id)
            if not public_key:
                return False
            
            # Get token data and signature
            token_data = token["data"]
            signature = base64.b64decode(token["signature"])
            
            # Convert token data to string (same way as signing)
            token_string = json.dumps(token_data, sort_keys=True)
            
            # Verify signature
            public_key.verify(
                signature,
                token_string.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            
            return True
        except Exception:
            return False

def save_token(token: dict, cert_id: str):
    """Save token to a file in the python_ocr/tokens directory, regardless of working directory"""
    script_dir = Path(__file__).parent
    tokens_dir = script_dir / "tokens"
    tokens_dir.mkdir(exist_ok=True)
    
    token_file = tokens_dir / f"{cert_id}_token.json"
    with open(token_file, 'w') as f:
        json.dump(token, f, indent=4)

def main():
    """Main function to generate tokens for certificates"""
    if len(sys.argv) != 2:
        print("Usage: python token_generator.py <session_folder_path>")
        print("Example: python token_generator.py uploads/tmp/TEST123_1234567890")
        return
    
    session_folder = sys.argv[1]
    print(f"Processing token generation for session: {session_folder}")
    
    # Initialize key manager and token generator
    key_manager = KeyManager()
    token_generator = TokenGenerator(key_manager)

    # Generate or get keys for TEST123 university
    private_key, public_key = key_manager.get_keys("TEST123")
    if not private_key:
        print("Generating new key pair for TEST123...")
        private_key, public_key = key_manager.generate_key_pair(
            "TEST123",
            "Test University"
        )
        print("Keys generated and saved.")

    # Find latest combined_results_*.json in extracted_data
    extracted_dir = Path("extracted_data")
    combined_files = sorted(extracted_dir.glob("combined_results_*.json"), reverse=True)
    if not combined_files:
        print("No combined_results_*.json found in extracted_data. Please run OCR script first.")
        return
    
    latest_combined = combined_files[0]
    print(f"Using extracted data: {latest_combined}")

    with open(latest_combined, 'r', encoding='utf-8') as f:
        all_sessions = json.load(f)

    # Read IPFS data to get transaction IDs for each certificate
    ipfs_dir = Path("IPFS")
    tokens_generated = 0
    
    for cert in all_sessions:
        try:
            print(f"Processing cert: {cert}")
            cert_id = cert.get('raw_data', {}).get('certID')
            if not cert_id:
                cert_id = cert.get('source_file') or f"cert_{cert.get('page_number','unknown')}"
            
            # Try to find transaction ID from IPFS data
            transaction_id = None
            ipfs_files = list(ipfs_dir.glob("*.json"))
            for ipfs_file in ipfs_files:
                with open(ipfs_file, 'r') as f:
                    ipfs_data = json.load(f)
                if ipfs_data.get('certID') == cert_id:
                    transaction_id = ipfs_data.get('transactionID')
                    break
            
            if not transaction_id:
                transaction_id = f"txn_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            university_id = cert.get('raw_data', {}).get('universityID', 'TEST123')
            print(f"cert_id: {cert_id}, transaction_id: {transaction_id}, university_id: {university_id}")
            
            token = token_generator.create_token(
                cert_id,
                transaction_id,
                university_id
            )
            save_token(token, cert_id)
            print(f"Created and saved token for certificate {cert_id}")
            
            is_valid = token_generator.verify_token(token, university_id)
            print(f"Token verification for {cert_id}: {'Success' if is_valid else 'Failed'}")
            tokens_generated += 1
            
        except Exception as e:
            print(f"Error processing cert: {e}")
    
    print(f"\nToken generation completed! Generated {tokens_generated} tokens.")

if __name__ == "__main__":
    main()