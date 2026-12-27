
from django import forms
from .models import Delivery


class DeliveryForm(forms.ModelForm):

    class Meta:
        model = Delivery

        fields = [
            'delivery_method',
            'phone',
            'address',
            'class_name',
            'year',
            'room_number',
        ]

        widgets = {
            'delivery_method': forms.Select(attrs={
                'class': 'form-select',
                'id': 'delivery-method'
            }),

            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter 10-digit phone number',
                'maxlength': '10'
            }),

            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter delivery address'
            }),

            'class_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: BCA'
            }),

            'year': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 3rd Year'
            }),

            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter room number'
            }),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()

        if not phone.isdigit() or len(phone) != 10:
            raise forms.ValidationError(
                'Enter a valid 10-digit phone number.'
            )

        if phone[0] not in '6789':
            raise forms.ValidationError(
                'Enter a valid Indian mobile number.'
            )

        return phone

    def clean(self):
        cleaned_data = super().clean()

        delivery_method = cleaned_data.get('delivery_method')
        address = cleaned_data.get('address')
        class_name = cleaned_data.get('class_name')
        year = cleaned_data.get('year')
        room_number = cleaned_data.get('room_number')

        if delivery_method == 'seller_delivery':

            if not address or not address.strip():
                self.add_error(
                    'address',
                    'Please enter your delivery address.'
                )

        elif delivery_method == 'college_pickup':

            if not class_name or not class_name.strip():
                self.add_error(
                    'class_name',
                    'Please enter your class.'
                )

            if not year or not year.strip():
                self.add_error(
                    'year',
                    'Please enter your year.'
                )

            if not room_number or not room_number.strip():
                self.add_error(
                    'room_number',
                    'Please enter your room number.'
                )

        return cleaned_data
