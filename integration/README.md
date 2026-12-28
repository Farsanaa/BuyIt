# Local BuyIt integration

From the fff directory run `python -B integration/run.py` and open http://127.0.0.1:8000/ . Stop the foreground server with Ctrl+C. Do not start the trial1 Node server. This is a loopback-only Django development server.

The launcher imports the outer BuyIt project, uses its existing .env and PostgreSQL settings, and checks account table access without migrations. Normal registrations and marketplace actions use that database. Sessions and new uploaded files are kept under integration/runtime. Existing uploads are served from BuyIt/media when absent locally. Keep runtime, demo and logs private.

Guests see trial1/public/index.html. Its /state request reads public listings from trial1/buyit.sqlite in immutable read-only mode. Its /signin.html navigation redirects to BuyIt's existing login and Sign Up flow. Regular login and signed-in visits to / open Campus Picks. Admin login opens the admin dashboard. Dashboard logout returns to Explore. Explore sample products and local cart are independent of BuyIt's catalog. No trial1 credentials or orders are transferred.

Campus Picks uses available BuyIt listings in newest-first order. Category shortcuts match product and category names, alongside active catalog categories. Saved item IDs live in the Django session until logout. Sell opens the existing seller application or shop management. Run `python -B integration/test_campus.py` for an isolated SQLite and Edge test with temporary listings.

For a separate local SQLite demo use `python -B integration/run.py --demo` with port 8000 free. Run `python -B integration/test_flow.py` for isolated form checks or `node integration/browser.cjs` for read-only Chrome navigation against a running server. Run `python -B integration/verify.py` from fff to compare source folders with the initial snapshot.

The admin dashboard counts one successful payment per non-cancelled order, including demo payments. It uses the earliest successful payment's update time because BuyIt has no separate payment completion date. The order monitor shows the latest payment attempt. Inventory alerts cover active listings with five units or fewer, including sold-out items.

Admins with seller editing access can pin the first shop in the homepage rotation. The selection is stored in `integration/runtime/spotlight` (or `integration/demo/spotlight` in demo mode). Automatic rotation resumes while a pinned shop is unavailable. Choose Automatic rotation and save to clear the pin.

In Products → Categories, use Add subcategory beside a main category or choose Parent category when editing a category. Category names and product assignments use BuyIt's existing catalog. Back up `integration/runtime/categories.sqlite3` alongside the catalog since it holds the parent links by category ID. Move or remove children before deleting a main category. All and Saved are storefront filters.

This machine uses Python 3.14 with Django and Pillow installed and local drivers in deps. For a clean installation use `python -m pip install --target integration/deps -r integration/requirements.txt` in a fresh environment.
