from django import forms

from .models import FoodCategory, FoodProduct, OpeningHour


def _category_name_taken(restaurant, name, exclude_pk=None):
    taken = FoodCategory.objects.filter(restaurant=restaurant, name__iexact=name)
    if exclude_pk:
        taken = taken.exclude(pk=exclude_pk)
    return taken.exists()


class CategoryForm(forms.ModelForm):
    class Meta:
        model = FoodCategory
        fields = ("name",)
        widgets = {"name": forms.TextInput(attrs={"placeholder": "e.g. Burgers, Drinks, Desserts"})}
        labels = {"name": "Category name"}

    def __init__(self, *args, restaurant, **kwargs):
        super().__init__(*args, **kwargs)
        self.restaurant = restaurant

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        if _category_name_taken(self.restaurant, name, exclude_pk=self.instance.pk):
            raise forms.ValidationError(f"You already have a \"{name}\" category.")
        return name


class FoodProductForm(forms.ModelForm):
    new_category = forms.CharField(
        required=False,
        max_length=100,
        label="…or create a new category",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Drinks"}),
        help_text="Every dish must be in a category so customers can find it (a cola goes in Drinks).",
    )

    class Meta:
        model = FoodProduct
        fields = (
            "name",
            "description",
            "category",
            "new_category",
            "price",
            "image",
            "is_vegetarian",
        )

    def __init__(self, *args, restaurant, **kwargs):
        super().__init__(*args, **kwargs)
        self.restaurant = restaurant
        self.fields["category"].queryset = FoodCategory.objects.filter(restaurant=restaurant)
        self.fields["category"].required = False
        self.fields["category"].empty_label = "Choose a category"
        if not self.fields["category"].queryset.exists():
            self.fields["new_category"].label = "Category"

    def clean(self):
        data = super().clean()
        new_name = " ".join((data.get("new_category") or "").split())
        if new_name:
            existing = FoodCategory.objects.filter(restaurant=self.restaurant, name__iexact=new_name).first()
            data["category"] = existing  # reuse it instead of creating a duplicate
            data["new_category"] = new_name
        elif not data.get("category"):
            self.add_error("category", "Choose a category for this dish, or create a new one below.")
        return data

    def save(self, commit=True):
        product = super().save(commit=False)
        if not self.cleaned_data.get("category") and self.cleaned_data.get("new_category"):
            last = FoodCategory.objects.filter(restaurant=self.restaurant).order_by("-position").first()
            product.category = FoodCategory.objects.create(
                restaurant=self.restaurant,
                name=self.cleaned_data["new_category"],
                position=(last.position + 1) if last else 0,
            )
        else:
            product.category = self.cleaned_data["category"]
        if commit:
            product.save()
        return product


class OpeningHoursForm(forms.Form):
    def __init__(self, *args, opening_hours=None, **kwargs):
        super().__init__(*args, **kwargs)
        existing = {hour.day_of_week: hour for hour in (opening_hours or [])}
        self.day_rows = []
        self.day_prefixes = []

        for day_value, day_label in OpeningHour.DayOfWeek.choices:
            prefix = day_label.lower()
            hour = existing.get(day_value)
            closed_name = f"{prefix}_is_closed"
            open_name = f"{prefix}_open_time"
            close_name = f"{prefix}_close_time"

            self.fields[closed_name] = forms.BooleanField(
                required=False,
                label="Closed all day",
                initial=hour.is_closed if hour else False,
            )
            self.fields[open_name] = forms.TimeField(
                required=False,
                label="Opens",
                input_formats=["%H:%M"],
                widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
                initial=hour.open_time if hour else None,
            )
            self.fields[close_name] = forms.TimeField(
                required=False,
                label="Closes",
                input_formats=["%H:%M"],
                widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
                initial=hour.close_time if hour else None,
            )
            self.day_prefixes.append((day_value, prefix))
            self.day_rows.append(
                {
                    "label": day_label,
                    "is_closed": self[closed_name],
                    "open_time": self[open_name],
                    "close_time": self[close_name],
                }
            )

    def clean(self):
        cleaned_data = super().clean()
        for _, prefix in self.day_prefixes:
            if cleaned_data.get(f"{prefix}_is_closed"):
                continue
            if not cleaned_data.get(f"{prefix}_open_time"):
                self.add_error(f"{prefix}_open_time", "Enter an opening time or mark the day closed.")
            if not cleaned_data.get(f"{prefix}_close_time"):
                self.add_error(f"{prefix}_close_time", "Enter a closing time or mark the day closed.")
        return cleaned_data
