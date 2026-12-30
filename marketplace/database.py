"""Select the local source explicitly until the cloud copy has been verified."""
import os
from urllib.parse import urlsplit

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from django.db.backends.signals import connection_created


def database_config(target=None):
    target = target or os.getenv("BUYIT_DATABASE", "postgres")
    if target == "postgres":
        values = {key: os.getenv("DB_" + key) for key in ("NAME","USER","PASSWORD","HOST")}
        if not all(values.values()):
            raise ImproperlyConfigured("Complete DB_* in the root .env before starting Stockout.")
        return {"ENGINE":"django.db.backends.postgresql", **values,
                "PORT":os.getenv("DB_PORT","5432"), "OPTIONS":{"sslmode":"require","connect_timeout":6}}
    if target == "local":
        if os.getenv("DB_HOST") not in ("localhost", "127.0.0.1", "::1"):
            raise ImproperlyConfigured("Local mode requires a loopback DB_HOST. Use supabase mode for hosted databases.")
        return {
            "ENGINE": "django.db.backends.postgresql",
            **{key: os.getenv("DB_" + key) for key in ("NAME", "USER", "PASSWORD", "HOST")},
            "PORT": os.getenv("DB_PORT", "5432"),
            "OPTIONS": {"sslmode": "prefer", "connect_timeout": 6},
        }
    if target != "supabase":
        raise ImproperlyConfigured("BUYIT_DATABASE must be local or supabase.")
    uri = os.getenv("SUPABASE_DATABASE_URL", "")
    if not uri.startswith(("postgresql://", "postgres://")) or "[YOUR-PASSWORD]" in uri:
        raise ImproperlyConfigured("Fill in SUPABASE_DATABASE_URL including the encoded password.")
    endpoint = urlsplit(os.getenv("AWS_S3_ENDPOINT_URL", ""))
    project = (endpoint.hostname or "").split(".")[0]
    try:
        db = dj_database_url.parse(uri)
        host = db["HOST"]
        same_project = host == f"db.{project}.supabase.co" or (
            host.endswith(".pooler.supabase.com") and db["USER"].endswith("." + project)
        )
        if (not same_project or not project or not db["PASSWORD"]
                or str(db["PORT"]) != "5432" or db["NAME"] != "postgres"
                or db["ENGINE"] != "django.db.backends.postgresql"):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ImproperlyConfigured(
            "Set SUPABASE_DATABASE_URL to this storage project's direct or session URI on port 5432."
        ) from None
    db["OPTIONS"] = {"sslmode": "require", "connect_timeout": 10}
    return db


def select_application_schema(sender, connection, **kwargs):
    if connection.vendor == "postgresql" and (
        connection.alias == "cloud" or
        (connection.alias == "default" and os.getenv("BUYIT_DATABASE") == "supabase")
    ):
        schema = "buyit" if connection.alias == "cloud" else os.getenv("BUYIT_SCHEMA", "buyit")
        if schema not in ("buyit", "public"):
            raise ImproperlyConfigured("Invalid application schema.")
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO " + connection.ops.quote_name(schema))
            if connection.alias == "default":
                cursor.execute("SELECT current_schema()")
                if cursor.fetchone()[0] != schema:
                    raise ImproperlyConfigured("Missing application schema. Verify BUYIT_SCHEMA.")


connection_created.connect(select_application_schema)
