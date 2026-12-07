from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.shortcuts import redirect, render

from customers.models import Customer, SavedAddress
from .forms import SignUpForm
from .roles import role_home_url


def _get_role_redirect_url(user):
    return role_home_url(user)


class RoleLoginView(LoginView):
    template_name = "accounts/login.html"

    def get_success_url(self):
        return self.get_redirect_url() or role_home_url(self.request.user)


def home_redirect(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return redirect(role_home_url(request.user))


def signup_view(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                if user.role == "CUSTOMER":
                    customer = Customer.objects.create(
                        user=user, phone=form.cleaned_data["phone"].strip()
                    )
                    SavedAddress.objects.create(
                        customer=customer,
                        label="Home",
                        street_address=form.cleaned_data["street_address"],
                        zone=form.cleaned_data["zone"],
                        is_default=True,
                    )
            login(request, user)
            messages.success(request, f"Welcome to FreshRoute, {user.username}!")
            return redirect(role_home_url(user))
    else:
        form = SignUpForm()
    return render(request, "accounts/signup.html", {"form": form})
