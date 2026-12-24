
from datetime import date

from django.shortcuts import render, redirect
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError

from .models import (
    User,
    StudentDetails,
    TeacherDetails,
    StaffDetails,
)

from .forms import CommonRegistrationForm


# 1. Common Registration
def register(request):

    if request.method == "POST":
        form = CommonRegistrationForm(request.POST)

        if form.is_valid():

            user_type = form.cleaned_data["user_type"]

            request.session["registration_data"] = {
                "full_name": form.cleaned_data["full_name"],
                "contact": form.cleaned_data["contact"],
                "user_type": user_type,
            }

            if user_type == "student":
                return redirect("student_details")

            elif user_type == "teacher":
                return redirect("teacher_details")

            elif user_type == "staff":
                return redirect("staff_details")

    else:
        form = CommonRegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form}
    )


# 2. Student Details
def student_details(request):

    registration_data = request.session.get("registration_data")

    if not registration_data or registration_data.get("user_type") != "student":
        return redirect("register")

    if request.method == "POST":

        user_id = request.POST.get("user_id", "").strip()
        dob = request.POST.get("date_of_birth", "")

        if not user_id or not dob:
            return render(
                request,
                "accounts/student_details.html",
                {"error": "Please complete all fields."}
            )

        try:
            date_of_birth = date.fromisoformat(dob)
        except ValueError:
            return render(
                request,
                "accounts/student_details.html",
                {"error": "Please enter a valid date of birth."}
            )

        if User.objects.filter(user_id=user_id).exists():
            return render(
                request,
                "accounts/student_details.html",
                {"error": "This admission number is already registered."}
            )

        registration_data["user_id"] = user_id
        registration_data["date_of_birth"] = dob

        request.session["registration_data"] = registration_data

        return redirect("student_academic")

    return render(request, "accounts/student_details.html")


# 3. Student Academic Details
def student_academic(request):

    registration_data = request.session.get("registration_data")

    if (
        not registration_data
        or registration_data.get("user_type") != "student"
        or not registration_data.get("user_id")
    ):
        return redirect("register")

    if request.method == "POST":

        department = request.POST.get("department", "").strip()
        class_name = request.POST.get("class_name", "").strip()
        graduation_date = request.POST.get("expected_graduation_date", "")

        if not department or not class_name or not graduation_date:
            return render(
                request,
                "accounts/student_academic.html",
                {"error": "Please complete all fields."}
            )

        try:
            expected_date = date.fromisoformat(graduation_date)
        except ValueError:
            return render(
                request,
                "accounts/student_academic.html",
                {"error": "Please enter a valid graduation date."}
            )

        if expected_date <= date.today():
            return render(
                request,
                "accounts/student_academic.html",
                {"error": "Graduation date must be in the future."}
            )

        registration_data["department"] = department
        registration_data["class_name"] = class_name
        registration_data["expected_graduation_date"] = graduation_date

        request.session["registration_data"] = registration_data

        return redirect("password_setup")

    return render(request, "accounts/student_academic.html")


# 4. Teacher Details
def teacher_details(request):

    registration_data = request.session.get("registration_data")

    if not registration_data or registration_data.get("user_type") != "teacher":
        return redirect("register")

    if request.method == "POST":

        user_id = request.POST.get("user_id", "").strip()
        dob = request.POST.get("date_of_birth", "")
        department = request.POST.get("department", "").strip()

        if not user_id or not dob or not department:
            return render(
                request,
                "accounts/teacher_details.html",
                {"error": "Please complete all fields."}
            )

        try:
            date.fromisoformat(dob)
        except ValueError:
            return render(
                request,
                "accounts/teacher_details.html",
                {"error": "Please enter a valid date of birth."}
            )

        if User.objects.filter(user_id=user_id).exists():
            return render(
                request,
                "accounts/teacher_details.html",
                {"error": "This college ID is already registered."}
            )

        registration_data["user_id"] = user_id
        registration_data["date_of_birth"] = dob
        registration_data["department"] = department

        request.session["registration_data"] = registration_data

        return redirect("password_setup")

    return render(request, "accounts/teacher_details.html")


# 5. Staff Details
def staff_details(request):

    registration_data = request.session.get("registration_data")

    if not registration_data or registration_data.get("user_type") != "staff":
        return redirect("register")

    if request.method == "POST":

        user_id = request.POST.get("user_id", "").strip()
        dob = request.POST.get("date_of_birth", "")

        if not user_id or not dob:
            return render(
                request,
                "accounts/staff_details.html",
                {"error": "Please complete all fields."}
            )

        try:
            date.fromisoformat(dob)
        except ValueError:
            return render(
                request,
                "accounts/staff_details.html",
                {"error": "Please enter a valid date of birth."}
            )

        if User.objects.filter(user_id=user_id).exists():
            return render(
                request,
                "accounts/staff_details.html",
                {"error": "This staff ID is already registered."}
            )

        registration_data["user_id"] = user_id
        registration_data["date_of_birth"] = dob

        request.session["registration_data"] = registration_data

        return redirect("password_setup")

    return render(request, "accounts/staff_details.html")


# 6. Password Setup and Final Account Creation
def password_setup(request):

    registration_data = request.session.get("registration_data")

    if not registration_data:
        return redirect("register")

    user_type = registration_data.get("user_type")

    if user_type not in ["student", "teacher", "staff"]:
        return redirect("register")

    if not registration_data.get("user_id"):
        return redirect("register")

    if request.method == "POST":

        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not password or not confirm_password:
            return render(
                request,
                "accounts/password_setup.html",
                {"error": "Please enter and confirm your password."}
            )

        if password != confirm_password:
            return render(
                request,
                "accounts/password_setup.html",
                {"error": "Passwords do not match."}
            )

        try:
            validate_password(password)
        except ValidationError as error:
            return render(
                request,
                "accounts/password_setup.html",
                {"error": " ".join(error.messages)}
            )

        try:
            with transaction.atomic():

                user = User.objects.create_user(
                    user_id=registration_data["user_id"],
                    full_name=registration_data["full_name"],
                    contact=registration_data["contact"],
                    user_type=user_type,
                    password=password
                )

                if user_type == "student":

                    StudentDetails.objects.create(
                        user=user,
                        date_of_birth=registration_data["date_of_birth"],
                        department=registration_data["department"],
                        class_name=registration_data["class_name"],
                        expected_graduation_date=registration_data[
                            "expected_graduation_date"
                        ]
                    )

                elif user_type == "teacher":

                    TeacherDetails.objects.create(
                        user=user,
                        date_of_birth=registration_data["date_of_birth"],
                        department=registration_data["department"]
                    )

                elif user_type == "staff":

                    StaffDetails.objects.create(
                        user=user,
                        date_of_birth=registration_data["date_of_birth"]
                    )

            request.session.pop("registration_data", None)

            return render(
                request,
                "accounts/login.html",
                {"success": "Your account was created successfully!"}
            )

        except IntegrityError:
            return render(
                request,
                "accounts/password_setup.html",
                {"error": "This User ID or contact is already registered."}
            )

    return render(request, "accounts/password_setup.html")
