"""Resolve BuyIt uploads without moving files or changing product records."""
from pathlib import Path
from urllib.parse import quote, urlsplit

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils._os import safe_join


class ProductStorage(FileSystemStorage):
    """Serve shared product images directly and keep local uploads local."""

    def url(self, name):
        remote = public_photo(name)
        if remote and not self.exists(name):
            if not settings.BUYIT_MEDIA_DIR or local_root(name) != settings.BUYIT_MEDIA_DIR:
                return remote
        return super().url(name)


def local_root(name):
    roots = [settings.MEDIA_ROOT, settings.BASE_DIR / 'media']
    if name.startswith('products/') and settings.BUYIT_MEDIA_DIR:
        roots.append(settings.BUYIT_MEDIA_DIR)
    for root in roots:
        if Path(safe_join(root, name)).is_file():
            return root
    return None


def public_photo(name):
    base = settings.BUYIT_MEDIA_URL.rstrip('/')
    if not base or not name.startswith('products/'):
        return None
    source = urlsplit(base)
    if (source.scheme != 'https' or not source.hostname or source.username
            or source.password or source.query or source.fragment):
        return None
    if '\\' in name or any(part in ('', '.', '..') for part in name.split('/')):
        return None
    return base + '/' + quote(name)
