
from django.urls import path
from . import views

urlpatterns = [

    # Registration URLs
    path("register/", views.register, name="register"),
    path("student-details/", views.student_details, name="student_details"),
    path("student-academic/", views.student_academic, name="student_academic"),
    path("teacher-details/", views.teacher_details, name="teacher_details"),
    path("staff-details/", views.staff_details, name="staff_details"),
    path("password-setup/", views.password_setup, name="password_setup"),

    # Login and Logout URLs
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),

    # Dashboard and Profile URLs
    path("dashboard/", views.user_dashboard, name="user_dashboard"),
    path("profile/", views.profile, name="profile"),
    path("edit-profile/", views.edit_profile, name="edit_profile"),
    path("change-password/", views.change_password, name="change_password"),

]
