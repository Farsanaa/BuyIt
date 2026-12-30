"""Check the active storefront and pending migrations without writing data."""
from pathlib import Path
import run
from django.conf import settings
from django.contrib.staticfiles import finders
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.template.loader import get_template
from django.urls import resolve

run.django.setup()
run.call_command("check")
assert resolve("/").func.__name__ == "landing"
assert resolve("/accounts/dashboard/").func.__name__ == "account_home"
assert settings.ROOT_URLCONF == "bridge_urls"
assert connection.vendor == "postgresql" or settings.DEMO
for folder in ("templates", "static"):
    base = run.HERE / folder
    for file in base.rglob("*"):
        if not file.is_file():
            continue
        name = file.relative_to(base).as_posix()
        found = get_template(name).origin.name if folder == "templates" else finders.find(name)
        assert found and Path(found).resolve() == file.resolve(), name
for name in ("public/index.html","public/app.js","public/style.css","explore-products.json"):
    assert (run.HERE.parent / "trial1" / name).is_file(), name
executor = MigrationExecutor(connection)
plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
if plan:
    raise SystemExit("Pending migrations detected. Consult the database owner.")
print("Routes, templates, static files and migration state verified.")
