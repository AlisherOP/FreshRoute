"""Give every restaurant some ratings from demo customers.

    python manage.py seed_reviews          # add them (safe to run again)
    python manage.py seed_reviews --clear  # remove all demo reviewers again

Each review sits on a real delivered-and-paid order (so the "only after delivery
and payment" rule holds), placed by a demo customer whose username starts with
"demo_". Demo customers can't log in (no usable password).
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from customers.models import Customer
from delivery.models import Courier
from orders.models import Order, OrderItem, Review
from restaurants.models import Restaurant

PREFIX = "demo_"

REVIEWERS = [
    ("Aida", "Kadyrova"), ("Bekzat", "Osmonov"), ("Aigerim", "Sadykova"), ("Timur", "Abdyldaev"),
    ("Elnura", "Tokonova"), ("Azamat", "Jumabaev"), ("Dinara", "Asanova"), ("Nurlan", "Isakov"),
    ("Kamila", "Mamytova"), ("Erlan", "Bakirov"), ("Saltanat", "Usenova"), ("Daniyar", "Toktogulov"),
    ("Meerim", "Alieva"), ("Ruslan", "Kasymov"),
]

STREETS = ["Chui Ave 120", "Manas Ave 40", "Kievskaya 77", "Toktogul 93", "Ibraimova 115",
           "Sovetskaya 204", "Moskovskaya 150", "Jibek Jolu 312", "Akhunbaeva 98", "Isanova 42"]

COMMENTS = {
    5: [
        "The {dish} was amazing, still hot when it arrived. Will order again!",
        "Best {dish} in Bishkek, honestly. Courier was super quick too.",
        "Everything was perfect: fresh, generous portions and neatly packed.",
        "Ordered the {dish} for the whole office. Everyone loved it!",
        "Fast delivery and the {dish} tasted like it came straight from the kitchen.",
        "",
    ],
    4: [
        "Really good {dish}. Delivery took a little longer than expected.",
        "Tasty and fresh. Would love a bit more sauce next time.",
        "Solid choice, the {dish} was great. Packaging could be better.",
        "Very good food, friendly courier. Will be back.",
        "",
    ],
    3: [
        "The {dish} was okay, but it arrived a bit cold.",
        "Decent food, nothing special. Delivery was on time though.",
        "Good portion size, but the {dish} was a little too salty for me.",
    ],
    2: [
        "The {dish} was soggy by the time it got here. Expected more.",
        "Took almost an hour and part of the order was missing.",
    ],
}
RATING_WEIGHTS = [(5, 50), (4, 32), (3, 12), (2, 6)]


SIDE_WORDS = ("drink", "coffee", "tea", "juice", "smoothie", "dessert", "cake", "bread", "pastr", "side")


def _is_side(product):
    """Drinks, desserts and sides shouldn't star in "the X was amazing, still hot"."""
    name = (product.category.name if product.category else "").lower()
    return any(word in name for word in SIDE_WORDS)


class Command(BaseCommand):
    help = "Add demo customer ratings to every restaurant (idempotent). Use --clear to remove them."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Delete demo reviewers, their orders and reviews.")

    @transaction.atomic
    def handle(self, *args, clear=False, **options):
        if clear:
            orders = Order.objects.filter(customer__user__username__startswith=PREFIX)
            n = Review.objects.filter(order__in=orders).count()
            orders.delete()
            User.objects.filter(username__startswith=PREFIX).delete()
            self.stdout.write(self.style.SUCCESS(f"Removed demo reviewers and {n} reviews."))
            return

        customers = self._demo_customers()
        couriers = list(Courier.objects.all()[:10])
        now = timezone.now()
        created = 0

        for restaurant in Restaurant.objects.filter(is_approved=True, is_active=True).order_by("pk"):
            already = set(
                Review.objects.filter(order__restaurant=restaurant, order__customer__in=customers)
                .values_list("order__customer_id", flat=True)
            )
            products = list(restaurant.products.filter(is_available=True).select_related("category"))
            dishes = [p for p in products if not _is_side(p)] or products
            if not products:
                continue
            rng = random.Random(restaurant.pk * 7919)
            reviewers = rng.sample(customers, rng.randint(5, 9))
            # Each restaurant gets its own shuffled comments, so none repeats on one page.
            pools = {r: rng.sample(c, len(c)) for r, c in COMMENTS.items()}

            for customer in reviewers:
                if customer.pk in already:
                    continue
                # Every order has a real dish (named in the comment), plus maybe extras.
                main_dish = rng.choice(dishes)
                extras = [p for p in products if p != main_dish]
                picks = [main_dish] + rng.sample(extras, min(len(extras), rng.randint(0, 2)))
                lines = [(p, rng.randint(1, 2)) for p in picks]
                subtotal = sum((p.price * q for p, q in lines), Decimal("0"))
                fee = Decimal(rng.choice([100, 120, 140, 160]))
                when = now - timedelta(days=rng.randint(1, 60), hours=rng.randint(0, 12), minutes=rng.randint(0, 59))

                order = Order(
                    customer=customer, restaurant=restaurant,
                    courier=rng.choice(couriers) if couriers else None,
                    status=Order.Status.DELIVERED,
                    delivery_address=f"{rng.choice(STREETS)}, Bishkek",
                    payment_method=rng.choice([Order.PaymentMethod.COD, Order.PaymentMethod.CARD]),
                    payment_status=Order.PaymentStatus.PAID,
                    subtotal=subtotal, delivery_fee=fee, total_amount=subtotal + fee,
                    accepted_at=when + timedelta(minutes=3),
                    delivered_at=when + timedelta(minutes=rng.randint(25, 55)),
                )
                order.payment_collected_at = order.delivered_at
                # bulk_create skips Order.clean(), which refuses new orders while
                # the restaurant is closed; these orders are in the past.
                (order,) = Order.objects.bulk_create([order])
                OrderItem.objects.bulk_create(
                    [OrderItem(order=order, product=p, quantity=q, unit_price=p.price) for p, q in lines]
                )

                rating = rng.choices([r for r, _ in RATING_WEIGHTS], [w for _, w in RATING_WEIGHTS])[0]
                pool = pools[rating] or [""]
                comment = pool.pop().format(dish=main_dish.name)
                review = Review.objects.create(order=order, rating=rating, comment=comment)

                # Backdate to look like a natural history (auto_now_add fields).
                Order.objects.filter(pk=order.pk).update(created_at=when)
                Review.objects.filter(pk=review.pk).update(created_at=order.delivered_at + timedelta(minutes=rng.randint(10, 300)))
                created += 1

        self.stdout.write(self.style.SUCCESS(f"Added {created} demo reviews across all restaurants."))

    def _demo_customers(self):
        customers = []
        for i, (first, last) in enumerate(REVIEWERS, start=1):
            username = f"{PREFIX}{first.lower()}"
            user, made = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@demo.freshroute.local", "first_name": first,
                          "last_name": last, "role": User.Role.CUSTOMER},
            )
            if made:
                user.set_unusable_password()
                user.save(update_fields=["password"])
            customer, _ = Customer.objects.get_or_create(user=user, defaults={"phone": f"+99670000{i:04d}"})
            customers.append(customer)
        return customers
