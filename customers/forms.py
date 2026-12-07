from django import forms

from delivery.models import DeliveryZone

from .models import SavedAddress


def active_zones():
    return DeliveryZone.objects.filter(is_active=True).order_by("name")


class SavedAddressForm(forms.ModelForm):
    class Meta:
        model = SavedAddress
        fields = ["label", "zone", "street_address", "is_default"]


class QuickAddressForm(forms.ModelForm):
    """The short address form used in the sign-up page and the "add your address" pop-up."""

    class Meta:
        model = SavedAddress
        fields = ["street_address", "zone"]
        widgets = {
            "street_address": forms.Textarea(
                attrs={"rows": 2, "placeholder": "Street, building, apartment"}
            ),
        }
        labels = {"street_address": "Delivery address", "zone": "Delivery zone"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["zone"].queryset = active_zones()
        self.fields["zone"].empty_label = "Choose your area"
        # Only insist on a zone when the platform has set some up.
        self.fields["zone"].required = self.fields["zone"].queryset.exists()
        self.fields["street_address"].required = True
