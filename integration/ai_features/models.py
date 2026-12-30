from django.conf import settings
from django.db import models


class ProductTags(models.Model):
    product = models.OneToOneField('products.Product', on_delete=models.CASCADE, related_name='search_tags')
    terms = models.CharField(max_length=500)


class Activity(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    kind = models.CharField(max_length=8, choices=[('view','View'), ('cart','Cart'), ('save','Save')])
    occurred = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=['user', '-occurred'])]


class Preference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    enabled = models.BooleanField(default=True)
    since = models.DateTimeField(null=True)
