"""Use BuyIt's categories for product assignments and local IDs for nesting."""
from contextlib import closing, contextmanager
import sqlite3

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from products.admin import CategoryAdmin
from products.models import Category


@contextmanager
def hierarchy():
    with closing(sqlite3.connect(settings.RUNTIME / 'categories.sqlite3')) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS links (child INTEGER PRIMARY KEY, parent INTEGER NOT NULL)')
        yield db


def parents():
    with hierarchy() as db:
        return dict(db.execute('SELECT child, parent FROM links'))


def seed_categories():
    """One-time import for a new integration installation."""
    from campus import GROUPS
    with hierarchy() as db, transaction.atomic():
        rows = {c.name.casefold(): c for c in Category.objects.all()}
        def ensure(name):
            if name.casefold() not in rows:
                rows[name.casefold()] = Category.objects.create(name=name)
            return rows[name.casefold()]
        for name, children in GROUPS.items():
            root = ensure(name)
            for child in children:
                db.execute('INSERT OR IGNORE INTO links VALUES (?, ?)', (ensure(child).pk, root.pk))


def category_tree(include_inactive=False):
    links = parents()
    rows = Category.objects.order_by('pk')
    if not include_inactive:
        rows = rows.filter(is_active=True)
    tree = {c.pk: (c, []) for c in rows if c.pk not in links}
    for c in rows:
        if links.get(c.pk) in tree:
            tree[links[c.pk]][1].append(c)
    return tree


def product_choices(request):
    """Translate verified category pairs to BuyIt's existing multiple-choice field."""
    tree = category_tree()
    valid = {str(key): {str(c.pk) for c in children} for key, (_, children) in tree.items()}
    roots = request.POST.getlist('main_category')
    children = request.POST.getlist('subcategory')
    pairs = list(zip(roots, children))
    data = request.POST.copy()
    if len(roots) != len(children) or not all(
        root in valid and (not child or child in valid[root]) for root, child in pairs
    ):
        data.setlist('categories', [])
    else:
        data.setlist('categories', list(dict.fromkeys(key for pair in pairs for key in pair if key)))
    request.POST = data


class CategoryForm(forms.ModelForm):
    parent = forms.ModelChoiceField(queryset=Category.objects.none(), required=False,
        label='Parent category', empty_label='Main category',
        help_text='Choose a main category to make this a subcategory.')

    class Meta:
        model = Category
        fields = ('name', 'parent', 'description', 'image', 'is_active')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        links = parents()
        pk = self.instance.pk
        field = self.fields['parent']
        field.queryset = Category.objects.exclude(pk__in=list(links)).exclude(pk=pk).order_by('name')
        if pk in links:
            self.initial['parent'] = links[pk]
        if pk in links.values():
            field.disabled = True
            field.help_text = 'Move this category’s subcategories first to change its parent.'

    def clean_name(self):
        name = self.cleaned_data['name']
        if name.casefold() in ('all', 'saved'):
            raise forms.ValidationError('This name is reserved for a storefront filter.')
        if Category.objects.exclude(pk=self.instance.pk).filter(name__iexact=name).exists():
            raise forms.ValidationError('A category with this name already exists.')
        return name


class CampusCategoryAdmin(CategoryAdmin):
    form = CategoryForm
    ordering = ('name',)
    fields = ('name', 'parent', 'is_active')

    def add_view(self, request, form_url='', extra_context=None):
        if '_popup' in request.GET or '_popup' in request.POST:
            return super().add_view(request, form_url, extra_context)
        if not self.has_add_permission(request):
            raise PermissionDenied
        return self.changelist_view(request, {'creating': True})

    @method_decorator(csrf_protect)
    def changelist_view(self, request, extra_context=None):
        if '_popup' in request.GET:
            return super().changelist_view(request, extra_context)
        can_add = self.has_add_permission(request)
        can_view = self.has_view_or_change_permission(request)
        if not (can_view or can_add):
            raise PermissionDenied
        context = dict(extra_context or {})
        target = request.GET.get('parent', '')
        if request.method == 'POST':
            if not can_add:
                raise PermissionDenied
            target = request.POST.get('parent', '')
            form = CategoryForm({'name': request.POST.get('name', ''), 'parent': target, 'is_active': True})
            if form.is_valid():
                with transaction.atomic():
                    obj = form.save(commit=False)
                    self.save_model(request, obj, form, False)
                    self.log_addition(request, obj, self.construct_change_message(request, form, [], True))
                self.message_user(request, f'Added {obj.name}.', messages.SUCCESS)
                return redirect('admin:products_category_changelist')
            context.update(creating=True, typed=form.data['name'], errors=form.errors)
        tree = category_tree(include_inactive=True) if can_view else {}
        context.update(self.admin_site.each_context(request), opts=self.opts, title='Categories',
                       category_groups=list(tree.values()), can_add=can_add, target=target,
                       target_id=int(target) if target.isdecimal() and len(target)<=18 else None)
        return TemplateResponse(request, 'admin/category_groups.html', context)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        parent = form.cleaned_data['parent']
        def update():
            with hierarchy() as db:
                db.execute('DELETE FROM links WHERE child=?', (obj.pk,))
                if parent:
                    db.execute('INSERT INTO links VALUES (?, ?)', (obj.pk, parent.pk))
        transaction.on_commit(update)

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (
            obj is None or obj.pk not in parents().values())

    def delete_queryset(self, request, queryset):
        keys = list(queryset.values_list('pk', flat=True))
        super().delete_queryset(request, queryset)
        self.unlink(keys)

    def delete_model(self, request, obj):
        key = obj.pk
        super().delete_model(request, obj)
        self.unlink([key])

    def unlink(self, keys):
        def remove():
            with hierarchy() as db:
                db.executemany('DELETE FROM links WHERE child=?', [(key,) for key in keys])
        transaction.on_commit(remove)
