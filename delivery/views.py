from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, F, Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from orders.models import Order
from orders.money import format_som
from orders.views import notify_customer

from .models import Courier

CLAIMABLE_STATUSES = [Order.Status.ACCEPTED, Order.Status.PREPARING, Order.Status.READY]
COURIER_TRANSITIONS = {
    Order.Status.READY: Order.Status.OUT_FOR_DELIVERY,
    Order.Status.OUT_FOR_DELIVERY: Order.Status.DELIVERED,
}


def _own_courier_profile(request):
    if getattr(request.user, "role", None) != "COURIER":
        return None
    courier, _ = Courier.objects.get_or_create(user=request.user, defaults={"phone": ""})
    return courier


@login_required
def courier_dashboard(request):
    is_admin = request.user.is_staff or request.user.is_superuser
    if getattr(request.user, "role", None) != "COURIER" and not is_admin:
        return HttpResponseForbidden("Courier access required.")

    all_couriers = None
    target_courier_id = request.GET.get("courier_id")

    if is_admin:
        all_couriers = Courier.objects.select_related("user").order_by("user__username")
        if target_courier_id:
            courier = get_object_or_404(Courier, pk=target_courier_id)
        else:
            courier = all_couriers.first()
            if not courier:
                courier, _ = Courier.objects.get_or_create(
                    user=request.user,
                    defaults={"phone": ""},
                )
    else:
        courier, _ = Courier.objects.get_or_create(
            user=request.user,
            defaults={"phone": ""},
        )

    order_relations = ("restaurant", "customer__user")
    orders = (
        courier.deliveries.exclude(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])
        .select_related(*order_relations)
        .prefetch_related("items__product")
        .order_by("-created_at")
    )
    available_orders = (
        Order.objects.filter(courier__isnull=True, status__in=CLAIMABLE_STATUSES)
        .select_related(*order_relations)
        .prefetch_related("items__product")
        .order_by("created_at")
    )
    delivered = courier.deliveries.filter(status=Order.Status.DELIVERED)
    cash = Q(payment_method=Order.PaymentMethod.COD)
    food = F("total_amount") - F("delivery_fee")
    # The courier keeps only the delivery fee. Cash he collects for the food
    # belongs to the restaurant and has to be handed over.
    today = delivered.filter(delivered_at__date=timezone.localdate()).aggregate(
        earned=Sum("delivery_fee"),
        deliveries=Count("pk"),
        cash_collected=Sum("total_amount", filter=cash),
        cash_for_restaurants=Sum(food, filter=cash),
        card_collected=Sum("total_amount", filter=Q(payment_method=Order.PaymentMethod.CARD)),
    )
    all_time = delivered.aggregate(earned=Sum("delivery_fee"), deliveries=Count("pk"))
    return render(
        request,
        "delivery/courier_dashboard.html",
        {
            "courier": courier,
            "orders": orders,
            "available_orders": available_orders,
            "completed_orders": delivered.select_related(*order_relations).order_by("-delivered_at")[:10],
            "earned_today": today["earned"] or 0,
            "deliveries_today": today["deliveries"],
            "earned_total": all_time["earned"] or 0,
            "deliveries_total": all_time["deliveries"],
            "cash_today": today["cash_collected"] or 0,
            "cash_for_restaurants_today": today["cash_for_restaurants"] or 0,
            "card_today": today["card_collected"] or 0,
            "can_act": courier.user_id == request.user.pk,
            "is_admin": is_admin,
            "all_couriers": all_couriers,
        },
    )


@login_required
@require_POST
def claim_order(request, order_id):
    courier = _own_courier_profile(request)
    if courier is None:
        return HttpResponseForbidden("Courier access required.")
    claimed = Order.objects.filter(
        pk=order_id,
        courier__isnull=True,
        status__in=CLAIMABLE_STATUSES,
    ).update(courier=courier)
    if claimed:
        messages.success(request, f"Order #{order_id} is now yours. Pick it up when the kitchen marks it ready.")
    else:
        messages.error(request, f"Order #{order_id} was already taken by another courier.")
    return redirect("delivery:courier_dashboard")


@login_required
@require_POST
def advance_delivery(request, order_id):
    courier = _own_courier_profile(request)
    if courier is None:
        return HttpResponseForbidden("Courier access required.")
    order = get_object_or_404(Order, pk=order_id, courier=courier)

    next_status = COURIER_TRANSITIONS.get(order.status)
    if next_status is None or request.POST.get("status") != next_status:
        messages.error(request, "That update isn't possible for this order right now.")
        return redirect("delivery:courier_dashboard")

    try:
        order.set_status(next_status)
    except ValidationError as error:
        messages.error(request, error.messages[0])
        return redirect("delivery:courier_dashboard")

    if next_status == Order.Status.DELIVERED and order.is_paid_on_delivery:
        method = "card" if order.is_card_payment else "cash"
        messages.success(
            request,
            f"Order #{order.pk} completed. {format_som(order.total_amount)} {method} received: "
            f"you earned {format_som(order.courier_earning)}, "
            f"{format_som(order.restaurant_amount)} is for {order.restaurant.name}.",
        )
    elif next_status == Order.Status.DELIVERED:
        messages.success(request, f"Order #{order.pk} completed. You earned {format_som(order.courier_earning)}.")
    else:
        messages.success(request, f"Order #{order.pk} is now {order.get_status_display().lower()}.")
    notify_customer(request, order)
    return redirect("delivery:courier_dashboard")
