from .forms import QuickAddressForm
from .models import SavedAddress


def address_prompt(request):
    """Customers without a delivery address get a pop-up asking for one."""
    user = getattr(request, "user", None)
    if (
        user is None
        or not user.is_authenticated
        or user.is_staff
        or user.is_superuser
        or getattr(user, "role", None) != "CUSTOMER"
    ):
        return {}
    if SavedAddress.objects.filter(customer__user=user).exists():
        return {}
    return {"address_prompt_form": QuickAddressForm(auto_id="prompt_%s")}
