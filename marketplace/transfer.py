"""Copy a stopped local installation into a new, private PostgreSQL schema."""
from io import BytesIO

from django.apps import apps
from django.core.management.base import CommandError
from django.db import connections, transaction
from django.db.migrations.executor import MigrationExecutor

from .database import database_config


def transfer(rehearse=True):
    import os
    if os.getenv("BUYIT_SCHEMA") == "public":
        raise CommandError("Team mode uses an existing catalog. Do not copy a separate database.")
    source = connections["default"]
    if source.settings_dict["HOST"] not in ("127.0.0.1", "localhost", "::1"):
        raise CommandError("Select the local database first.")
    cloud = database_config("local" if rehearse else "supabase")
    connections.databases["cloud"] = {**source.settings_dict, **cloud}
    dest = connections["cloud"]
    tables = sorted({m._meta.db_table for m in apps.get_models(include_auto_created=True)
                     if m._meta.managed and not m._meta.proxy})
    quote = source.ops.quote_name
    with transaction.atomic(), transaction.atomic(using="cloud"):
        with source.cursor() as src, dest.cursor() as dst:
            src.execute("SET LOCAL lock_timeout = '5s'")
            src.execute("LOCK TABLE " + ", ".join(map(quote, tables)) + " IN SHARE MODE")
            available = set(source.introspection.table_names(src))
            if available != set(tables) | {"django_migrations"}:
                raise CommandError("Unexpected local tables. Review the source before copying.")
            local = MigrationExecutor(source)
            if local.migration_plan(local.loader.graph.leaf_nodes()):
                raise CommandError("Apply local migrations before copying.")
            dst.execute("SELECT to_regnamespace('buyit')")
            if dst.fetchone()[0]:
                raise CommandError("Destination schema buyit exists. No changes made.")
            dst.execute("CREATE SCHEMA buyit")
            dst.execute("REVOKE ALL ON SCHEMA buyit FROM PUBLIC")
            if not rehearse:
                dst.execute("REVOKE ALL ON SCHEMA buyit FROM anon, authenticated")
            dst.execute("SET LOCAL search_path TO buyit")
            executor = MigrationExecutor(dest)
            executor.migrate(executor.loader.graph.leaf_nodes())
            dst.execute("SET CONSTRAINTS ALL DEFERRED")
            count = 0
            for name in tables:
                table = quote(name)
                src.execute(f"SELECT * FROM {table} LIMIT 0")
                cols = ", ".join(quote(field.name) for field in src.description)
                export = f"COPY (SELECT {cols} FROM {table} ORDER BY 1) TO STDOUT"
                original = BytesIO()
                src.copy_expert(export, original)
                original.seek(0)
                dst.copy_expert(f"COPY {table} ({cols}) FROM STDIN", original)
                replica = BytesIO()
                dst.copy_expert(export, replica)
                if original.getvalue() != replica.getvalue():
                    raise CommandError(f"Verification failed for {name}.")
                dst.execute(f"SELECT count(*) FROM {table}")
                count += dst.fetchone()[0]
                if name == "django_session":
                    continue
                dst.execute("SELECT pg_get_serial_sequence(%s, 'id')", [name])
                sequence = dst.fetchone()[0]
                if sequence:
                    src.execute("SELECT pg_get_serial_sequence(%s, 'id')", [name])
                    local_sequence = src.fetchone()[0]
                    src.execute("SELECT last_value, is_called FROM " + local_sequence)
                    last, called = src.fetchone()
                    dst.execute("SELECT setval(%s, %s, %s)", [sequence, last, called])
            dst.execute("SET CONSTRAINTS ALL IMMEDIATE")
            if rehearse:
                transaction.set_rollback(True, using="cloud")
            print(f"Verified {len(tables)} tables and {count} rows.")
    print("Rehearsal rolled back." if rehearse else "Cloud copy committed.")
