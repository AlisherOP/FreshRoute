import logging
from datetime import timedelta
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.roles import role_home_url, role_of
from customers.models import Customer
from restaurants.decorators import owner_required
from restaurants.cuisines import cuisine_pills, dish_cuisines, restaurant_cuisines
from restaurants.menu import menu_sections
from restaurants.models import Restaurant

from .cart import Cart, CartRestaurantConflict, orderable_products
from .forms import CheckoutForm, ReviewForm
from .models import Order, OrderItem, Review
from .money import format_som
from .notifications import send_order_status_email
from .reviews import rating_summary, with_ratings


logger = logging.getLogger(__name__)


def owner_status_actions(order):
    status = Order.Status
    if order.status == status.PENDING:
        return (
            (status.ACCEPTED, "Accept order"),
            (status.CANCELLED, "Reject order"),
        )
    if order.status == status.ACCEPTED:
        return (
            (status.PREPARING, "Start cooking"),
            (status.CANCELLED, "Cancel order"),
        )
    if order.status == status.PREPARING:
        return ((status.READY, "Ready for courier pickup"),)
    return ()


def notify_customer(request, order):
    try:
        sent = send_order_status_email(order)
    except Exception:
        logger.exception("Could not send status email for order %s", order.pk)
        sent = False
    if not sent:
        messages.warning(
            request,
            "The order was updated, but an email could not be sent to the customer.",
        )


@owner_required
def incoming_orders(request, restaurant_id):
    if request.user.is_staff or request.user.is_superuser:
        restaurant = get_object_or_404(Restaurant, pk=restaurant_id)
    else:
        restaurant = get_object_or_404(Restaurant, pk=restaurant_id, owner=request.user)

    orders = (
        Order.objects.filter(restaurant=restaurant)
        .exclude(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])
        .select_related("customer__user", "courier__user")
        .prefetch_related("items__product")
        .order_by("-created_at")
    )
    orders = list(orders)
    for order in orders:
        order.owner_status_actions = owner_status_actions(order)
    # Tell the kitchen why an order disappeared from its list.
    customer_cancelled = Order.objects.filter(
        restaurant=restaurant,
        cancelled_by_customer=True,
        cancelled_at__gte=timezone.now() - timedelta(hours=1),
    ).order_by("-cancelled_at")

    template_name = "orders/_incoming_order_list.html"
    if request.headers.get("HX-Request") != "true":
        template_name = "orders/incoming_orders.html"

    return render(
        request,
        template_name,
        {"restaurant": restaurant, "orders": orders, "customer_cancelled": customer_cancelled},
    )


@owner_required
@require_POST
def change_order_status(request, restaurant_id, order_id):
    if request.user.is_staff or request.user.is_superuser:
        restaurant = get_object_or_404(Restaurant, pk=restaurant_id)
    else:
        restaurant = get_object_or_404(
            Restaurant,
            pk=restaurant_id,
            owner=request.user,
        )
    order = get_object_or_404(
        Order,
        pk=order_id,
        restaurant=restaurant,
    )
    requested_status = request.POST.get("status", "")
    allowed_statuses = dict(owner_status_actions(order))

    if requested_status not in allowed_statuses:
        messages.error(
            request, "That status change is not allowed for this order.")
        return redirect("orders:incoming_orders", restaurant_id=restaurant.pk)

    try:
        order.set_status(requested_status)
    except ValidationError as error:
        messages.error(request, error.message)
        return redirect("orders:incoming_orders", restaurant_id=restaurant.pk)

    messages.success(
        request,
        f"Order #{order.pk} updated to {order.get_status_display()}.",
    )
    notify_customer(request, order)
    return redirect("orders:incoming_orders", restaurant_id=restaurant.pk)


def customer_facing_page(view):
    """Owners and couriers have their own dashboards; send them there instead of the shop."""

    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if role_of(request.user) in ("OWNER", "COURIER"):
            return redirect(role_home_url(request.user))
        return view(request, *args, **kwargs)

    return wrapped


def singular(word):
    """Let "tacos" find "Taco" and "sandwiches" find "Sandwich"."""
    lower = word.lower()
    if len(word) > 4 and lower.endswith(("ches", "shes")):
        return word[:-2]
    if len(word) > 3 and lower.endswith("s") and not lower.endswith("ss"):
        return word[:-1]
    return word


@customer_facing_page
def restaurant_list(request):
    query = (request.GET.get("q") or "").strip()
    restaurants = (
        with_ratings(Restaurant.objects.filter(is_approved=True, is_active=True))
        .prefetch_related("opening_hours")
        .annotate(
            dish_count=Count(
                "products",
                filter=Q(products__is_available=True, products__is_archived=False),
                distinct=True,
            )
        )
        .order_by("name")
    )
    for word in query.split():
        word = singular(word)
        dishes = orderable_products().filter(restaurant=OuterRef("pk"))
        restaurants = restaurants.filter(
            Q(name__icontains=word)
            | Q(description__icontains=word)
            | Exists(dishes.filter(Q(name__icontains=word) | Q(category__name__icontains=word)))
        )
    return render(
        request,
        "orders/restaurant_list.html",
        {"restaurants": restaurants, "query": query},
    )


