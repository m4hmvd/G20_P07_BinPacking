"""Entry point for BinPackingSolver.

Run from the repo root:  uv run python src/main.py
It starts Streamlit, which opens the solver page in your web browser.
"""

import os
import subprocess
import sys


def main():
    """Start the Streamlit page in src/gui.py."""
    gui_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui.py")
    subprocess.run([sys.executable, "-m", "streamlit", "run", gui_file])


if __name__ == "__main__":
    main()
