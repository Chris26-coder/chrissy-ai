#!/usr/bin/env python3
"""
Chrissy AI Medical Assistant Setup Script
Handles installation, configuration, and first-time setup.
"""

import os
import sys
import subprocess
import platform
import json
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("[X] Python 3.8 or higher is required!")
        print(f"Current version: {sys.version}")
        sys.exit(1)
    print(f"[+] Python version: {sys.version.split()[0]}")


def check_system_requirements():
    """Check system requirements and dependencies."""
    system = platform.system()
    print(f"[*] Operating System: {system}")

    if system == "Windows":
        print("    Windows detected - ensure you have:")
        print("    - Microsoft Visual C++ Redistributable")
        print("    - Windows Media Feature Pack (for audio)")
    elif system == "Linux":
        print("    Linux detected - ensure you have:")
        print("    - sudo apt-get install portaudio19-dev python3-pyaudio")
        print("    - sudo apt-get install ffmpeg")
    elif system == "Darwin":
        print("    macOS detected - ensure you have:")
        print("    - brew install portaudio")
        print("    - brew install ffmpeg")


def install_ollama():
    """Install Ollama if not present."""
    try:
        subprocess.run(["ollama", "--version"], check=True, capture_output=True)
        print("[+] Ollama is already installed")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("[!] Ollama is NOT installed.")
        system = platform.system()
        if system == "Windows":
            print("    Please download and install Ollama from: https://ollama.ai/download/windows")
        elif system == "Linux":
            print("    Run: curl -fsSL https://ollama.ai/install.sh | sh")
        elif system == "Darwin":
            print("    Please download and install Ollama from: https://ollama.ai/download/mac")
        return False


def pull_ollama_model(model_name: str = "gemma3:1b"):
    """Pull the required Ollama model."""
    print(f"[*] Pulling model: {model_name}")
    try:
        subprocess.run(["ollama", "pull", model_name], check=True)
        print(f"[+] Model '{model_name}' ready")
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"[!] Failed to pull model: {e}")
        print("    Make sure Ollama is installed and running: ollama serve")


def install_pip_dependencies():
    """Install pip dependencies from requirements.txt."""
    requirements_file = Path(__file__).parent / "requirements.txt"
    if requirements_file.exists():
        print("[*] Installing pip dependencies...")
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install", "-r", str(requirements_file)
            ], check=True)
            print("[+] Dependencies installed")
        except subprocess.CalledProcessError as e:
            print(f"[!] Some dependencies failed to install: {e}")
            print("    You may need to install them manually.")
    else:
        print("[!] requirements.txt not found, skipping pip install")


def create_directories():
    """Create necessary directories."""
    dirs = ["medical_knowledge_db", "logs"]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
        print(f"    Created directory: {d}")


def create_initial_memory():
    """Create initial empty memory file."""
    memory_file = "memory.json"
    if not os.path.exists(memory_file):
        with open(memory_file, "w", encoding="utf-8") as f:
            json.dump([], f)
        print(f"    Created {memory_file}")
    else:
        print(f"    {memory_file} already exists")


def main():
    """Run the complete setup process."""
    print("=" * 60)
    print("  Chrissy AI -- Medical Assistant Setup")
    print("=" * 60)
    print()

    print("Step 1: Checking Python version...")
    check_python_version()
    print()

    print("Step 2: Checking system requirements...")
    check_system_requirements()
    print()

    print("Step 3: Installing Python dependencies...")
    install_pip_dependencies()
    print()

    print("Step 4: Setting up Ollama...")
    ollama_ok = install_ollama()
    print()

    if ollama_ok:
        print("Step 5: Pulling LLM model...")
        pull_ollama_model()
        print()

    print("Step 6: Creating directories...")
    create_directories()
    print()

    print("Step 7: Creating initial files...")
    create_initial_memory()
    print()

    print("=" * 60)
    print("[+] Setup complete!")
    print()
    if not ollama_ok:
        print("IMPORTANT: Ollama is required but not installed.")
        print("   1. Install from: https://ollama.ai/download/windows")
        print("   2. Then run: ollama pull gemma3:1b")
        print("   3. Then run: ollama serve")
        print()
    print("To start Chrissy AI:")
    print("   py main.py")
    print()
    print("Make sure Ollama is running first:")
    print("   ollama serve")
    print("=" * 60)


if __name__ == "__main__":
    main()
