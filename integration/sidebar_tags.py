from django import template
from django.conf import settings
from product_media import local_root, public_photo
from django.contrib import admin
from dashboard import SECTIONS, LABELS
from catalog import category_tree

register = template.Library()


@register.filter
def visible_photos(photos):
    if settings.SHARED_MEDIA:
        return [photo for photo in photos if photo.image]
    local, remote = [], []
    for photo in photos:
        if not photo.image:
            continue
        if local_root(photo.image.name):
            local.append(photo)
        elif public_photo(photo.image.name):
            remote.append(photo)
    return local + remote


@register.filter
def cover_photo(photos):
    return next(iter(visible_photos(photos)), None)


@register.simple_tag
def catalog_groups():
    return list(category_tree().values())


@register.inclusion_tag('campus/category_picker.html')
def category_picker(field):
    tree = category_tree()
    selected = {str(value) for value in (field.value() or [])}
    pairs = []
    options = {}
    for key, (category, children) in tree.items():
        options[key] = [[child.pk, child.name] for child in children]
        chosen = [c.pk for c in children if str(c.pk) in selected]
        if chosen:
            pairs.extend((key, child) for child in chosen)
        elif str(key) in selected:
            pairs.append((key, None))
    return {'groups': list(tree.values()), 'pairs': pairs or [(None,None)],
            'options': options, 'errors': field.errors}


@register.filter
def bag_total(groups):
    return sum(group['total'] for group in groups)


@register.filter
def line_total(item):
    return item.product.price * item.quantity


@register.simple_tag(takes_context=True)
def sidebar_sections(context):
    request = context['request']
    apps = context.get('groups') or context.get('available_apps')
    if apps is None:
        apps = admin.site.get_app_list(request)
    by_key = {app['app_label']: app for app in apps}
    links = []
    for key, (label, names) in SECTIONS.items():
        if key not in by_key:
            continue
        app = by_key[key]
        pages = []
        keys = names.split()
        for item in sorted(app['models'], key=lambda m: keys.index(m['object_name']) if m['object_name'] in keys else len(keys)):
            url = item['admin_url']
            pages.append({
                'name': LABELS.get(item['object_name'], item['name']),
                'url': url, 'add': item['add_url'],
                'singular': item['model']._meta.verbose_name,
                'current': url and request.path.startswith(url),
            })
        links.append((key, label, pages, request.path.startswith(app['app_url'])))
    return links
