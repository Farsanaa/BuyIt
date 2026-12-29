import os
os.environ["BRIDGE_DEMO"] = "1"
import run, tempfile, subprocess, threading
if not (run.HERE / "check-signup.cjs").exists():
    raise SystemExit("Missing check-signup.cjs. Run integration/test_flow.py for form checks.")
from django.conf import settings
from django.core.management import call_command
from django.core.servers.basehttp import WSGIServer, WSGIRequestHandler, get_internal_wsgi_application
with tempfile.TemporaryDirectory(dir=run.HERE) as tmp:
    settings.SESSION_FILE_PATH=tmp
    settings.DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':tmp+'/test.sqlite3'}}
    run.django.setup()
    call_command('migrate',interactive=False,verbosity=0)
    with WSGIServer(('127.0.0.1',8197),WSGIRequestHandler) as server:
        server.set_app(get_internal_wsgi_application())
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            subprocess.run(['node',str(run.HERE/'check-signup.cjs')],check=True)
        finally:
            server.shutdown()
            from django.db import connections
            connections.close_all()
