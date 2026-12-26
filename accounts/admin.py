
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm
from django import forms

from .models import (
    User,
    StudentDetails,
    TeacherDetails,
    StaffDetails,
)


# Custom User Creation Form
class CustomUserCreationForm(UserCreationForm):

    class Meta:
        model = User
        fields = (
            "user_id",
            "full_name",
            "contact",
            "user_type",
        )


# Custom User Admin
@admin.register(User)
class CustomUserAdmin(UserAdmin):

    model = User
    add_form = CustomUserCreationForm

    ordering = ("user_id",)

    list_display = (
        "user_id",
        "full_name",
        "contact",
        "user_type",
        "is_active",
        "is_staff",
    )

    search_fields = (
        "user_id",
        "full_name",
        "contact",
    )

    list_filter = (
        "user_type",
        "is_active",
        "is_staff",
    )

    fieldsets = (
        (None, {
            "fields": ("user_id", "password")
        }),

        ("Personal Information", {
            "fields": ("full_name", "contact", "user_type")
        }),

        ("Permissions", {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            )
        }),

        ("Important Dates", {
            "fields": ("last_login", "date_joined")
        }),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": (
                "user_id",
                "full_name",
                "contact",
                "user_type",
                "password1",
                "password2",
                "is_staff",
                "is_superuser",
            ),
        }),
    )

    filter_horizontal = (
        "groups",
        "user_permissions",
    )


# Student Details Admin
@admin.register(StudentDetails)
class StudentDetailsAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "date_of_birth",
        "department",
        "class_name",
        "expected_graduation_date",
    )

    search_fields = (
        "user__user_id",
        "user__full_name",
    )


# Teacher Details Admin
@admin.register(TeacherDetails)
class TeacherDetailsAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "date_of_birth",
        "department",
    )

    search_fields = (
        "user__user_id",
        "user__full_name",
        "department",
    )


# Staff Details Admin
@admin.register(StaffDetails)
class StaffDetailsAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "date_of_birth",
    )

    search_fields = (
        "user__user_id",
        "user__full_name",
    )
