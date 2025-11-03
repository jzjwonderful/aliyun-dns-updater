#!/usr/bin/env python
"""
Simple runner script for Aliyun DNS Updater
Can be run directly without activating virtual environment
"""

import subprocess
import sys
import os
from pathlib import Path

# Get the directory where this script is located
script_dir = Path(__file__).parent.absolute()

# Path to the virtual environment Python
if sys.platform == "win32":
    python_path = script_dir / "venv" / "Scripts" / "python.exe"
else:
    python_path = script_dir / "venv" / "bin" / "python"

# Path to main.py
main_script = script_dir / "src" / "main.py"

# Check if virtual environment exists
if not python_path.exists():
    print("Error: Virtual environment not found.")
    print("Please run 'python -m venv venv' and 'pip install -r requirements.txt' first.")
    sys.exit(1)

# Pass all command line arguments to main.py
args = [str(python_path), str(main_script)] + sys.argv[1:]

# Run the main script
try:
    subprocess.run(args, check=True)
except subprocess.CalledProcessError as e:
    sys.exit(e.returncode)
except KeyboardInterrupt:
    print("\nInterrupted by user")
    sys.exit(130)
