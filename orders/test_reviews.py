from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from customers.models import Customer
from orders.models import Order, Review
from orders.test_checkout_flow import open_all_week
from restaurants.models import FoodProduct, Restaurant


class ReviewTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user("owner", email="owner@example.com", password="pass", role=User.Role.OWNER)
        self.owner = owner
        self.restaurant = Restaurant.objects.create(
            owner=owner, name="Nomad", phone="1", address="Chui Ave", is_approved=True,
        )
        open_all_week(self.restaurant)
        FoodProduct.objects.create(restaurant=self.restaurant, name="Plov", price=Decimal("350"))
        self.user = User.objects.create_user("aida", email="aida@example.com", first_name="Aida", last_name="Kasymova", password="pass")
        self.customer = Customer.objects.create(user=self.user, phone="555")
        self.stranger = User.objects.create_user("bek", email="bek@example.com", password="pass")
        Customer.objects.create(user=self.stranger, phone="556")

    def order(self, status=Order.Status.DELIVERED, paid=True, method=Order.PaymentMethod.COD):
        return Order.objects.create(
            customer=self.customer, restaurant=self.restaurant, delivery_address="12 Elm",
            payment_method=method, subtotal=Decimal("350"), delivery_fee=Decimal("100"), status=status,
            payment_status=Order.PaymentStatus.PAID if paid else Order.PaymentStatus.UNPAID,
        )

    def review(self, order, rating=4, comment="Tasty plov, fast courier"):
        return self.client.post(
            reverse("orders:leave_review", args=[order.pk]),
            {f"o{order.pk}-rating": rating, f"o{order.pk}-comment": comment},
        )

    def test_delivered_and_paid_order_shows_form_and_can_be_reviewed(self):
        order = self.order()
        self.client.force_login(self.user)
        page = self.client.get(reverse("orders:my_orders"))
        self.assertContains(page, "How was Nomad?")

        self.review(order)
        review = Review.objects.get(order=order)
        self.assertEqual((review.rating, review.comment), (4, "Tasty plov, fast courier"))
        self.assertEqual(review.reviewer_name, "Aida K.")

        page = self.client.get(reverse("orders:my_orders"))
        self.assertNotContains(page, "How was Nomad?")
        self.assertContains(page, "Your review")

    def test_no_review_before_delivery_or_payment(self):
        self.client.force_login(self.user)
        on_the_way = self.order(status=Order.Status.OUT_FOR_DELIVERY, paid=False)
        delivered_unpaid = self.order(paid=False, method=Order.PaymentMethod.STRIPE)
        cancelled = self.order(status=Order.Status.CANCELLED, paid=False)

        page = self.client.get(reverse("orders:my_orders"))
        self.assertNotContains(page, "data-review-form")
        self.assertContains(page, "as soon as its payment is confirmed")

        for order in (on_the_way, delivered_unpaid, cancelled):
            self.review(order)
        self.assertFalse(Review.objects.exists())
        with self.assertRaises(ValidationError):
            Review.objects.create(order=on_the_way, rating=5)

    def test_only_one_review_per_order(self):
        order = self.order()
        self.client.force_login(self.user)
        self.review(order, rating=5)
        self.review(order, rating=1)
        self.assertEqual(Review.objects.get().rating, 5)

    def test_cannot_review_someone_elses_order(self):
        order = self.order()
        self.client.force_login(self.stranger)
        self.assertEqual(self.review(order).status_code, 404)
        self.client.force_login(self.owner)
        self.review(order)
        self.assertFalse(Review.objects.exists())

    def test_ratings_must_be_one_to_five(self):
        order = self.order()
        self.client.force_login(self.user)
        self.review(order, rating=6)
        self.review(order, rating=0)
        self.review(order, rating="")
        self.assertFalse(Review.objects.exists())

    def test_reviews_show_on_restaurant_page_list_and_owner_dashboard(self):
        Review.objects.create(order=self.order(), rating=5, comment="Best beshbarmak")
        Review.objects.create(order=self.order(), rating=4)

        self.client.force_login(self.user)
        menu = self.client.get(reverse("orders:restaurant_menu", args=[self.restaurant.pk]))
        self.assertEqual(menu.context["rating"]["count"], 2)
        self.assertAlmostEqual(menu.context["rating"]["average"], 4.5)
        self.assertEqual(menu.context["rating"]["recommend"], 100)
        self.assertEqual([b["count"] for b in menu.context["rating"]["bars"]], [1, 1, 0, 0, 0])
        self.assertContains(menu, "Best beshbarmak")
        self.assertContains(menu, "Aida K.")

        listing = self.client.get(reverse("orders:restaurant_list"))
        card = listing.context["restaurants"][0]
        self.assertEqual((card.review_count, card.avg_rating), (2, 4.5))

        self.client.force_login(self.owner)
        dashboard = self.client.get(reverse("restaurants:owner_dashboard"))
        self.assertEqual(dashboard.context["review_totals"]["count"], 2)
        self.assertContains(dashboard, "Best beshbarmak")
        self.assertAlmostEqual(dashboard.context["review_totals"]["average"], 4.5)

    def test_seed_reviews_command_adds_rates_from_other_customers(self):
        from io import StringIO

        from django.core.management import call_command

        call_command("seed_reviews", stdout=StringIO())
        reviews = Review.objects.filter(order__restaurant=self.restaurant)
        self.assertGreaterEqual(reviews.count(), 5)
        self.assertTrue(all(r.order.can_be_reviewed for r in reviews))
        self.assertTrue(all(r.order.customer.user.username.startswith("demo_") for r in reviews))
        self.assertFalse(User.objects.get(username="demo_aida").has_usable_password())

        count = reviews.count()
        call_command("seed_reviews", stdout=StringIO())  # idempotent
        self.assertEqual(Review.objects.filter(order__restaurant=self.restaurant).count(), count)

        call_command("seed_reviews", "--clear", stdout=StringIO())
        self.assertFalse(Review.objects.exists())
        self.assertFalse(User.objects.filter(username__startswith="demo_").exists())
