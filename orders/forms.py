from django import forms

from delivery.models import DeliveryZone

from .models import Order, Review


class CheckoutForm(forms.Form):
    PAYMENT_CHOICES = (
        (Order.PaymentMethod.COD, "Cash to courier"),
        (Order.PaymentMethod.CARD, "Card to courier"),
    )

    # Rendered as one card per saved address; the template adds a
    # "different address" radio with an empty value next to them.
    saved_address = forms.ModelChoiceField(
        queryset=None,
        required=False,
        widget=forms.RadioSelect,
    )
    street_address = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Street, building, apartment"}),
    )
    zone = forms.ModelChoiceField(
        queryset=DeliveryZone.objects.filter(is_active=True).order_by("name"),
        required=False,
        empty_label="Choose your delivery zone",
    )
    notes = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "E.g., ring buzzer 402, leave at the door"}),
    )
    payment_method = forms.ChoiceField(
        choices=PAYMENT_CHOICES,
        widget=forms.RadioSelect,
        initial=Order.PaymentMethod.COD,
    )

    def __init__(self, *args, customer, **kwargs):
        super().__init__(*args, **kwargs)
        addresses = customer.addresses.select_related("zone").order_by("-is_default", "label")
        self.fields["saved_address"].queryset = addresses
        default = addresses.first()
        if default and not self.is_bound:
            self.initial["saved_address"] = default.pk
        if not addresses:
            del self.fields["saved_address"]

    def clean(self):
        data = super().clean()

        saved = data.get("saved_address")
        if saved:
            data["delivery_address"] = f"{saved.label}: {saved.street_address}"
            data["delivery_zone"] = saved.zone
        else:
            street = (data.get("street_address") or "").strip()
            if not street:
                self.add_error("street_address", "Enter the address we should deliver to.")
            if not data.get("zone"):
                self.add_error("zone", "Choose a delivery zone.")
            data["delivery_address"] = street
            data["delivery_zone"] = data.get("zone")
        return data


STAR_CHOICES = [(n, f"{n} star{'s' if n > 1 else ''}") for n in range(1, 6)]


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=STAR_CHOICES, coerce=int, widget=forms.RadioSelect,
        label="Rating", error_messages={"required": "Please pick 1 to 5 stars."},
    )
    comment = forms.CharField(
        required=False,
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    class Meta:
        model = Review
        fields = ["rating", "comment"]
