from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.roles import is_admin as user_is_admin, role_home_url
from .forms import QuickAddressForm, SavedAddressForm
from .models import Customer


@login_required
def profile_and_addresses(request):
    is_admin = user_is_admin(request.user)
    if not is_admin and getattr(request.user, "role", None) != "CUSTOMER":
        return redirect(role_home_url(request.user))

    all_customers = None
    target_customer_id = request.GET.get("customer_id")

    if is_admin:
        all_customers = Customer.objects.select_related("user").order_by("user__username")
        if target_customer_id:
            customer = get_object_or_404(Customer, pk=target_customer_id)
        else:
            customer, _ = Customer._default_manager.get_or_create(
                user=request.user,
                defaults={"phone": ""},
            )
    else:
        customer, _ = Customer._default_manager.get_or_create(
            user=request.user,
            defaults={"phone": ""},
        )

    addresses = customer.addresses.select_related("zone").all()

    if request.method == "POST":
        form = SavedAddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.customer = customer
            if not addresses.exists():
                address.is_default = True
            address.save()
            if is_admin and target_customer_id:
                return redirect(f"/customers/?customer_id={customer.pk}")
            return redirect("customers:home")
    else:
        form = SavedAddressForm()

    return render(
        request,
        "customers/home.html",
        {
            "customer": customer,
            "addresses": addresses,
            "form": form,
            "is_admin": is_admin,
            "all_customers": all_customers,
        },
    )


@login_required
@require_POST
def add_address(request):
    """Handles the "add your delivery address" pop-up."""
    if getattr(request.user, "role", None) != "CUSTOMER":
        return redirect(role_home_url(request.user))

    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
        next_url = "home"

    customer, _ = Customer.objects.get_or_create(user=request.user, defaults={"phone": ""})
    form = QuickAddressForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please enter your street address and choose a delivery zone.")
        return redirect(next_url)

    address = form.save(commit=False)
    address.customer = customer
    address.label = "Home"
    address.is_default = not customer.addresses.exists()
    address.save()
    phone = (request.POST.get("phone") or "").strip()
    if phone and not customer.phone:
        customer.phone = phone[:25]
        customer.save(update_fields=["phone"])
    messages.success(request, "Address saved. We'll deliver there by default.")
    return redirect(next_url)
