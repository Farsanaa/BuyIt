
from django import forms
from .models import Delivery


class DeliveryForm(forms.ModelForm):

    class Meta:
        model = Delivery
        fields = [
            'delivery_method',
            'phone',
            'address',
            'pickup_location',
        ]

        widgets = {
            'delivery_method': forms.Select(attrs={
                'class': 'form-select'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact number'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter delivery address'
            }),
            'pickup_location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter college pickup location'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        delivery_method = cleaned_data.get('delivery_method')
        address = cleaned_data.get('address')
        pickup_location = cleaned_data.get('pickup_location')

        if delivery_method == 'seller_delivery' and not address:
            self.add_error(
                'address',
                'Please enter your delivery address.'
            )

        if delivery_method == 'college_pickup' and not pickup_location:
            self.add_error(
                'pickup_location',
                'Please enter the college pickup location.'
            )

        return cleaned_data
