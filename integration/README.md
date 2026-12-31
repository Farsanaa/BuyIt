Use the [project setup](../README.md). The launcher delegates to the root manage.py.

## Shared marketplace images

For automatic uploads, use the same Supabase database and public image bucket on each Django server. In the private project .env set all five values from the project's storage configuration.

- AWS_S3_ENDPOINT_URL
- AWS_S3_REGION_NAME
- AWS_STORAGE_BUCKET_NAME (product-images)
- AWS_ACCESS_KEY_ID
- AWS_SECRET_ACCESS_KEY

Keep credentials on the server and out of Git. Restart Django after changing these values. Verify with:

    python manage.py shell -c "from django.conf import settings; print(settings.SHARED_MEDIA)"

True enables shared product, category, portfolio and shop photos. Only upload images intended for public display. Shop artwork may take up to 30 seconds to refresh on another server. The demo always uses local files. False means new files stay local, even when BUYIT_MEDIA_URL enables public product reads. Previous local files need a separate copy to the bucket under their original paths.
