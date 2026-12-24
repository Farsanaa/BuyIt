
from django import forms
from .models import SellerProfile


class SellerProfileForm(forms.ModelForm):

    class Meta:
        model = SellerProfile
        fields = [
            'shop_name',
            'description',
            'phone',
        ]

        widgets = {
            'shop_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter your shop name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your shop'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact number'
            }),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')

        if phone and not phone.isdigit():
            raise forms.ValidationError(
                'Enter a valid phone number.'
            )

        return phone