@customer_facing_page
def restaurant_menu(request, restaurant_id):
    restaurant = get_object_or_404(
        Restaurant.objects.prefetch_related("opening_hours"),
        pk=restaurant_id,
        is_approved=True,
        is_active=True,
    )
    products = (
        orderable_products()
        .filter(restaurant=restaurant)
        .select_related("category")
        .order_by("name")
    )
    # Customers only see categories that have something to order in them.
    sections = [s for s in menu_sections(restaurant, products) if s["products"]]
    cart_restaurant = Cart(request).restaurant
    other_cart_restaurant = (
        cart_restaurant if cart_restaurant and cart_restaurant.pk != restaurant.pk else None
    )
    restaurant_reviews = Review.objects.filter(order__restaurant=restaurant)
    reviews = (
        restaurant_reviews
        .select_related("order__customer__user")
        .prefetch_related("order__items__product")[:12]
    )
    return render(
        request,
        "orders/restaurant_menu.html",
        {
            "restaurant": restaurant,
            "products": products,
            "sections": sections,
            "other_cart_restaurant": other_cart_restaurant,
            "rating": rating_summary(restaurant_reviews),
            "reviews": reviews,
        },
    )


def _cart_response(cart, status=200, **extra):
    return JsonResponse({"cart": cart.as_dict(), **extra}, status=status)


