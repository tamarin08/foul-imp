"""Legacy entry point. Keep all event groups on the same reviewed source."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("write-dialogue.py")), run_name="__main__")
