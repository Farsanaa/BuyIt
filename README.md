# Stockout

Run all commands in the directory containing manage.py. Use Python 3.12-3.14. The verified environment used Python 3.14. Web pages are served by Django. No Node server or frontend build is needed.

## Join the project

After the changes are published, clone the team repository or run `git pull --ff-only` from a clean checkout. Preserve local edits before pulling.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in Windows PowerShell (prefix it with `.\`), or `source .venv/bin/activate` on macOS/Linux.

```sh
python -m pip install -r requirements.txt
python -c "from pathlib import Path; p=Path('.env'); p.open('x').write(Path('.env.example').read_text())"
```

After every pull, activate the same environment and run these commands from the project root before starting Django. The interpreter path should point inside this project's .venv.

```sh
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
python -m pip check
python manage.py check
```

Skip the copy command if .env exists. Request values privately. Never commit the filled file. Environment variables override the root .env.

* Set DJANGO_SECRET_KEY to a long random secret. For a local key use `python -c "import secrets; print(secrets.token_urlsafe(64))"`. Use DJANGO_DEBUG=true for localhost development only.
* Use the existing PostgreSQL database. For BUYIT_DATABASE=postgres set DB_HOST, DB_NAME, DB_PORT, DB_USER and DB_PASSWORD (TLS required). Alternatively for BUYIT_DATABASE=supabase supply the encoded SUPABASE_DATABASE_URL, AWS_S3_ENDPOINT_URL of the same project and BUYIT_SCHEMA=public. Use direct or session connections on port 5432. Do not run transfer.py, seed commands or migrations against the shared database during installation.
* Set BUYIT_MEDIA_URL to the HTTPS public product-images bucket root, excluding products/. It can also be derived from the Supabase endpoint and bucket name or the pooler login. AWS credentials are unnecessary for public reads. The existing integration saves new uploads locally. For identical uploads on every machine, obtain the private media bundle separately and extract at the repository root before starting, or use the team's shared storage. Never commit user files.
* For smart search and listing generation set GEMINI_API_KEY and optionally GEMINI_MODEL. Without a key, manual listing and local search remain available. See integration/AI_FEATURES.md. Only configure Razorpay keys and webhook secret through the environment if using the gateway.

## Start one server

```sh
python manage.py check
python manage.py runserver
```

Open the exact **http://127.0.0.1:PORT/** link printed after "Starting development server at". The default command asks the operating system for a free port, so the link can change on restart. Each teammate opens their own local link. Local HTTP works even with DJANGO_DEBUG=false. If a browser forces HTTPS, allow HTTP for this loopback address only. For a fixed port, use `python manage.py runserver 8000` when 8000 is available. Stop with Ctrl+C. Restart after source changes. The equivalent `python -B integration/run.py` invokes the same CLI in the active interpreter. Run one at a time. The development server is for localhost only.

## Architecture

- manage.py and marketplace/settings.py initialise integration/bridge_settings.py and marketplace/base_settings.py. One Django URL tree starts in integration/bridge_urls.py and includes marketplace/urls.py.
- trial1/public is Explore. POST /state reads the eight existing public sample listings from trial1/explore-products.json. No private order or user data is in this fixture.
- Signed-in / renders integration/templates/campus/home.html. Integration templates take precedence over app fallbacks. integration/static/stockout contains the marketplace styles, JavaScript and vendored scanner with its licence. The old products home delegates to the same landing handler. Retained fallback templates and utilities have no separate server.
- accounts, products, sellers, orders and payments retain their existing models and migrations. integration/ai_features, handoff and portfolio are installed alongside them. The read-only category fallback in integration/catalog.py preserves the legacy grouping of rows with empty parent IDs. Explicit parent IDs take precedence.
- integration/runtime contains local media, optional spotlight selection and the existing ratings/reviews sidecar. Keep this persistent. PostgreSQL stores the core marketplace data, Django sessions and private messages. Every participating server must use the same PostgreSQL database and schema and run the updated messaging app. Existing local messages from other installations are not automatically imported. Never share a local mailbox or secret files through Git. Sign in again after updating from file sessions. Local ratings and uploads do not automatically synchronise between clones. Restore private snapshots only to empty locations.

## Isolated checks

```sh
python manage.py test products payments ai_features --noinput
python -B integration/test_flow.py
```

For the browser suite install a current Node LTS and run `npm ci --prefix trial1`, then `npx --prefix trial1 playwright install chromium`. Alternatively set BROWSER_CHANNEL=msedge to use installed Edge. The scanner is already bundled. Its dependency manifest and lock are in integration/scanner.

```sh
python -B integration/test_campus.py
```

Set HANDOFF_ONLY=1 or WORKS_ONLY=1 separately to run the QR or portfolio checks. Browser scripts use temporary databases and mocked AI. Tests should run in a development environment without production credentials. For a disposable local demo set BRIDGE_DEMO=1 in a separate shell and run `python manage.py migrate` only with that flag set, followed by `python manage.py runserver`. Close that shell when done. Normal startup never migrates or falls back to SQLite.