def _int_or_none(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@require_POST
def cart_add(request):
    product_id = _int_or_none(request.POST.get("product_id"))
    product = orderable_products().filter(pk=product_id).first()
    cart = Cart(request)
    if product is None:
        return _cart_response(cart, status=404, error="This dish is no longer available.")
    try:
        cart.add(product, replace=request.POST.get("replace") == "1")
    except CartRestaurantConflict as conflict:
        return _cart_response(
            cart,
            status=409,
            error=(
                f"You can order from one restaurant at a time, and your cart already has "
                f"dishes from {conflict}. Empty your cart and start a new order "
                f"from {product.restaurant.name}?"
            ),
        )
    return _cart_response(cart)


@require_POST
def cart_update(request):
    product_id = _int_or_none(request.POST.get("product_id"))
    quantity = _int_or_none(request.POST.get("quantity"))
    cart = Cart(request)
    if product_id is not None and quantity is not None:
        cart.set_quantity(product_id, quantity)
    return _cart_response(cart)


def _customer_or_none(request):
    if getattr(request.user, "role", None) != "CUSTOMER":
        return None
    customer, _ = Customer.objects.get_or_create(user=request.user, defaults={"phone": ""})
    return customer


@login_required
def checkout(request):
    customer = _customer_or_none(request)
    if customer is None:
        messages.error(request, "Only customer accounts can place orders. Log in with a customer account.")
        return redirect(role_home_url(request.user))

    cart = Cart(request)
    if not cart:
        messages.info(request, "Your cart is empty. Add a dish to start an order.")
        return redirect("home")

    form = CheckoutForm(request.POST or None, customer=customer)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        zone = data["delivery_zone"]
        try:
            with transaction.atomic():
                order = Order.objects.create(
                    customer=customer,
                    restaurant=cart.restaurant,
                    delivery_address=data["delivery_address"],
                    notes=data["notes"],
                    payment_method=data["payment_method"],
                    subtotal=cart.subtotal,
                    delivery_fee=zone.fee if zone else Decimal("0.00"),
                )
                for line in cart.lines:
                    OrderItem.objects.create(
                        order=order,
                        product=line["product"],
                        quantity=line["quantity"],
                        unit_price=line["product"].price,
                    )
        except ValidationError as error:
            for message in error.messages:
                form.add_error(None, message)
        else:
            cart.clear()
            method = "by card" if order.is_card_payment else "in cash"
            messages.success(
                request,
                f"Order #{order.pk} sent to {order.restaurant.name}. Pay the courier {format_som(order.total_amount)} {method} when it arrives.",
            )
            return redirect("orders:my_orders")

    zone_fees = {str(z.pk): f"{z.fee:.2f}" for z in form.fields["zone"].queryset}
    saved_address_fees = {}
    if "saved_address" in form.fields:
        saved_address_fees = {
            str(a.pk): f"{a.zone.fee:.2f}" if a.zone else "0.00"
            for a in form.fields["saved_address"].queryset
        }
    return render(
        request,
        "orders/checkout.html",
        {
            "cart": cart,
            "form": form,
            "zone_fees": zone_fees,
            "saved_address_fees": saved_address_fees,
        },
    )


ORDER_PROGRESS = [
    (Order.Status.PENDING, "Sent"),
    (Order.Status.ACCEPTED, "Accepted"),
    (Order.Status.PREPARING, "Cooking"),
    (Order.Status.READY, "Ready"),
    (Order.Status.OUT_FOR_DELIVERY, "On the way"),
    (Order.Status.DELIVERED, "Delivered"),
]


@customer_facing_page
@login_required
def my_orders(request):
    customer = getattr(request.user, "customer_profile", None)
    orders = []
    if customer:
        orders = list(
            customer.orders.select_related("restaurant", "courier__user", "review")
            .prefetch_related("items__product")
            .order_by("-created_at")
        )
    codes = [code for code, _ in ORDER_PROGRESS]
    for order in orders:
        reached = codes.index(order.status) if order.status in codes else -1
        order.progress = [
            {"label": label, "done": i <= reached, "current": i == reached}
            for i, (_, label) in enumerate(ORDER_PROGRESS)
        ]
        order.existing_review = getattr(order, "review", None)
        # The feedback form appears once the food arrived and the courier took the payment.
        order.review_form = (
            ReviewForm(prefix=f"o{order.pk}")
            if order.can_be_reviewed and order.existing_review is None
            else None
        )
    return render(request, "orders/my_orders.html", {"orders": orders})


@customer_facing_page
@login_required
@require_POST
def cancel_order(request, order_id):
    with transaction.atomic():
        order = get_object_or_404(
            Order.objects.select_for_update(), pk=order_id, customer__user=request.user,
        )
        if order.can_be_cancelled:
            order.cancel_by_customer()
            messages.success(request, f"Order #{order.pk} has been cancelled.")
        elif order.status == Order.Status.CANCELLED:
            messages.info(request, f"Order #{order.pk} is already cancelled.")
        else:
            messages.error(
                request, f"Order #{order.pk} can no longer be cancelled because the kitchen has started on it.")
    return redirect(f"{reverse('orders:my_orders')}#order-{order.pk}")


@customer_facing_page
@login_required
@require_POST
def leave_review(request, order_id):
    customer = getattr(request.user, "customer_profile", None)
    order = get_object_or_404(Order, pk=order_id, customer=customer) if customer else None
    if order is None:
        return redirect("orders:my_orders")
    back = redirect(f"{reverse('orders:my_orders')}#order-{order.pk}")

    if not order.can_be_reviewed:
        messages.error(request, "You can leave a review once your order has been delivered and paid for.")
        return back
    if Review.objects.filter(order=order).exists():
        messages.info(request, f"You already reviewed order #{order.pk}. Thank you!")
        return back

    form = ReviewForm(request.POST, prefix=f"o{order.pk}")
    if not form.is_valid():
        errors = [e for field_errors in form.errors.values() for e in field_errors]
        messages.error(request, errors[0] if errors else "Please rate the food and the service.")
        return back
    review = form.save(commit=False)
    review.order = order
    try:
        review.save()
    except IntegrityError:  # submitted twice at the same moment
        messages.info(request, f"You already reviewed order #{order.pk}. Thank you!")
        return back
    messages.success(request, f"Thanks for rating {order.restaurant.name}! Your review is now on their page.")
    return back


@customer_facing_page
def home(request):
    from django.utils import timezone
    from delivery.models import DeliveryZone
    from orders.models import Coupon, Order
    from restaurants.models import FoodCategory, FoodProduct, Restaurant

    restaurants = (
        with_ratings(Restaurant.objects.filter(is_approved=True, is_active=True))
        .prefetch_related("products", "categories", "opening_hours")
        .order_by("name")
    )
    categories = FoodCategory.objects.all()
    featured_products = (
        FoodProduct.objects.filter(
            is_available=True,
            is_archived=False,
            restaurant__is_approved=True,
            restaurant__is_active=True,
        )
        .select_related("restaurant", "category")
        .order_by("?")[:48]  # the page shows 8 at a time; extra ones fill in when filtering
    )
    featured_products = list(featured_products)
    for product in featured_products:
        product.cuisines = dish_cuisines(product)

    restaurants = list(restaurants)
    for restaurant in restaurants:
        orderable = [p for p in restaurant.products.all() if p.is_available and not p.is_archived]
        restaurant.cuisines = restaurant_cuisines(restaurant, orderable)
    top_coupon = (
        Coupon.objects.filter(
            is_active=True,
            valid_until__gte=timezone.now(),
        )
        .select_related("restaurant")
        .first()
    )

    user_address = None
    if request.user.is_authenticated:
        customer = getattr(request.user, "customer_profile", None)
        if customer:
            user_address = customer.addresses.select_related("zone").first()

    context = {
        "restaurants": restaurants,
        "categories": categories,
        "featured_products": featured_products,
        "cuisine_pills": cuisine_pills(restaurants),
        "top_coupon": top_coupon,
        "user_address": user_address,
    }
    return render(request, "orders/index.html", context)
