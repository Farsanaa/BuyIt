
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.forms import PasswordChangeForm
import re

from .models import (
    User,
    StudentDetails,
    TeacherDetails,
    StaffDetails,
)


# 1. Common Registration Form
class CommonRegistrationForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["full_name", "contact", "user_type"]

        widgets = {
            "full_name": forms.TextInput(attrs={
                "placeholder": "Enter your full name"
            }),
            "contact": forms.TextInput(attrs={
                "placeholder": "Enter email or 10-digit mobile number"
            }),
            "user_type": forms.Select(),
        }

    def clean_full_name(self):
        full_name = self.cleaned_data["full_name"].strip()

        if not full_name:
            raise ValidationError("Full name is required.")

        return full_name

    def clean_contact(self):
        contact = self.cleaned_data["contact"].strip()

        try:
            contact = forms.EmailField().clean(contact)
        except ValidationError:
            if not re.fullmatch(r"[6-9]\d{9}", contact):
                raise ValidationError(
                    "Enter a valid email or Indian mobile number."
                )

        if User.objects.filter(contact__iexact=contact).exists():
            raise ValidationError(
                "This email or phone number is already registered."
            )

        return contact

    def clean_user_type(self):
        user_type = self.cleaned_data["user_type"]

        if user_type not in ["student", "teacher", "staff"]:
            raise ValidationError("Invalid user category.")

        return user_type


# 2. Student Details Form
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

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]

        if dob >= timezone.localdate():
            raise ValidationError(
                "Date of birth must be in the past."
            )

        return dob

    def clean_expected_graduation_date(self):
        graduation_date = self.cleaned_data[
            "expected_graduation_date"
        ]

        if graduation_date < timezone.localdate():
            raise ValidationError(
                "Expected graduation date cannot be in the past."
            )

        return graduation_date


# 3. Teacher Details Form
class TeacherDetailsForm(forms.ModelForm):

    class Meta:
        model = TeacherDetails
        fields = ["date_of_birth", "department"]

        widgets = {
            "date_of_birth": forms.DateInput(attrs={
                "type": "date"
            }),
        }

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]

        if dob >= timezone.localdate():
            raise ValidationError(
                "Date of birth must be in the past."
            )

        return dob


# 4. Staff Details Form
class StaffDetailsForm(forms.ModelForm):

    class Meta:
        model = StaffDetails
        fields = ["date_of_birth"]

        widgets = {
            "date_of_birth": forms.DateInput(attrs={
                "type": "date"
            }),
        }

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]

        if dob >= timezone.localdate():
            raise ValidationError(
                "Date of birth must be in the past."
            )

        return dob


# 5. Edit Profile Form
class EditProfileForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["full_name", "contact"]

        widgets = {
            "full_name": forms.TextInput(attrs={
                "placeholder": "Enter your full name"
            }),
            "contact": forms.TextInput(attrs={
                "placeholder": "Enter email or 10-digit mobile number"
            }),
        }

    def __init__(self, *args, **kwargs):
        self.user_instance = kwargs.get("instance")
        super().__init__(*args, **kwargs)

    def clean_full_name(self):
        full_name = self.cleaned_data["full_name"].strip()

        if not full_name:
            raise ValidationError("Full name is required.")

        return full_name

    def clean_contact(self):
        contact = self.cleaned_data["contact"].strip()

        try:
            contact = forms.EmailField().clean(contact)
        except ValidationError:
            if not re.fullmatch(r"[6-9]\d{9}", contact):
                raise ValidationError(
                    "Enter a valid email or Indian mobile number."
                )

        duplicate_contact = User.objects.filter(
            contact__iexact=contact
        ).exclude(
            pk=self.user_instance.pk
        ).exists()

        if duplicate_contact:
            raise ValidationError(
                "This email or phone number is already registered."
            )

        return contact


# 6. Change Password Form
class UserChangePasswordForm(PasswordChangeForm):

    old_password = forms.CharField(
        label="Current Password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Enter your current password",
            "autocomplete": "current-password",
        })
    )

    new_password1 = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Enter your new password",
            "autocomplete": "new-password",
        })
    )

    new_password2 = forms.CharField(
        label="Confirm New Password",
        widget=forms.PasswordInput(attrs={
            "placeholder": "Confirm your new password",
            "autocomplete": "new-password",
        })
    )
