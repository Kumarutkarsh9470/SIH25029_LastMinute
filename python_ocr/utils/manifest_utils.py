import os
import json
from pathlib import Path

def update_manifest_stage(session_id: str, stage: str) -> None:
    """
    Update the processing stage in the upload manifest file
    
    Args:
        session_id (str): The session ID
        stage (str): The current processing stage
    """
    # Get absolute path to backend uploads directory
    current_dir = Path(__file__).resolve().parent.parent
    upload_dir = os.getenv('UPLOAD_DIR', str(current_dir.parent / 'backend' / 'uploads' / 'tmp'))
    manifest_path = Path(upload_dir) / session_id / 'upload_manifest.json'
    
    print(f"Looking for manifest at: {manifest_path}")
    if not manifest_path.exists():
        print(f"Manifest file not found: {manifest_path}. Skipping update.")
        return
    try:
        # Read current manifest
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = json.load(f)
        # Update stage
        manifest['processingStage'] = stage
        manifest['status'] = 'completed' if stage == 'qr_complete' else 'processing'
        # Write back the updated manifest
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        print(f"Updated processing stage to: {stage}")
    except Exception as e:
        print(f"Failed to update manifest stage: {e}")
        # Do not raise, just log and continue