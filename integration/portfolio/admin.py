from django.contrib import admin
from django.utils.html import format_html, format_html_join
from .models import Work


@admin.register(Work)
class WorkAdmin(admin.ModelAdmin):
    list_display = ('name','seller','thumbnail','created')
    search_fields = ('name','seller__shop_name','description')
    fields = readonly_fields = ('seller','name','description','created','gallery','comments')
    list_select_related = ('seller',)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('photos')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def thumbnail(self, obj):
        photo = next(iter(obj.photos.all()), None)
        if photo:
            return format_html('<img src="{}" width="56" height="56" style="object-fit:cover;border-radius:9px" alt="">',photo.image.url)

    def gallery(self, obj):
        return format_html_join(' ', '<a href="{}"><img width="180" style="max-width:100%" src="{}" alt="Work photo"></a>',
                                ((p.image.url,p.image.url) for p in obj.photos.all()))

    def comments(self, obj):
        return format_html_join('', '<p><b>{}</b> {}</p>', ((c.author.full_name,c.body) for c in
            obj.interactions.filter(kind='comment').select_related('author').order_by('-pk')))
