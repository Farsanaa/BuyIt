from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class Message(models.Model):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='+')
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+')
    body = models.CharField(max_length=1500)
    sent = models.DateTimeField(default=timezone.now)
    seen = models.BooleanField(default=False)
    legacy_id = models.PositiveBigIntegerField(null=True, unique=True)

    class Meta:
        indexes = [
            models.Index(fields=['product', 'buyer', 'owner', 'id']),
            models.Index(fields=['recipient', 'seen', 'id']),
        ]
        constraints = [
            models.CheckConstraint(name='message_participants', condition=(
                ~Q(buyer=F('owner')) & (
                    Q(sender=F('buyer'), recipient=F('owner')) |
                    Q(sender=F('owner'), recipient=F('buyer'))
                )
            ))
        ]
