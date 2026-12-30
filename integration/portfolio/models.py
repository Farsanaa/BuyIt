from django.conf import settings
from django.db import models


class Work(models.Model):
    seller = models.ForeignKey('sellers.SellerProfile', related_name='works', on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    description = models.TextField(max_length=1500)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']
        indexes = [models.Index(fields=['seller','-id'])]

    def __str__(self):
        return self.name


class Photo(models.Model):
    work = models.ForeignKey(Work, related_name='photos', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='works/')

    class Meta:
        ordering = ['id']


class Interaction(models.Model):
    work = models.ForeignKey(Work, related_name='interactions', on_delete=models.CASCADE)
    author = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    kind = models.CharField(max_length=7,choices=[('like','Like'),('comment','Comment')])
    body = models.CharField(max_length=1000,blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['work','author'],condition=models.Q(kind='like'),
                                              name='one_like_per_work')]
        indexes = [models.Index(fields=['work','kind','-id'])]
