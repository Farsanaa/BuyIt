"""Compatibility launcher for the active Stockout integration."""
import os
from pathlib import Path
import sys

app = Path(__file__).resolve().parents[3] / 'fff' / 'integration' / 'run.py'
python = r'C:\Python314\python.exe'
if not app.is_file():
    sys.exit('Open Downloads/fff/integration to start Stockout.')
os.chdir(app.parent.parent)
os.execv(python, [python, '-B', str(app), *sys.argv[1:]])
