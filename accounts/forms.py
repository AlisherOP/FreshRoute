from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from customers.forms import active_zones

User = get_user_model()


class SignUpForm(UserCreationForm):
    SIGNUP_ROLES = [
        (User.Role.CUSTOMER, User.Role.CUSTOMER.label),
        (User.Role.OWNER, User.Role.OWNER.label),
        (User.Role.COURIER, User.Role.COURIER.label),
    ]
    CUSTOMER_FIELDS = ("phone", "street_address", "zone")

    role = forms.ChoiceField(choices=SIGNUP_ROLES)
    email = forms.EmailField(required=True)

    # Only used (and required) when signing up as a customer.
    phone = forms.CharField(max_length=25, required=False, label="Phone number")
    street_address = forms.CharField(
        required=False,
        label="Delivery address",
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Street, building, apartment"}),
    )
    zone = forms.ModelChoiceField(
        queryset=None,
        required=False,
        label="Delivery zone",
        empty_label="Choose your area",
    )

    class Meta:
        model = User
        fields = ("username", "email", "role")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["zone"].queryset = active_zones()

    @property
    def customer_fields(self):
        return [self[name] for name in self.CUSTOMER_FIELDS]

    @property
    def account_fields(self):
        return [field for field in self if field.name not in self.CUSTOMER_FIELDS]

    def clean(self):
        data = super().clean()
        if data.get("role") == User.Role.CUSTOMER:
            data["street_address"] = (data.get("street_address") or "").strip()
            if not data["street_address"]:
                self.add_error("street_address", "Tell us where to deliver your food.")
            if not data.get("zone") and self.fields["zone"].queryset.exists():
                self.add_error("zone", "Choose your delivery zone.")
            if not (data.get("phone") or "").strip():
                self.add_error("phone", "Couriers need a number to reach you.")
        return data
