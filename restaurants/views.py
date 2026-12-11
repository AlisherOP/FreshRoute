from django.contrib import messages
from django.db import transaction
from django.db.models import F, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User
from orders.models import Order, Review
from orders.reviews import rating_summary
from .decorators import owner_required
from .menu import menu_sections
from .forms import CategoryForm, FoodProductForm, OpeningHoursForm
from .models import FoodCategory, FoodProduct, OpeningHour, Restaurant


def owned_restaurant_or_404(request, restaurant_id):
    # Admins can access and manage any restaurant
    if request.user.is_staff or request.user.is_superuser:
        return get_object_or_404(Restaurant, pk=restaurant_id)
    return get_object_or_404(
        Restaurant,
        pk=restaurant_id,
        owner=request.user,
    )


@owner_required
def owner_dashboard(request):
    is_admin = request.user.is_staff or request.user.is_superuser
    selected_owner = None
    all_owners = None

    if is_admin:
        owner_id = request.GET.get("owner_id")
        if owner_id:
            selected_owner = get_object_or_404(User, pk=owner_id)
            restaurants = (
                Restaurant.objects.filter(owner=selected_owner)
                .prefetch_related("opening_hours")
                .order_by("name")
            )
        else:
            # Show all owners and their associated restaurants
            all_owners = (
                User.objects.filter(role=User.Role.OWNER)
                .prefetch_related("owned_restaurants__opening_hours")
                .order_by("username")
            )
            restaurants = (
                Restaurant.objects.all()
                .select_related("owner")
                .prefetch_related("opening_hours")
                .order_by("name")
            )
    else:
        restaurants = (
            Restaurant.objects.filter(owner=request.user)
            .prefetch_related("opening_hours")
            .order_by("name")
        )

    active_orders = list(
        Order.objects.filter(restaurant__in=restaurants)
        .exclude(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])
        .select_related("restaurant", "customer__user", "courier__user")
        .order_by("created_at")
    )
    new_order_count = sum(1 for o in active_orders if o.status == Order.Status.PENDING)

    completed = Order.objects.filter(
        restaurant__in=restaurants,
        status=Order.Status.DELIVERED,
    )
    completed_orders = (
        completed.select_related("restaurant", "customer__user", "courier__user")
        .order_by("-delivered_at")[:20]
    )
    # The restaurant earns the food money only; delivery fees go to the couriers.
    food = F("total_amount") - F("delivery_fee")
    completed_totals = completed.aggregate(
        revenue=Sum(food),
        cash=Sum(food, filter=Q(payment_method=Order.PaymentMethod.COD)),
        card=Sum(food, filter=Q(payment_method=Order.PaymentMethod.CARD)),
        delivery_fees=Sum("delivery_fee"),
    )

    reviews = Review.objects.filter(order__restaurant__in=restaurants)
    review_totals = rating_summary(reviews)
    recent_reviews = (
        reviews.select_related("order__restaurant", "order__customer__user")
        .prefetch_related("order__items__product")[:10]
    )

    return render(
        request,
        "restaurants/owner_dashboard.html",
        {
            "restaurants": restaurants,
            "is_admin": is_admin,
            "selected_owner": selected_owner,
            "all_owners": all_owners,
            "active_orders": active_orders,
            "new_order_count": new_order_count,
            "completed_orders": completed_orders,
            "completed_count": completed.count(),
            "completed_revenue": completed_totals["revenue"] or 0,
            "completed_cash": completed_totals["cash"] or 0,
            "completed_card": completed_totals["card"] or 0,
            "completed_delivery_fees": completed_totals["delivery_fees"] or 0,
            "review_totals": review_totals,
            "recent_reviews": recent_reviews,
        },
    )


