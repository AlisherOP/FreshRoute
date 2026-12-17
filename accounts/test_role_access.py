from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from customers.models import Customer, SavedAddress
from delivery.models import DeliveryZone
from orders.test_checkout_flow import open_all_week
from restaurants.models import FoodProduct, Restaurant


def nav_labels(response):
    return [link["label"] for link in response.context["nav_links"]]


class RoleAccessTests(TestCase):
    def setUp(self):
        self.zone = DeliveryZone.objects.create(name="Downtown", fee=Decimal("3.00"))
        self.owner = User.objects.create_user("chef", email="chef@example.com", password="pass", role=User.Role.OWNER)
        self.restaurant = Restaurant.objects.create(
            owner=self.owner, name="Burger Barn", phone="1", address="Main St", is_approved=True,
        )
        open_all_week(self.restaurant)
        FoodProduct.objects.create(restaurant=self.restaurant, name="Burger", price=Decimal("9.00"))
        Restaurant.objects.create(
            owner=self.owner, name="Hidden Draft", phone="2", address="Back St", is_approved=False,
        )
        self.courier = User.objects.create_user("rider", email="rider@example.com", password="pass", role=User.Role.COURIER)
        self.customer = User.objects.create_user("eater", email="eater@example.com", password="pass", role=User.Role.CUSTOMER)
        profile = Customer.objects.create(user=self.customer, phone="555")
        SavedAddress.objects.create(customer=profile, label="Home", street_address="1 Elm", zone=self.zone, is_default=True)

    # --- navigation -------------------------------------------------------

    def test_customer_sees_only_shopping_links(self):
        self.client.force_login(self.customer)
        response = self.client.get(reverse("orders:restaurant_list"))
        self.assertEqual(nav_labels(response), ["Explore", "Restaurants", "My Orders"])
        self.assertTrue(response.context["show_cart"])

    def test_owner_sees_only_restaurant_tools(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("restaurants:owner_dashboard"))
        self.assertEqual(nav_labels(response), ["My Restaurant", "Kitchen", "Menu", "Opening Hours"])
        self.assertFalse(response.context["show_cart"])

    def test_courier_sees_only_deliveries(self):
        self.client.force_login(self.courier)
        response = self.client.get(reverse("delivery:courier_dashboard"))
        self.assertEqual(nav_labels(response), ["My Deliveries"])
        self.assertFalse(response.context["show_cart"])

    # --- staying in your own area -----------------------------------------

    def test_owner_and_courier_are_sent_to_their_dashboards(self):
        shop_pages = [
            reverse("home"),
            reverse("orders:restaurant_list"),
            reverse("orders:restaurant_menu", args=[self.restaurant.pk]),
            reverse("orders:my_orders"),
            reverse("customers:home"),
            reverse("hub"),
        ]
        for user, dashboard in (
            (self.owner, reverse("restaurants:owner_dashboard")),
            (self.courier, reverse("delivery:courier_dashboard")),
        ):
            self.client.force_login(user)
            for url in shop_pages:
                with self.subTest(user=user.username, url=url):
                    self.assertRedirects(self.client.get(url), dashboard)
        self.assertFalse(Customer.objects.filter(user__in=[self.owner, self.courier]).exists())

    def test_customer_cannot_open_owner_or_courier_pages(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(reverse("restaurants:owner_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("delivery:courier_dashboard")).status_code, 403)
        self.assertRedirects(self.client.get(reverse("hub")), reverse("home"))

    def test_restaurant_list_shows_only_live_restaurants_and_searches(self):
        response = self.client.get(reverse("orders:restaurant_list"))
        self.assertContains(response, "Burger Barn")
        self.assertNotContains(response, "Hidden Draft")
        self.assertContains(self.client.get(reverse("orders:restaurant_list"), {"q": "burger"}), "Burger Barn")
        self.assertNotContains(self.client.get(reverse("orders:restaurant_list"), {"q": "sushi"}), "Burger Barn")

    def test_search_matches_dishes_categories_plurals_and_separate_words(self):
        from restaurants.models import FoodCategory, FoodProduct

        category = FoodCategory.objects.create(restaurant=self.restaurant, name="Drinks")
        dish = FoodProduct.objects.create(
            restaurant=self.restaurant, category=category, name="Lemonade", price=Decimal("2.00"),
        )
        url = reverse("orders:restaurant_list")
        for query in ("burgers", "lemonade", "drinks", "lemonade burger"):
            with self.subTest(query=query):
                self.assertContains(self.client.get(url, {"q": query}), "data-restaurant-card href")
        self.assertNotContains(self.client.get(url, {"q": "lemonade sushi"}), "data-restaurant-card href")

        dish.is_available = False
        dish.save()
        self.assertNotContains(self.client.get(url, {"q": "lemonade"}), "data-restaurant-card href")

    def test_home_search_box_submits_to_the_restaurant_list(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, f'<form action="{reverse("orders:restaurant_list")}" method="get" role="search"')
        self.assertContains(response, 'id="topSearchInput" name="q"')

    def test_owner_dashboard_lists_live_orders(self):
        from orders.models import Order

        Order.objects.create(
            customer=self.customer.customer_profile, restaurant=self.restaurant,
            delivery_address="1 Elm", subtotal=Decimal("9.00"),
        )
        self.client.force_login(self.owner)
        response = self.client.get(reverse("restaurants:owner_dashboard"))
        self.assertEqual(response.context["new_order_count"], 1)
        self.assertContains(response, "Accept in kitchen")


class CustomerAddressTests(TestCase):
    def setUp(self):
        self.zone = DeliveryZone.objects.create(name="Downtown", fee=Decimal("3.00"))

    def signup(self, **overrides):
        data = {
            "username": "newbie",
            "email": "newbie@example.com",
            "role": "CUSTOMER",
            "password1": "A-strong-pass-123",
            "password2": "A-strong-pass-123",
            "phone": "+996 555 000",
            "street_address": "7 Oak Avenue, apt 3",
            "zone": self.zone.pk,
            **overrides,
        }
        return self.client.post(reverse("signup"), data)

    def test_customer_signup_saves_their_address(self):
        response = self.signup()
        self.assertRedirects(response, reverse("home"))
        address = SavedAddress.objects.get(customer__user__username="newbie")
        self.assertEqual(address.street_address, "7 Oak Avenue, apt 3")
        self.assertEqual(address.zone, self.zone)
        self.assertTrue(address.is_default)
        self.assertNotIn("address_prompt_form", self.client.get(reverse("home")).context)

    def test_signup_address_is_preselected_at_checkout(self):
        from orders.models import Order

        owner = User.objects.create_user("chef", email="chef@example.com", password="pass", role=User.Role.OWNER)
        restaurant = Restaurant.objects.create(owner=owner, name="Grill", phone="1", address="Main", is_approved=True)
        open_all_week(restaurant)
        dish = FoodProduct.objects.create(restaurant=restaurant, name="Kebab", price=Decimal("8.00"))

        self.signup()
        self.client.post(reverse("orders:cart_add"), {"product_id": dish.pk})
        page = self.client.get(reverse("orders:checkout"))
        address = SavedAddress.objects.get(customer__user__username="newbie")
        self.assertContains(page, "7 Oak Avenue, apt 3")
        self.assertContains(page, f'value="{address.pk}"')
        self.assertRegex(page.content.decode(), rf'value="{address.pk}"[^>]*checked')
        self.assertContains(page, 'id="newAddressFields"')
        self.assertRegex(page.content.decode(), r'class="[^"]*hidden[^"]*" id="newAddressFields"')

        response = self.client.post(
            reverse("orders:checkout"),
            {"saved_address": address.pk, "payment_method": "COD", "notes": ""},
        )
        self.assertRedirects(response, reverse("orders:my_orders"))
        order = Order.objects.get()
        self.assertEqual(order.delivery_address, "Home: 7 Oak Avenue, apt 3")
        self.assertEqual(order.delivery_fee, Decimal("3.00"))

    def test_customer_signup_requires_an_address(self):
        response = self.signup(street_address="", zone="")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newbie").exists())
        self.assertContains(response, "Tell us where to deliver your food.")

    def test_owner_signup_does_not_need_an_address(self):
        response = self.signup(role="OWNER", street_address="", zone="", phone="")
        self.assertRedirects(response, reverse("restaurants:owner_dashboard"))
        self.assertFalse(Customer.objects.exists())

    def test_customer_without_address_gets_popup_until_they_add_one(self):
        user = User.objects.create_user("old", email="old@example.com", password="pass", role=User.Role.CUSTOMER)
        self.client.force_login(user)
        response = self.client.get(reverse("orders:restaurant_list"))
        self.assertIn("address_prompt_form", response.context)
        self.assertContains(response, "Where should we deliver?")

        response = self.client.post(
            reverse("customers:add_address"),
            {"street_address": "9 Pine St", "zone": self.zone.pk, "next": reverse("orders:restaurant_list")},
        )
        self.assertRedirects(response, reverse("orders:restaurant_list"))
        self.assertTrue(SavedAddress.objects.get(customer__user=user).is_default)
        self.assertNotIn("address_prompt_form", self.client.get(reverse("orders:restaurant_list")).context)

    def test_popup_ignores_offsite_next_url(self):
        user = User.objects.create_user("old", email="old@example.com", password="pass", role=User.Role.CUSTOMER)
        self.client.force_login(user)
        response = self.client.post(
            reverse("customers:add_address"),
            {"street_address": "9 Pine St", "zone": self.zone.pk, "next": "https://evil.example.com/"},
        )
        self.assertRedirects(response, reverse("home"))
