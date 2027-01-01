import uuid
from django.db import models
from django.core import signing


class Handoff(models.Model):
    order = models.OneToOneField('orders.Order',on_delete=models.PROTECT,related_name='handoff')
    payment = models.OneToOneField('payments.Payment',on_delete=models.PROTECT)
    nonce = models.UUIDField(default=uuid.uuid4,editable=False,unique=True)
    placed = models.DateTimeField(auto_now_add=True,db_index=True)
    collected = models.DateTimeField(null=True,blank=True)
    seller_user_id = models.BigIntegerField()
    buyer_id = models.BigIntegerField()

    def code(self):
        # The same handoff is shared by both servers, unlike their session keys.
        signer = signing.Signer(key=self.nonce.hex, salt='stockout.handoff.v2', fallback_keys=[])
        return 'STOCKOUT-V2:' + signer.signature(f'{self.order_id}:{self.buyer_id}:{self.seller_user_id}')

    def legacy_code(self):
        return signing.Signer(salt='stockout.handoff.v1').sign(
            f'STOCKOUT:{self.order_id}:{self.buyer_id}:{self.seller_user_id}:{self.nonce.hex}')
