"""Canonical settings for CLI, WSGI and ASGI."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'integration'))
from bridge_settings import *
