"""One-time conversion of an old database whose prices were entered in dollars.

Multiplies every stored amount (dish prices, delivery fees, order totals,
fixed coupon discounts) by --rate. The default of 40 turns the old demo prices
into typical Bishkek prices (a 9.50 burger becomes 380 som) and keeps every
order total consistent.

    python manage.py convert_prices_to_som
"""
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F

from delivery.models import DeliveryZone
from orders.models import Coupon, Order, OrderItem
from restaurants.models import FoodProduct


class Command(BaseCommand):
    help = "Convert prices stored in dollars to Kyrgyz som (run once)."

    def add_arguments(self, parser):
        parser.add_argument("--rate", type=Decimal, default=Decimal("40"))
        parser.add_argument("--force", action="store_true", help="Convert even if prices already look like som.")

    @transaction.atomic
    def handle(self, *args, rate, force, **options):
        highest = FoodProduct.objects.order_by("-price").values_list("price", flat=True).first() or 0
        if highest > 200 and not force:
            raise CommandError(
                f"The most expensive dish already costs {highest}, so prices look like som already. "
                "Nothing changed. Use --force to convert anyway."
            )
        # .update() skips model validation such as "restaurant is closed".
        counts = {
            "dishes": FoodProduct.objects.update(price=F("price") * rate),
            "delivery zones": DeliveryZone.objects.update(fee=F("fee") * rate),
            "order items": OrderItem.objects.update(unit_price=F("unit_price") * rate),
            "orders": Order.objects.update(
                subtotal=F("subtotal") * rate,
                discount_amount=F("discount_amount") * rate,
                delivery_fee=F("delivery_fee") * rate,
                total_amount=F("total_amount") * rate,
            ),
            "fixed coupons": Coupon.objects.filter(discount_type=Coupon.DiscountType.FIXED).update(
                discount_value=F("discount_value") * rate
            ),
        }
        Coupon.objects.update(min_order_amount=F("min_order_amount") * rate)
        for name, count in counts.items():
            self.stdout.write(f"  {count:>4} {name}")
        self.stdout.write(self.style.SUCCESS(f"Prices converted to som (x{rate})."))
