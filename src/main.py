"""Entry point. Run from the repository folder:  python src/main.py  (opens the GUI in a browser)."""

import os
import subprocess
import sys

if __name__ == "__main__":
    gui = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui.py")
    subprocess.run([sys.executable, "-m", "streamlit", "run", gui])
