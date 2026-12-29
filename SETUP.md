# BuyIt setup

Run commands in BuyIt with the project virtual environment activated. Install dependencies with `python -m pip install -r requirements.txt`. Keep the existing .env private. For a new installation use .env.example as a template and generate a fresh DJANGO_SECRET_KEY.

## Local application

Run `python integration/run.py --check` to check the selected database and `python integration/run.py` to serve the marketplace on http://127.0.0.1:8000/. Restart after changing .env. Use DJANGO_DEBUG=true only on the local development machine.

The guest Explore page uses trial1/public_products.sqlite. Signed-in users see the PostgreSQL catalog. To publish a real product, sign in, choose Sell, create a shop, and enter the listing details. Existing bucket files alone do not identify a shop, price, stock or owner. Confirm ownership before linking a storage key to a ProductImage.

The isolated demo uses `python integration/run.py --demo`. Its SQLite database, uploads and simulated payments are separate from the regular marketplace.

## Shared team project

This installation uses BUYIT_DATABASE=supabase and BUYIT_SCHEMA=public to connect to the existing team tables. SUPABASE_DATABASE_URL holds the session pooler URI. The DB_* fields are reserved for the local copy and tests. Do not use transfer.py on this team project. Coordinate migrations with your teammates and keep credentials outside Git. Local mode is an independent snapshot and does not synchronize changes.

## Copy local PostgreSQL to a new Supabase project only

1. Keep BUYIT_DATABASE=local. Preserve the DB_* fields. Stop the local web server and other database writers before copying. Keep them stopped until the switch is verified. Back up PostgreSQL with pg_dump and keep the backup private.
2. In the [Supabase dashboard](https://supabase.com/dashboard), open the project used by Storage. Choose Connect, URI, Session pooler on port 5432. Set SUPABASE_DATABASE_URL in .env to the complete URI with the encoded database password. A direct connection on port 5432 also works when the network supports it. See [connection options](https://supabase.com/docs/guides/database/connecting-to-postgres).
3. Run `python manage.py migrate --plan` and review pending changes. Apply local migrations with `python manage.py migrate`. Run `python transfer.py` to rehearse in a temporary local schema. It compares each application table and rolls the rehearsal back.
4. Run `python transfer.py --copy` once. It creates a private buyit schema, applies migrations there, copies local application data and sequence states, and checks every copied row before commit. It refuses an existing buyit schema. It does not merge any preexisting hosted catalog. Keep buyit outside the Supabase Data API exposed schemas.
5. Only after the verified commit, set BUYIT_DATABASE=supabase in .env. Run `python integration/run.py --check` and `python manage.py migrate --plan`. Verify accounts, category counts, products and uploads before allowing writes. If verification fails before new writes, return to BUYIT_DATABASE=local. After cloud writes begin, reconcile them before switching back.

Storage uses the AWS_* fields in .env. Configure the S3 endpoint and keys for this project and a public bucket for product images only. Never place private documents in that bucket.

## Razorpay

Use [Razorpay test mode](https://dashboard.razorpay.com/) and open Account & Settings → API Keys. Put the test key ID and secret in RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET. Use automatic capture. For reliable payment reconciliation, register the public HTTPS endpoint /payments/razorpay/webhook/ for payment.captured with a separate secret matching RAZORPAY_WEBHOOK_SECRET. A remote webhook cannot reach localhost.

Test a successful checkout, interrupted browser return, and duplicate notifications before enabling live keys. A captured order with unavailable stock requires manual review and fulfillment or refund. Review interrupted pending orders with the gateway before cancellation. No automatic refunds are issued.

For deployment set DJANGO_DEBUG=false, set DJANGO_ALLOWED_HOSTS to your domain, serve over HTTPS, and configure static file hosting. Review `python manage.py check --deploy` before enabling HSTS for subdomains or preload.
