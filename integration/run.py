"""Local launcher. Never create bytecode in either source tree."""
import sys
sys.dont_write_bytecode = True
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / 'deps'), str(HERE.parent)]
os.environ['DJANGO_SETTINGS_MODULE'] = 'bridge_settings'
if '--demo' in sys.argv:
    os.environ['BRIDGE_DEMO'] = '1'

import django
from django.core.management import call_command

if __name__ == '__main__':
    django.setup()
    from django.conf import settings
    from django.db import connection, DatabaseError
    call_command('check')
    if settings.DEMO:
        call_command('migrate', interactive=False, verbosity=0)
        from products.models import Category
        if not Category.objects.exists():
            from catalog import seed_categories
            seed_categories()
        print('Isolated local demo. Accounts are stored in integration only.')
    else:
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT user_id FROM accounts_user LIMIT 0')
        except DatabaseError as error:
            sys.exit(f'BuyIt PostgreSQL check failed ({type(error).__name__}). Check network, DB settings and schema. For isolated testing use python integration/run.py --demo')
        print('BuyIt PostgreSQL account table accessible.')
    if '--check' not in sys.argv:
        call_command('runserver', '127.0.0.1:8000', use_reloader=False)
