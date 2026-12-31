from marketplace.base_settings import *
import re
import secrets

HERE = Path(__file__).resolve().parent
DEMO = os.environ.get('BRIDGE_DEMO') == '1'
RUNTIME = HERE / ('demo' if DEMO else 'runtime')
from django.conf.global_settings import PASSWORD_HASHERS as DEFAULT_HASHERS

RUNTIME.mkdir(parents=True, exist_ok=True)
PASSWORD_HASHERS = ['session_hashers.SharedPBKDF2', *DEFAULT_HASHERS[1:]]
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
# Local copies on different ports share a browser cookie domain.
SESSION_COOKIE_NAME = 'stockout_demo' if DEMO else 'stockout'
CSRF_COOKIE_NAME = SESSION_COOKIE_NAME + '_csrf'
if DEMO:
    DEBUG = True
    SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = False
if DEMO and not SECRET_KEY:
    SECRET_KEY = secrets.token_urlsafe(64)
ROOT_URLCONF = 'bridge_urls'

MEDIA_ROOT = RUNTIME / 'media'
MEDIA_URL = '/media/'
# Optional read-only sources for products uploaded on another BuyIt host.
# Both point to the media root, one level above products/.
BUYIT_MEDIA_DIR = os.environ.get('BUYIT_MEDIA_DIR', '')
BUYIT_MEDIA_URL = os.environ.get('BUYIT_MEDIA_URL', '')
# The pooler login ends in the public project reference. Never expose the
# database login, password or any API key to the browser.
if not DEMO and not BUYIT_MEDIA_URL and storage_host and AWS_STORAGE_BUCKET_NAME:
    BUYIT_MEDIA_URL = 'https://' + AWS_S3_CUSTOM_DOMAIN
if not DEMO and not BUYIT_MEDIA_URL:
    db = DATABASES['default']
    if db['HOST'].endswith('.pooler.supabase.com'):
        project = db['USER'].rsplit('.', 1)[-1]
        if re.fullmatch(r'[a-z0-9]{20}', project):
            BUYIT_MEDIA_URL = f'https://{project}.supabase.co/storage/v1/object/public/product-images'
STORAGES = {
    'default': {'BACKEND': 'product_media.ProductStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
# Keep demo fixtures isolated. A configured shared checkout must write to the
# same bucket that supplies its public image URLs.
SHARED_MEDIA = not DEMO and all((AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
    AWS_STORAGE_BUCKET_NAME, AWS_S3_ENDPOINT_URL, AWS_S3_REGION_NAME))
if SHARED_MEDIA:
    from botocore.config import Config
    STORAGES['default'] = {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': {'client_config': Config(
            signature_version='s3v4', s3={'addressing_style': 'path'},
            connect_timeout=4, read_timeout=15, retries={'max_attempts': 2},
            request_checksum_calculation='when_required',
            response_checksum_validation='when_required',
        )},
    }
STATIC_URL = '/static/'
MIDDLEWARE.append('bridge_urls.MarketplaceGate')
if DEMO:
    DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':RUNTIME / 'demo.sqlite3'}}
else:
    DATABASES['default']['OPTIONS']['connect_timeout'] = 6
TEMPLATES[0]['DIRS'].insert(0, HERE / 'templates')
# The integration launcher runs without Django's reloader. Read local templates
# on each request so fresh scripts never run against cached dashboard markup.
TEMPLATES[0]['APP_DIRS'] = False
TEMPLATES[0]['OPTIONS']['loaders'] = [
    'django.template.loaders.filesystem.Loader',
    'django.template.loaders.app_directories.Loader',
]
STATICFILES_DIRS.append(HERE / 'static')
TEMPLATES[0]['OPTIONS']['libraries'] = {'stock_nav': 'sidebar_tags'}
TEMPLATES[0]['OPTIONS']['context_processors'].append('campus.navigation')
INSTALLED_APPS = [*INSTALLED_APPS, 'handoff']

GEMINI_API_KEY = os.getenv('GEMINI_API_KEY','').strip()
GEMINI_MODEL = os.getenv('GEMINI_MODEL') or 'gemini-3.1-flash-lite'

INSTALLED_APPS.append('ai_features')
INSTALLED_APPS.append('portfolio')
INSTALLED_APPS.append('messaging')
