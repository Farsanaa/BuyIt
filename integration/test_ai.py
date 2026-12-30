"""Use a disposable SQLite database and never contact Gemini."""
import tempfile
from pathlib import Path
import run
import os
os.environ['BRIDGE_DEMO'] = '1'
from django.conf import settings

with tempfile.TemporaryDirectory(dir=run.HERE) as tmp:
    settings.RUNTIME = settings.MEDIA_ROOT = Path(tmp)
    settings.SESSION_FILE_PATH = tmp
    settings.BUYIT_MEDIA_URL = settings.GEMINI_API_KEY = ''
    settings.DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
    run.django.setup()
    run.call_command('test', 'ai_features', interactive=False)
