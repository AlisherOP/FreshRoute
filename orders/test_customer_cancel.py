from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from customers.models import Customer
from orders.models import Order
from restaurants.models import Restaurant

from .test_checkout_flow import open_all_week


class CustomerCancelTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", email="owner@example.com", password="pass", role=User.Role.OWNER)
        self.restaurant = Restaurant.objects.create(
            owner=self.owner, name="Burger Barn", phone="1", address="Main St", is_approved=True,
        )
        open_all_week(self.restaurant)
        self.user = User.objects.create_user("eater", email="eater@example.com", password="pass", role=User.Role.CUSTOMER)
        self.customer = Customer.objects.create(user=self.user, phone="555")
        self.client.force_login(self.user)

    def order(self, status=Order.Status.PENDING):
        order = Order.objects.create(
            customer=self.customer, restaurant=self.restaurant, delivery_address="1 Elm",
            subtotal=Decimal("9.00"), payment_method="COD",
        )
        Order.objects.filter(pk=order.pk).update(status=status)
        return order

    def cancel(self, order):
        return self.client.post(reverse("orders:cancel_order", args=[order.pk]), follow=True)

    def test_customer_can_cancel_before_cooking_starts(self):
        for status in (Order.Status.PENDING, Order.Status.ACCEPTED):
            with self.subTest(status=status):
                order = self.order(status)
                url = reverse("orders:cancel_order", args=[order.pk])
                self.assertContains(self.client.get(reverse("orders:my_orders")), url)
                response = self.cancel(order)
                order.refresh_from_db()
                self.assertEqual(order.status, Order.Status.CANCELLED)
                self.assertIsNotNone(order.cancelled_at)
                self.assertContains(response, "You cancelled this order.")
                self.assertNotContains(response, url)

    def test_customer_cannot_cancel_once_cooking_started(self):
        for status in ("PREPARING", "READY", "OUT_FOR_DELIVERY", "DELIVERED"):
            with self.subTest(status=status):
                order = self.order(status)
                response = self.cancel(order)
                order.refresh_from_db()
                self.assertEqual(order.status, status)
                self.assertFalse(order.cancelled_by_customer)
                self.assertNotContains(response, reverse("orders:cancel_order", args=[order.pk]))

    def test_only_the_customer_who_ordered_can_cancel_and_only_by_post(self):
        order = self.order()
        self.assertEqual(self.client.get(reverse("orders:cancel_order", args=[order.pk])).status_code, 405)
        stranger = User.objects.create_user("stranger", email="stranger@example.com", password="pass", role=User.Role.CUSTOMER)
        self.client.force_login(stranger)
        self.assertEqual(self.cancel(order).status_code, 404)
        self.client.logout()
        self.cancel(order)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PENDING)

    def test_kitchen_is_told_and_restaurant_cancellations_read_differently(self):
        mine, theirs = self.order(), self.order()
        self.cancel(mine)
        theirs.refresh_from_db()
        theirs.set_status(Order.Status.CANCELLED)
        self.assertContains(self.client.get(reverse("orders:my_orders")), "cancelled by the restaurant")
        self.client.force_login(self.owner)
        kitchen = self.client.get(reverse("orders:incoming_orders", args=[self.restaurant.pk]))
        self.assertContains(kitchen, f"Order #{mine.pk} was cancelled by the customer")
        self.assertNotContains(kitchen, f"Order #{theirs.pk} was")
