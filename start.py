#!/usr/bin/env python3
"""
DiaTrans Start Script
Starts both the backend API and the frontend development server.
"""
import os
import subprocess
import sys
from pathlib import Path

def main():
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)

    # Check if .env exists
    if not Path(".env").exists():
        print("⚠️  .env Datei nicht gefunden!")
        print("Bitte kopiere .env.example nach .env und trage deinen HF_TOKEN ein:")
        print("  cp .env.example .env")
        print("  nano .env  # HF_TOKEN=dein_token_hier")
        sys.exit(1)

    # Check for HF_TOKEN
    from dotenv import load_dotenv
    load_dotenv()

    if not os.getenv("HF_TOKEN"):
        print("⚠️  HF_TOKEN nicht in .env gefunden!")
        print("Bitte trage deinen Hugging Face Token ein:")
        print("  1. Gehe zu: https://huggingface.co/settings/tokens")
        print("  2. Erstelle einen Token mit 'Read' permissions")
        print("  3. Akzeptiere die Nutzungsbedingungen für:")
        print("     - https://huggingface.co/pyannote/speaker-diarization-3.1")
        print("     - https://huggingface.co/pyannote/segmentation-3.0")
        print("  4. Trage den Token in .env ein: HF_TOKEN=hf_...")
        sys.exit(1)

    print("🚀 Starte DiaTrans...")

    # Start backend
    backend_cmd = [sys.executable, "-m", "backend.api.main"]
    backend_process = subprocess.Popen(
        backend_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    print(f"✓ Backend läuft auf http://127.0.0.1:8000")
    print(f"✓ API-Dokumentation: http://127.0.0.1:8000/docs")
    print()
    print("Frontend starten mit:")
    print("  cd frontend && npm install && npm run dev")

    try:
        # Stream backend output
        for line in backend_process.stdout:
            print(line.rstrip())
    except KeyboardInterrupt:
        print("\n\n🛑 Stoppe DiaTrans...")
        backend_process.terminate()
        backend_process.wait()
        print("✓ Gestoppt")

if __name__ == "__main__":
    try:
        import dotenv
    except ImportError:
        print("Installiere dependencies...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "python-dotenv"])
        import dotenv

    main()