@owner_required
def menu_list(request, restaurant_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    products = (
        restaurant.products.filter(is_archived=False)
        .select_related("category")
        .order_by("name")
    )
    return render(
        request,
        "restaurants/menu_list.html",
        {
            "restaurant": restaurant,
            "products": products,
            "sections": menu_sections(restaurant, products),
            "category_form": CategoryForm(restaurant=restaurant),
        },
    )


def _back_to_menu(restaurant):
    return redirect("restaurants:menu_list", restaurant_id=restaurant.pk)


def _renumber(restaurant):
    """Give categories positions 0, 1, 2… in their current order."""
    categories = list(restaurant.categories.all())
    for index, category in enumerate(categories):
        if category.position != index:
            category.position = index
            category.save(update_fields=["position"])
    return categories


@owner_required
@require_POST
def category_add(request, restaurant_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    form = CategoryForm(request.POST, restaurant=restaurant)
    if form.is_valid():
        category = form.save(commit=False)
        category.restaurant = restaurant
        category.position = restaurant.categories.count()
        category.save()
        messages.success(request, f"Category \"{category.name}\" added. Now add dishes to it.")
    else:
        for error in form.errors.get("name", []):
            messages.error(request, error)
    return _back_to_menu(restaurant)


@owner_required
@require_POST
def category_rename(request, restaurant_id, category_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    category = get_object_or_404(FoodCategory, pk=category_id, restaurant=restaurant)
    form = CategoryForm(request.POST, instance=category, restaurant=restaurant)
    if form.is_valid():
        form.save()
        messages.success(request, f"Category renamed to \"{category.name}\".")
    else:
        for error in form.errors.get("name", []):
            messages.error(request, error)
    return _back_to_menu(restaurant)


@owner_required
@require_POST
def category_delete(request, restaurant_id, category_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    category = get_object_or_404(FoodCategory, pk=category_id, restaurant=restaurant)
    dish_count = category.products.filter(is_archived=False).count()
    if dish_count:
        messages.error(
            request,
            f"\"{category.name}\" still has {dish_count} dish{'es' if dish_count != 1 else ''}. "
            "Move them to another category first.",
        )
        return _back_to_menu(restaurant)
    name = category.name
    category.delete()
    _renumber(restaurant)
    messages.success(request, f"Category \"{name}\" deleted.")
    return _back_to_menu(restaurant)


@owner_required
@require_POST
def category_move(request, restaurant_id, category_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    categories = _renumber(restaurant)
    index = next((i for i, c in enumerate(categories) if c.pk == category_id), None)
    if index is None:
        return _back_to_menu(restaurant)
    other = index - 1 if request.POST.get("direction") == "up" else index + 1
    if 0 <= other < len(categories):
        a, b = categories[index], categories[other]
        with transaction.atomic():
            a.position, b.position = b.position, a.position
            a.save(update_fields=["position"])
            b.save(update_fields=["position"])
    return _back_to_menu(restaurant)


@owner_required
def product_add(request, restaurant_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    if request.method == "POST":
        form = FoodProductForm(
            request.POST,
            request.FILES,
            restaurant=restaurant,
        )
        if form.is_valid():
            product = form.save(commit=False)
            product.restaurant = restaurant
            product.save()
            messages.success(request, "Menu item added.")
            return redirect("restaurants:menu_list", restaurant_id=restaurant.pk)
    else:
        form = FoodProductForm(
            restaurant=restaurant,
            initial={"category": request.GET.get("category")},
        )

    return render(
        request,
        "restaurants/product_form.html",
        {"form": form, "restaurant": restaurant, "page_title": "Add menu item"},
    )


@owner_required
def product_edit(request, restaurant_id, product_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    product = get_object_or_404(
        FoodProduct,
        pk=product_id,
        restaurant=restaurant,
        is_archived=False,
    )
    if request.method == "POST":
        form = FoodProductForm(
            request.POST,
            request.FILES,
            instance=product,
            restaurant=restaurant,
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Menu item updated.")
            return redirect("restaurants:menu_list", restaurant_id=restaurant.pk)
    else:
        form = FoodProductForm(instance=product, restaurant=restaurant)

    return render(
        request,
        "restaurants/product_form.html",
        {"form": form, "restaurant": restaurant, "page_title": "Edit menu item"},
    )


@owner_required
@require_POST
def product_toggle_availability(request, restaurant_id, product_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    product = get_object_or_404(
        FoodProduct,
        pk=product_id,
        restaurant=restaurant,
        is_archived=False,
    )
    product.is_available = not product.is_available
    product.save(update_fields=["is_available"])
    messages.success(
        request,
        f"{product.name} is now {'available' if product.is_available else 'unavailable'}.",
    )
    return redirect("restaurants:menu_list", restaurant_id=restaurant.pk)


@owner_required
def opening_hours_edit(request, restaurant_id):
    restaurant = owned_restaurant_or_404(request, restaurant_id)
    current_hours = list(restaurant.opening_hours.all())

    if request.method == "POST":
        form = OpeningHoursForm(request.POST, opening_hours=current_hours)
        if form.is_valid():
            with transaction.atomic():
                for day_value, prefix in form.day_prefixes:
                    is_closed = form.cleaned_data[f"{prefix}_is_closed"]
                    OpeningHour.objects.update_or_create(
                        restaurant=restaurant,
                        day_of_week=day_value,
                        defaults={
                            "is_closed": is_closed,
                            "open_time": None
                            if is_closed
                            else form.cleaned_data[f"{prefix}_open_time"],
                            "close_time": None
                            if is_closed
                            else form.cleaned_data[f"{prefix}_close_time"],
                        },
                    )
            messages.success(request, "Opening hours saved.")
            return redirect(
                "restaurants:opening_hours",
                restaurant_id=restaurant.pk,
            )
    else:
        form = OpeningHoursForm(opening_hours=current_hours)

    return render(
        request,
        "restaurants/opening_hours_form.html",
        {"form": form, "restaurant": restaurant},
    )
