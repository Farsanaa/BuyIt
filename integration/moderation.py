"""Integration-only controls for the existing BuyIt admin registrations."""
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.utils.html import format_html_join

from accounts.admin import CustomUserAdmin
from accounts.models import User
from products.admin import ProductAdmin
from products.models import Category, Product
from catalog import CampusCategoryAdmin

LOW_STOCK = 5


def stock_alerts(queryset):
    return queryset.filter(is_active=True, stock__lte=LOW_STOCK).exclude(status='inactive')


class InventoryFilter(admin.SimpleListFilter):
    title = 'Inventory'
    parameter_name = 'inventory'

    def lookups(self, request, model_admin):
        return [('alerts', f'{LOW_STOCK} or fewer'), ('empty', 'Out of stock')]

    def queryset(self, request, queryset):
        if self.value() == 'alerts':
            return stock_alerts(queryset)
        if self.value() == 'empty':
            return stock_alerts(queryset).filter(stock=0)
        return queryset


class RecordControls:
    def route(self, suffix):
        return f'{self.opts.app_label}_{self.opts.model_name}_{suffix}'

    def get_urls(self):
        return [
            path('<int:pk>/availability/', self.admin_site.admin_view(self.availability),
                 name=self.route('availability')),
            *super().get_urls(),
        ]

    def editable_target(self, request, obj):
        if obj is None or self.model is not User:
            return True
        return obj.pk != request.user.pk and not obj.is_superuser and (
            request.user.is_superuser or not obj.is_staff)

    def has_delete_permission(self, request, obj=None):
        return self.editable_target(request, obj) and super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if self.model is User:
            # User deletions require individual target checks and confirmation.
            actions.pop('delete_selected', None)
        return actions

    def get_list_display(self, request):
        fields = super().get_list_display(request)
        if not (self.has_change_permission(request) or self.has_delete_permission(request)):
            return fields

        @admin.display(description='Manage')
        def controls(obj):
            links = []
            if self.editable_target(request, obj) and self.has_change_permission(request, obj):
                links.append(('availability', self.off if obj.is_active else self.on))
            if self.has_delete_permission(request, obj):
                links.append(('delete', 'Delete'))
            return format_html_join(' ', '<a class="record-link {}" href="{}">{}</a>',
                                    ((kind, reverse('admin:' + self.route(kind), args=[obj.pk]), label)
                                     for kind, label in links)) if links else '—'

        return (*fields, controls)

    @transaction.atomic
    def availability(self, request, pk):
        if request.method not in ('GET', 'POST'):
            return HttpResponseNotAllowed(['GET', 'POST'])
        records = self.get_queryset(request)
        if request.method == 'POST':
            records = records.select_for_update()
        obj = get_object_or_404(records, pk=pk)
        if not self.editable_target(request, obj) or not self.has_change_permission(request, obj):
            raise PermissionDenied
        action = self.off if obj.is_active else self.on
        target = reverse('admin:' + self.route('changelist'))
        if request.method == 'POST':
            if request.POST.get('action') != action:
                self.message_user(request, 'The status changed. Review it again.', messages.WARNING)
                return redirect(target)
            obj.is_active = not obj.is_active
            obj.save(update_fields=['is_active'])
            self.log_change(request, obj, f'{action} via the admin list.')
            self.message_user(request, f'Updated {obj}.', messages.SUCCESS)
            return redirect(target)
        return render(request, 'admin/availability.html', {
            **self.admin_site.each_context(request), 'opts': self.opts, 'record': obj,
            'action': action, 'back': target, 'title': f'{action} {self.opts.verbose_name}',
            'explanation': self.disable_note if obj.is_active else self.enable_note,
        })


class CampusUserAdmin(RecordControls, CustomUserAdmin):
    off, on = 'Deactivate', 'Reactivate'
    disable_note = 'This account will lose access. Its profile, listings and orders will stay on file. Unlist products separately if needed.'
    enable_note = 'Restore account access subject to the existing campus eligibility checks.'


class CampusProductAdmin(RecordControls, ProductAdmin):
    list_filter = (InventoryFilter, *ProductAdmin.list_filter)
    off, on = 'Unlist', 'Relist'
    disable_note = 'Hide this listing from the marketplace. Existing orders and product data will be kept.'
    enable_note = 'Restore the listing subject to its existing stock and availability status.'


def register_controls():
    for model, model_admin in [(User, CampusUserAdmin), (Product, CampusProductAdmin),
                               (Category, CampusCategoryAdmin)]:
        admin.site.unregister(model)
        admin.site.register(model, model_admin)
