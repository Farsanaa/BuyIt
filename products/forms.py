
from django import forms
from .models import Product


class ProductForm(forms.ModelForm):

    def clean(self):
        data = super().clean()
        photos = self.files.getlist("images") if hasattr(self.files, "getlist") else []
        field = forms.ImageField()
        data["images"] = [field.clean(photo) for photo in photos]
        return data

    class Meta:
        model = Product

        fields = [
            'name',
            'categories',
            'description',
            'price',
            'stock',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter product name'
            }),

            'categories': forms.SelectMultiple(attrs={
                'class': 'form-select'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your product'
            }),

            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter price',
                'min': '0.01',
                'step': '0.01'
            }),

            'stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter available quantity',
                'min': '0'
            }),
        }

    def clean_price(self):
        price = self.cleaned_data.get('price')

        if price <= 0:
            raise forms.ValidationError(
                "Product price must be greater than zero."
            )

        return price

    def clean_stock(self):
        stock = self.cleaned_data.get('stock')

        if stock < 0:
            raise forms.ValidationError(
                "Stock cannot be negative."
            )

        return stock
