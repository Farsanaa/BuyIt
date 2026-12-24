
from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("student-details/", views.student_details, name="student_details"),
    path("student-academic/", views.student_academic, name="student_academic"),
    path("teacher-details/", views.teacher_details, name="teacher_details"),
    path("staff-details/", views.staff_details, name="staff_details"),
    path("password-setup/", views.password_setup, name="password_setup"),
]
