
from django import forms
from .models import (
    User,
    StudentDetails,
    TeacherDetails,
    StaffDetails,
)


class CommonRegistrationForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["full_name", "contact", "user_type"]

        widgets = {
            "full_name": forms.TextInput(attrs={
                "placeholder": "Enter your full name"
            }),
            "contact": forms.TextInput(attrs={
                "placeholder": "Enter email or phone number"
            }),
            "user_type": forms.Select(),
        }

    def clean_contact(self):
        contact = self.cleaned_data["contact"].strip()

        if User.objects.filter(contact__iexact=contact).exists():
            raise forms.ValidationError(
                "This email or phone number is already registered."
            )

        return contact


class StudentDetailsForm(forms.ModelForm):

    class Meta:
        model = StudentDetails
        fields = [
            "date_of_birth",
            "department",
            "class_name",
            "expected_graduation_date",
        ]

        widgets = {
            "date_of_birth": forms.DateInput(attrs={
                "type": "date"
            }),
            "expected_graduation_date": forms.DateInput(attrs={
                "type": "date"
            }),
        }


class TeacherDetailsForm(forms.ModelForm):

    class Meta:
        model = TeacherDetails
        fields = ["date_of_birth", "department"]

        widgets = {
            "date_of_birth": forms.DateInput(attrs={
                "type": "date"
            }),
        }


class StaffDetailsForm(forms.ModelForm):

    class Meta:
        model = StaffDetails
        fields = ["date_of_birth"]

        widgets = {
            "date_of_birth": forms.DateInput(attrs={
                "type": "date"
            }),
        }
