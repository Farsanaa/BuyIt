# Product discovery

See the root README for setup and tests.

- GEMINI_MODEL defaults to gemini-3.1-flash-lite. See [model capabilities](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite) and [free tier and pricing](https://ai.google.dev/gemini-api/docs/pricing). No billing settings were changed. Account quotas and billing depend on the Google project. Use a free-tier project if charges must be excluded.
- Django caches successful interpretations for 10 minutes per user. Uncached calls are limited to four drafts and twelve searches per user per minute. Regenerate bypasses the cache and counts against the limit. The SDK allows 20 seconds for text and 60 seconds for photos, with a single attempt. The browser allows 75 seconds for photo uploads. The local Django cache is per process. Use a shared cache with atomic increments for a multi-worker deployment.
- The Supabase migration ai_features.0001_initial adds ProductTags, Activity and Preference with indexed relationships, activity timestamps and a user/time index. PostgreSQL row-level security is enabled on all three tables. Django uses their creator role. No existing product, order or payment fields were changed.

## Files inside integration

```text
ai_features/
  __init__.py
  service.py                 Gemini client, schemas, rate limits and cache
  listing.py                 existing product form extension, photos, tags, price estimates
  search.py                  intent, local price checks and Django ORM ranking
  recommendations.py         history, preferences and ranking
  models.py
  migrations/__init__.py
  migrations/0001_initial.py
  tests.py
bridge_settings.py           app and server-only provider configuration
bridge_urls.py               routing and view/cart tracking
campus.py                    saved products and homepage integration
templates/campus/
  base.html                  inline search and CSS
  form.html                  photo and generation controls
  home.html                  picks and preferences
  welcome.html               corrected two broken arrow characters
templates/products/product_list.html
static/stockout/
  campus.js                  local search previews and submit behaviour
  listing.js                 draft controls and confirmation
  discovery.css              responsive controls and states
requirements.txt
.gitignore
.env                         local configuration only
test_ai.py                   isolated Django test runner
test_campus.py               disposable fixtures and mock provider
check-campus.cjs             Edge checks for search and editable drafts
AI_FEATURES.md
```

## Manual checks

1. Sign in as an active seller and visit /add/. Choose a product-only JPG, PNG or WebP up to 5 MB and 16 megapixels. Click Generate with AI. Only the first photo is resized and re-encoded without original metadata for Google. Avoid faces, addresses or personal details in images. Test cancelling and accepting replacement with an existing name. Check the category, description and tags. Use Regenerate, edit the draft and manually enter price and stock. Nothing is published until Publish product. Edit the listing to check tags and subcategories persisted.
2. The estimated INR range uses up to 80 recent available listings matching the category and product terms. It needs at least four listings across two sellers and trims outer quartiles. A wide spread or too little evidence produces an insufficient-data message. Check the facts yourself before publishing.
3. Open Search. Type “Find handmade birthday gifts under ₹300” and press Enter or click the sparkle. Check the interpreted filters and that prices are strictly below ₹300. Change category, subcategory and sort. Try a low budget to see the empty state. Typing uses local preview only. Submitted queries and active category names may go to Google. Common contact and identifier patterns stay local, but automatic detection is imperfect. Leave personal information out of searches.
4. Sign in as a new buyer and check Picked for you. Without matching interests, the homepage shows up to 12 random available products from other active shops. Refresh to request a new mix. View, save or add products to the cart, then return home to check that related products appear. The homepage offers Enable personalisation only for accounts that previously disabled it.
5. With no configured key, generation displays a manual-entry message and search uses local terms and price rules. Recommendations work independently.
