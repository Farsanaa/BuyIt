
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required

from .models import SellerProfile
from .forms import SellerProfileForm

from accounts.utils import is_user_eligible
from accounts.models import StudentDetails


# Check whether the logged-in user is eligible to manage a shop.
def check_seller_eligibility(request):

    user = request.user

    if is_user_eligible(user):
        return True

    # Deactivate a student if their graduation date has passed.
    if user.user_type == "student":
        try:
            graduation_date = user.student_details.expected_graduation_date

            from django.utils import timezone

            if graduation_date < timezone.localdate():
                user.is_active = False
                user.save(update_fields=["is_active"])

        except StudentDetails.DoesNotExist:
            pass

    logout(request)

    messages.error(
        request,
        "Your account is no longer eligible to manage a seller account."
    )

    return False


# 1. Become a Seller
@login_required
def become_seller(request):

    if not check_seller_eligibility(request):
        return redirect("login")

    existing_profile = SellerProfile.objects.filter(
        user=request.user
    ).first()

    if existing_profile:
        messages.info(
            request,
            "You already have a seller profile."
        )
        return redirect("sellers:my_products")

    if request.method == "POST":

        form = SellerProfileForm(request.POST)

        if form.is_valid():

            seller = form.save(commit=False)
            seller.user = request.user
            seller.save()

            messages.success(
                request,
                "Your seller profile has been created successfully!"
            )

            return redirect("sellers:my_products")

    else:
        form = SellerProfileForm()

    return render(
        request,
        "sellers/become_seller.html",
        {"form": form}
    )


# 2. Public Seller Profile
def seller_profile(request, pk):

    seller = get_object_or_404(
        SellerProfile,
        pk=pk,
        is_active=True
    )

    return render(
        request,
        "sellers/seller_profile.html",
        {"seller": seller}
    )


# 3. My Products
@login_required
def my_products(request):

    if not check_seller_eligibility(request):
        return redirect("login")

    seller = SellerProfile.objects.filter(
        user=request.user,
        is_active=True
    ).first()

    if not seller:
        messages.info(
            request,
            "Please create an active seller profile first."
        )
        return redirect("sellers:become_seller")

    products = seller.products.filter(
        is_active=True
    ).order_by("-created_at")

    return render(
        request,
        "sellers/my_products.html",
        {
            "seller": seller,
            "products": products,
        }
    )


# 4. Edit Seller Profile
@login_required
def edit_seller_profile(request):

    if not check_seller_eligibility(request):
        return redirect("login")

    seller = get_object_or_404(
        SellerProfile,
        user=request.user,
        is_active=True
    )

    if request.method == "POST":

        form = SellerProfileForm(
            request.POST,
            instance=seller
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Seller profile updated successfully!"
            )

            return redirect(
                "sellers:seller_profile",
                pk=seller.pk
            )

    else:
        form = SellerProfileForm(instance=seller)

    return render(
        request,
        "sellers/edit_seller_profile.html",
        {
            "form": form,
            "seller": seller,
        }
    )
