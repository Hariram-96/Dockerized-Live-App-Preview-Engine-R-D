#!/usr/bin/env python3
"""
Deploy a project from project.json to the preview engine
"""
import json
import requests
import sys
from pathlib import Path

API_BASE = "http://localhost/api/preview"
PROJECT_JSON = Path("project.json/project.json")

def create_preview():
    """Create a new preview container"""
    print("🚀 Creating preview container...")
    response = requests.post(f"{API_BASE}/create", json={})
    response.raise_for_status()
    data = response.json()
    preview_id = data["id"]
    preview_url = data["preview_url"]
    print(f"✅ Preview created: {preview_id}")
    print(f"🔗 URL: {preview_url}")
    return preview_id, preview_url

def load_project_files():
    """Load files from project.json"""
    print(f"📂 Loading project files from {PROJECT_JSON}...")
    with open(PROJECT_JSON, 'r') as f:
        files_data = json.load(f)

    # Convert to the format expected by the API
    files = []
    for item in files_data:
        if not item.get("is_binary", False):
            files.append({
                "path": item["file_path"],
                "content": item["content"]
            })

    print(f"✅ Loaded {len(files)} files")
    return files

def push_files(preview_id, files, batch_size=10):
    """Push files to the preview container in batches"""
    total = len(files)
    print(f"📤 Pushing {total} files to container...")

    for i in range(0, total, batch_size):
        batch = files[i:i+batch_size]
        batch_num = (i // batch_size) + 1
        total_batches = (total + batch_size - 1) // batch_size

        print(f"  Batch {batch_num}/{total_batches} ({len(batch)} files)...", end="", flush=True)

        response = requests.post(
            f"{API_BASE}/push",
            json={"id": preview_id, "files": batch}
        )
        response.raise_for_status()
        print(" ✓")

    print("✅ All files pushed successfully")

def install_dependencies(preview_id):
    """Trigger npm install in the container"""
    print("📦 Installing dependencies...")
    try:
        response = requests.post(
            f"{API_BASE}/install",
            json={"id": preview_id, "packages": []},
            timeout=30
        )
        response.raise_for_status()
        print("✅ Dependencies installed")
    except requests.exceptions.RequestException as e:
        print(f"⚠️  Install endpoint error (dependencies may auto-install): {e}")
        print("   The preview container will install dependencies automatically on first run.")

def main():
    try:
        # Check if project.json exists
        if not PROJECT_JSON.exists():
            print(f"❌ Error: {PROJECT_JSON} not found")
            sys.exit(1)

        # Step 1: Create preview container
        preview_id, preview_url = create_preview()

        # Step 2: Load project files
        files = load_project_files()

        # Step 3: Push files to container
        push_files(preview_id, files)

        # Step 4: Install dependencies
        install_dependencies(preview_id)

        print("\n" + "="*60)
        print("🎉 Project deployed successfully!")
        print("="*60)
        print(f"Preview ID: {preview_id}")
        print(f"Preview URL: {preview_url}")
        print("="*60)

    except requests.exceptions.RequestException as e:
        print(f"\n❌ API Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
