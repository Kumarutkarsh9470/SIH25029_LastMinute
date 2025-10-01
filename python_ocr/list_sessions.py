#!/usr/bin/env python3
"""
Session Helper - Find and List Available Sessions
================================================

This script helps you find session IDs for processing.

Usage:
    python list_sessions.py              # List all sessions
    python list_sessions.py TEST123      # List sessions for specific university
"""

import sys
import os
from pathlib import Path
from datetime import datetime

def list_sessions(university_filter=None):
    """List all available session folders"""
    uploads_dir = Path("../backend/uploads/tmp")
    
    if not uploads_dir.exists():
        print("❌ No uploads directory found at: ../backend/uploads/tmp")
        return []
    
    sessions = []
    for session_dir in uploads_dir.iterdir():
        if session_dir.is_dir():
            session_id = session_dir.name
            if university_filter and not session_id.startswith(university_filter):
                continue
                
            # Get session info
            manifest_file = session_dir / "upload_manifest.json"
            pdf_files = list(session_dir.glob("*.pdf"))
            
            session_info = {
                "session_id": session_id,
                "path": str(session_dir),
                "pdf_count": len(pdf_files),
                "has_manifest": manifest_file.exists(),
                "timestamp": session_dir.stat().st_mtime
            }
            
            if manifest_file.exists():
                try:
                    import json
                    with open(manifest_file) as f:
                        manifest = json.load(f)
                    session_info["university"] = manifest.get("univId", "Unknown")
                    session_info["upload_time"] = manifest.get("uploadTimestamp", "Unknown")
                    session_info["total_files"] = manifest.get("totalFiles", 0)
                except:
                    pass
            
            sessions.append(session_info)
    
    return sorted(sessions, key=lambda x: x["timestamp"], reverse=True)

def main():
    university_filter = sys.argv[1] if len(sys.argv) > 1 else None
    
    print("AVAILABLE SESSIONS")
    print("=" * 60)
    
    sessions = list_sessions(university_filter)
    
    if not sessions:
        if university_filter:
            print(f"No sessions found for university: {university_filter}")
        else:
            print("No sessions found. Upload certificates via the frontend first.")
        return
    
    for i, session in enumerate(sessions, 1):
        print(f"\n{i}. Session ID: {session['session_id']}")
        print(f"   PDF Files: {session['pdf_count']}")
        if session.get("university"):
            print(f"   University: {session['university']}")
        if session.get("upload_time"):
            print(f"   Upload Time: {session['upload_time'][:19]}")
        print(f"   Path: {session['path']}")
        
        # Show command to run pipeline
        print(f"   Command: python run_pipeline.py {session['path']}")
    
    print(f"\nQUICK COMMANDS")
    print("=" * 60)
    if sessions:
        latest = sessions[0]
        print(f"Process latest session:")
        print(f"   python run_pipeline.py {latest['path']}")
        
        print(f"\nProcess individual steps:")
        print(f"   python ocr_script.py {latest['path']}")
        print(f"   python hash_processor.py {latest['path']}")
        print(f"   python token_generator.py {latest['path']}")
        print(f"   python qr_processor.py {latest['path']}")

if __name__ == "__main__":
    main()