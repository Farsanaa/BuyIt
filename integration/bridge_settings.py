from marketplace.settings import *
import secrets

HERE = Path(__file__).resolve().parent
DEMO = os.environ.get('BRIDGE_DEMO') == '1'
RUNTIME = HERE / ('demo' if DEMO else 'runtime')
SESSION_FILE_PATH = str(RUNTIME / 'sessions')
Path(SESSION_FILE_PATH).mkdir(parents=True, exist_ok=True)
SESSION_ENGINE = 'django.contrib.sessions.backends.file'
SESSION_COOKIE_NAME = 'explore_demo' if DEMO else 'explore_buyit'
CSRF_COOKIE_NAME = SESSION_COOKIE_NAME + '_csrf'
key = RUNTIME / 'secret'
if not key.exists():
    key.write_text(secrets.token_urlsafe(64))
SECRET_KEY = key.read_text()
ROOT_URLCONF = 'bridge_urls'
ALLOWED_HOSTS = ['localhost','127.0.0.1']
DEBUG = True
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
MEDIA_ROOT = RUNTIME / 'media'
MEDIA_URL = '/media/'
STATIC_URL = '/static/'
MIDDLEWARE.append('bridge_urls.MarketplaceGate')
if DEMO:
    DEBUG = True
    SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = False
    STORAGES["default"] = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
    DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':RUNTIME / 'demo.sqlite3'}}
else:
    DATABASES['default']['OPTIONS']['connect_timeout'] = 6
TEMPLATES[0]['DIRS'].insert(0, HERE / 'templates')
STATICFILES_DIRS.append(HERE / 'static')
TEMPLATES[0]['OPTIONS']['libraries'] = {'stock_nav': 'sidebar_tags'}
TEMPLATES[0]['OPTIONS']['context_processors'].append('campus.navigation')
