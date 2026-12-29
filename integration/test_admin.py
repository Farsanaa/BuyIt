import os
os.environ["BRIDGE_DEMO"] = "1"
import run, tempfile, subprocess, threading, secrets
from django.conf import settings
from django.core.management import call_command
from django.core.servers.basehttp import WSGIServer, WSGIRequestHandler, get_internal_wsgi_application
from django.test import Client
with tempfile.TemporaryDirectory(dir=run.HERE) as tmp:
    settings.SESSION_FILE_PATH=tmp
    settings.RUNTIME=run.HERE / tmp
    settings.DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':tmp+'/test.sqlite3'}}
    run.django.setup()
    call_command('migrate',interactive=False,verbosity=0)
    from accounts.models import User
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.contrib.auth.models import Permission
    pw=secrets.token_urlsafe(18)
    User.objects.create_superuser('demo-admin','demo@example.com','Campus Admin',password=pw)
    member=User.objects.create_user('member','member@example.com','Member','staff',password=pw)
    c=Client(HTTP_HOST='127.0.0.1')
    assert c.get('/admin/').status_code==302
    c.force_login(member)
    assert c.get('/admin/').status_code==302
    assert c.get('/accounts/dashboard/').status_code==200
    for path in ['profile','edit-profile','change-password']:
        normal=c.get('/accounts/'+path+'/')
        assert normal.status_code==200 and b'stock-header' not in normal.content
    member.is_staff=True
    member.save()
    member.user_permissions.add(Permission.objects.get(codename='view_product'))
    html=c.get('/admin/').content
    assert b'/admin/products/product/' in html and b'/admin/accounts/user/' not in html and b'/admin/products/product/add/' not in html
    if not (run.HERE / "check-admin.cjs").exists():
        print("Browser checks skipped because check-admin.cjs is missing.")
        from django.db import connections
        connections.close_all()
        raise SystemExit(0)
    with WSGIServer(('127.0.0.1',8197),WSGIRequestHandler) as server:
        server.set_app(StaticFilesHandler(get_internal_wsgi_application()))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            subprocess.run(['node',str(run.HERE/'check-admin.cjs')],env={**os.environ,'TEST_PW':pw},check=True)
        finally:
            server.shutdown()
            from django.db import connections
            connections.close_all()
