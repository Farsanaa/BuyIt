"""Compatibility entry point for the one Django management CLI."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ['DJANGO_SETTINGS_MODULE'] = 'marketplace.settings'
import django
from django.core.management import call_command

if __name__ == '__main__':
    from manage import main
    args = sys.argv[1:]
    if '--demo' in args:
        os.environ['BRIDGE_DEMO'] = '1'
        args.remove('--demo')
    if '--check' in args:
        main(['check'])
    else:
        main(['runserver', *(a.split('=',1)[1] if a.startswith('--port=') else a for a in args)])
