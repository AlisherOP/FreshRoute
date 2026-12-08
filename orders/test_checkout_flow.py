from datetime import time
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from customers.models import Customer
from delivery.models import Courier, DeliveryZone
from orders.models import Order
from restaurants.models import FoodProduct, OpeningHour, Restaurant

def open_all_week(restaurant):
    for day, _ in OpeningHour.DayOfWeek.choices:
        OpeningHour.objects.create(restaurant=restaurant, day_of_week=day, open_time=time.min, close_time=time.max)


class CheckoutFlowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", email="owner@example.com", password="pass", role=User.Role.OWNER)
        self.restaurant = Restaurant.objects.create(
            owner=self.owner, name="Burger Barn", phone="1", address="Main St", is_approved=True,
        )
        open_all_week(self.restaurant)
        self.burger = FoodProduct.objects.create(restaurant=self.restaurant, name="Burger", price=Decimal("10.00"))
        self.fries = FoodProduct.objects.create(restaurant=self.restaurant, name="Fries", price=Decimal("4.50"))

        other_owner = User.objects.create_user("owner2", email="owner2@example.com", password="pass", role=User.Role.OWNER)
        self.other_restaurant = Restaurant.objects.create(
            owner=other_owner, name="Sushi Spot", phone="2", address="Side St", is_approved=True,
        )
        open_all_week(self.other_restaurant)
        self.sushi = FoodProduct.objects.create(restaurant=self.other_restaurant, name="Sushi", price=Decimal("12.00"))

        self.zone = DeliveryZone.objects.create(name="Downtown", fee=Decimal("3.50"))
        self.customer_user = User.objects.create_user(
            "eater", email="eater@example.com", password="pass", role=User.Role.CUSTOMER,
        )
        Customer.objects.create(user=self.customer_user, phone="555")
        self.courier_user = User.objects.create_user("rider", email="rider@example.com", password="pass", role=User.Role.COURIER)
        self.courier = Courier.objects.create(user=self.courier_user, phone="777")

    def add(self, product, **extra):
        return self.client.post(reverse("orders:cart_add"), {"product_id": product.pk, **extra})

    def checkout(self, **overrides):
        data = {
            "street_address": "12 Elm St",
            "zone": self.zone.pk,
            "notes": "Ring twice",
            "payment_method": "COD",
            **overrides,
        }
        return self.client.post(reverse("orders:checkout"), data)

    def test_new_customer_starts_with_empty_cart(self):
        self.client.force_login(self.customer_user)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["cart_state"]["count"], 0)

    def test_cart_uses_database_prices_and_one_restaurant(self):
        self.client.force_login(self.customer_user)
        self.add(self.burger)
        self.add(self.burger)
        cart = self.add(self.fries).json()["cart"]
        self.assertEqual(cart["count"], 3)
        self.assertEqual(cart["subtotal"], "24.50")

        conflict = self.add(self.sushi)
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["cart"]["count"], 3)

        replaced = self.add(self.sushi, replace="1").json()["cart"]
        self.assertEqual(replaced["restaurant"]["name"], "Sushi Spot")
        self.assertEqual(replaced["count"], 1)

    def test_cash_order_full_lifecycle(self):
        self.client.force_login(self.customer_user)
        self.add(self.burger)
        self.add(self.fries)
        response = self.checkout()
        self.assertRedirects(response, reverse("orders:my_orders"))

        order = Order.objects.get()
        self.assertEqual(order.payment_method, Order.PaymentMethod.COD)
        self.assertEqual(order.subtotal, Decimal("14.50"))
        self.assertEqual(order.delivery_fee, Decimal("3.50"))
        self.assertEqual(order.total_amount, Decimal("18.00"))
        self.assertEqual(order.items.count(), 2)
        self.assertEqual(self.client.get(reverse("home")).context["cart_state"]["count"], 0)

        self.client.force_login(self.owner)
        kds = self.client.get(reverse("orders:incoming_orders", args=[self.restaurant.pk]))
        self.assertContains(kds, "courier collects")
        self.assertContains(kds, "18 сом")
        status_url = reverse("orders:change_order_status", args=[self.restaurant.pk, order.pk])
        for status in ("ACCEPTED", "PREPARING", "READY"):
            self.client.post(status_url, {"status": status})
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.READY)
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)

        self.client.force_login(self.courier_user)
        dashboard = self.client.get(reverse("delivery:courier_dashboard"))
        self.assertIn(order, dashboard.context["available_orders"])
        self.client.post(reverse("delivery:claim_order", args=[order.pk]))
        self.client.post(reverse("delivery:advance_delivery", args=[order.pk]), {"status": "OUT_FOR_DELIVERY"})
        dashboard = self.client.get(reverse("delivery:courier_dashboard"))
        self.assertContains(dashboard, "collect from customer")
        self.assertContains(dashboard, "received 18 сом cash")
        self.client.post(reverse("delivery:advance_delivery", args=[order.pk]), {"status": "DELIVERED"})

        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.DELIVERED)
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertIsNotNone(order.payment_collected_at)
        self.assertEqual(order.courier, self.courier)
        self.assertEqual(order.courier_earning, Decimal("3.50"))
        self.assertEqual(order.restaurant_amount, Decimal("14.50"))

        self.client.force_login(self.courier_user)
        courier_page = self.client.get(reverse("delivery:courier_dashboard"))
        self.assertEqual(courier_page.context["earned_today"], Decimal("3.50"))
        self.assertEqual(courier_page.context["cash_today"], Decimal("18.00"))
        self.assertEqual(courier_page.context["cash_for_restaurants_today"], Decimal("14.50"))
        self.assertEqual(courier_page.context["earned_total"], Decimal("3.50"))

        self.client.force_login(self.owner)
        owner_dashboard = self.client.get(reverse("restaurants:owner_dashboard"))
        self.assertIn(order, owner_dashboard.context["completed_orders"])
        self.assertEqual(owner_dashboard.context["completed_cash"], Decimal("14.50"))  # food only
        self.assertEqual(owner_dashboard.context["completed_revenue"], Decimal("14.50"))
        self.assertEqual(owner_dashboard.context["completed_delivery_fees"], Decimal("3.50"))
        self.assertContains(owner_dashboard, "Cash received")

    def test_card_to_courier_order_lifecycle(self):
        self.client.force_login(self.customer_user)
        self.add(self.burger)
        checkout_page = self.client.get(reverse("orders:checkout"))
        self.assertContains(checkout_page, "Card to courier")
        self.assertNotContains(checkout_page, "card_number")
        response = self.checkout(payment_method="CARD")
        self.assertRedirects(response, reverse("orders:my_orders"))

        order = Order.objects.get()
        self.assertEqual(order.payment_method, Order.PaymentMethod.CARD)
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)
        self.assertEqual(order.total_amount, Decimal("13.50"))

        self.client.force_login(self.owner)
        kds = self.client.get(reverse("orders:incoming_orders", args=[self.restaurant.pk]))
        self.assertContains(kds, "Card to courier — courier collects")
        self.assertContains(kds, "Accept order")
        status_url = reverse("orders:change_order_status", args=[self.restaurant.pk, order.pk])
        for status in ("ACCEPTED", "PREPARING", "READY"):
            self.client.post(status_url, {"status": status})
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID, "accepting does not mark it paid")

        self.client.force_login(self.courier_user)
        self.client.post(reverse("delivery:claim_order", args=[order.pk]))
        self.client.post(reverse("delivery:advance_delivery", args=[order.pk]), {"status": "OUT_FOR_DELIVERY"})
        dashboard = self.client.get(reverse("delivery:courier_dashboard"))
        self.assertContains(dashboard, "received 13.50 сом by card")
        self.client.post(reverse("delivery:advance_delivery", args=[order.pk]), {"status": "DELIVERED"})

        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.DELIVERED)
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertIsNotNone(order.payment_collected_at)

        self.client.force_login(self.owner)
        owner_dashboard = self.client.get(reverse("restaurants:owner_dashboard"))
        self.assertEqual(owner_dashboard.context["completed_card"], Decimal("10.00"))  # food only
        self.assertContains(owner_dashboard, "Card received")

    def test_rejected_order_stays_unpaid(self):
        self.client.force_login(self.customer_user)
        self.add(self.burger)
        self.checkout(payment_method="CARD")
        order = Order.objects.get()

        self.client.force_login(self.owner)
        self.client.post(
            reverse("orders:change_order_status", args=[self.restaurant.pk, order.pk]),
            {"status": "CANCELLED"},
        )
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(order.payment_status, Order.PaymentStatus.UNPAID)

    def test_courier_cannot_skip_kitchen_or_touch_other_orders(self):
        self.client.force_login(self.customer_user)
        self.add(self.burger)
        self.checkout()
        order = Order.objects.get()

        self.client.force_login(self.courier_user)
        self.client.post(reverse("delivery:claim_order", args=[order.pk]))
        order.refresh_from_db()
        self.assertIsNone(order.courier, "pending (not yet accepted) orders cannot be claimed")

        order.set_status(Order.Status.ACCEPTED)
        self.client.post(reverse("delivery:claim_order", args=[order.pk]))
        self.client.post(reverse("delivery:advance_delivery", args=[order.pk]), {"status": "DELIVERED"})
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.ACCEPTED, "courier cannot deliver before the kitchen is done")

        other_rider = User.objects.create_user("rider2", email="rider2@example.com", password="pass", role=User.Role.COURIER)
        self.client.force_login(other_rider)
        response = self.client.post(reverse("delivery:advance_delivery", args=[order.pk]), {"status": "OUT_FOR_DELIVERY"})
        self.assertEqual(response.status_code, 404)

    def test_only_customers_can_check_out(self):
        self.client.force_login(self.owner)
        self.add(self.burger)
        response = self.client.get(reverse("orders:checkout"))
        self.assertRedirects(response, reverse("restaurants:owner_dashboard"))

    def test_anonymous_checkout_returns_to_checkout_after_login(self):
        self.add(self.burger)
        response = self.client.get(reverse("orders:checkout"))
        login_url = response["Location"]
        self.assertIn("next=", login_url)
        response = self.client.post(login_url, {"username": "eater", "password": "pass"})
        self.assertRedirects(response, reverse("orders:checkout"))
        self.assertEqual(self.client.get(reverse("orders:checkout")).context["cart"].count, 1)

    def test_logout_clears_the_cart(self):
        self.client.force_login(self.customer_user)
        self.add(self.burger)
        self.client.post(reverse("logout"))
        self.client.force_login(self.customer_user)
        self.assertEqual(self.client.get(reverse("home")).context["cart_state"]["count"], 0)
