
from django import forms
from .models import SellerProfile


class SellerProfileForm(forms.ModelForm):

    class Meta:
        model = SellerProfile

        fields = [
            "shop_name",
            "description",
            "phone",
        ]

        widgets = {
            "shop_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter your shop name"
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Describe your shop"
            }),

            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter 10-digit mobile number",
                "maxlength": "10"
            }),
        }

    def clean_shop_name(self):
        shop_name = self.cleaned_data.get("shop_name", "").strip()

        if not shop_name:
            raise forms.ValidationError(
                "Shop name is required."
            )

        return shop_name

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()

        if phone:
            if not phone.isdigit() or len(phone) != 10:
                raise forms.ValidationError(
                    "Enter a valid 10-digit mobile number."
                )

            if phone[0] not in "6789":
                raise forms.ValidationError(
                    "Enter a valid Indian mobile number."
                )

        return phone
