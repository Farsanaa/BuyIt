
from django import forms
from .models import Payment


class PaymentForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["payment_method"].choices = [
            pair for pair in Payment.PAYMENT_METHODS if pair[0] in ("upi", "card", "netbanking")
        ]

    class Meta:
        model = Payment
        fields = ['payment_method']

        widgets = {
            'payment_method': forms.Select(attrs={
                'class': 'form-select'
            }),
        }
