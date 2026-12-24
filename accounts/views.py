
from django.shortcuts import render
from .forms import CommonRegistrationForm


def register(request):
    if request.method == "POST":
        form = CommonRegistrationForm(request.POST)

        if form.is_valid():
            # Store first-page details temporarily in the session
            request.session["registration_data"] = {
                "full_name": form.cleaned_data["full_name"],
                "contact": form.cleaned_data["contact"],
                "user_type": form.cleaned_data["user_type"],
            }

            # Move to the correct details page
            user_type = form.cleaned_data["user_type"]

            if user_type == "student":
                return render(request, "accounts/student_details.html")

            elif user_type == "teacher":
                return render(request, "accounts/teacher_details.html")

            elif user_type == "staff":
                return render(request, "accounts/staff_details.html")

    else:
        form = CommonRegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form}
    )
