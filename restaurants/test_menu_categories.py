import os
import shutil
import tempfile
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from orders.test_checkout_flow import open_all_week
from restaurants.models import FoodCategory, FoodProduct, Restaurant


class OwnerCategoryTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("chef", email="chef@example.com", password="pass", role=User.Role.OWNER)
        self.restaurant = Restaurant.objects.create(
            owner=self.owner, name="Burger Barn", phone="1", address="Main", is_approved=True,
        )
        open_all_week(self.restaurant)
        self.client.force_login(self.owner)

    def url(self, name, **kwargs):
        return reverse(f"restaurants:{name}", kwargs={"restaurant_id": self.restaurant.pk, **kwargs})

    def add_category(self, name):
        return self.client.post(self.url("category_add"), {"name": name})

    def test_owner_creates_renames_and_orders_categories(self):
        for name in ("Burgers", "Drinks", "Desserts"):
            self.assertRedirects(self.add_category(name), self.url("menu_list"))
        self.assertEqual([c.name for c in self.restaurant.categories.all()], ["Burgers", "Drinks", "Desserts"])

        desserts = FoodCategory.objects.get(name="Desserts")
        self.client.post(self.url("category_move", category_id=desserts.pk), {"direction": "up"})
        self.assertEqual([c.name for c in self.restaurant.categories.all()], ["Burgers", "Desserts", "Drinks"])

        self.client.post(self.url("category_rename", category_id=desserts.pk), {"name": "Sweets"})
        desserts.refresh_from_db()
        self.assertEqual(desserts.name, "Sweets")

    def test_duplicate_category_names_are_rejected(self):
        self.add_category("Drinks")
        self.add_category("  drinks ")
        self.assertEqual(self.restaurant.categories.count(), 1)

    def test_category_with_dishes_cannot_be_deleted(self):
        self.add_category("Drinks")
        drinks = FoodCategory.objects.get(name="Drinks")
        FoodProduct.objects.create(restaurant=self.restaurant, category=drinks, name="Cola", price=Decimal("2"))
        self.client.post(self.url("category_delete", category_id=drinks.pk))
        self.assertTrue(FoodCategory.objects.filter(pk=drinks.pk).exists())

        empty = FoodCategory.objects.create(restaurant=self.restaurant, name="Empty", position=1)
        self.client.post(self.url("category_delete", category_id=empty.pk))
        self.assertFalse(FoodCategory.objects.filter(pk=empty.pk).exists())

    def test_dish_must_have_a_category(self):
        response = self.client.post(self.url("product_add"), {"name": "Cola", "price": "2.00"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(FoodProduct.objects.exists())
        self.assertContains(response, "Choose a category for this dish")

    def test_dish_form_can_create_a_new_category(self):
        response = self.client.post(self.url("product_add"), {"name": "Cola", "price": "2.00", "new_category": "Drinks"})
        self.assertRedirects(response, self.url("menu_list"))
        cola = FoodProduct.objects.get(name="Cola")
        self.assertEqual(cola.category.name, "Drinks")
        self.assertEqual(cola.category.restaurant, self.restaurant)

        # Typing an existing name reuses that category instead of duplicating it.
        self.client.post(self.url("product_add"), {"name": "Fanta", "price": "2.00", "new_category": "drinks"})
        self.assertEqual(self.restaurant.categories.count(), 1)
        self.assertEqual(FoodProduct.objects.get(name="Fanta").category, cola.category)

    def test_other_owners_cannot_touch_my_categories(self):
        self.add_category("Drinks")
        drinks = FoodCategory.objects.get(name="Drinks")
        intruder = User.objects.create_user("rival", email="rival@example.com", password="pass", role=User.Role.OWNER)
        self.client.force_login(intruder)
        self.assertEqual(self.client.post(self.url("category_add"), {"name": "Hacked"}).status_code, 404)
        self.assertEqual(self.client.post(self.url("category_delete", category_id=drinks.pk)).status_code, 404)

    def test_customer_menu_is_grouped_by_category_in_order(self):
        mains = FoodCategory.objects.create(restaurant=self.restaurant, name="Mains", position=0)
        drinks = FoodCategory.objects.create(restaurant=self.restaurant, name="Drinks", position=1)
        FoodCategory.objects.create(restaurant=self.restaurant, name="Zebra Specials", position=2)
        FoodProduct.objects.create(restaurant=self.restaurant, category=drinks, name="Cola", price=Decimal("2"))
        FoodProduct.objects.create(restaurant=self.restaurant, category=mains, name="Burger", price=Decimal("9"))

        self.client.logout()
        response = self.client.get(reverse("orders:restaurant_menu", args=[self.restaurant.pk]))
        sections = response.context["sections"]
        self.assertEqual([s["category"].name for s in sections], ["Mains", "Drinks"])
        self.assertEqual([p.name for p in sections[1]["products"]], ["Cola"])
        self.assertNotContains(response, "Zebra Specials")


class SeedMenusTests(TestCase):
    def setUp(self):
        # Seeding copies photos into MEDIA_ROOT; keep them out of the real media folder.
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        override = override_settings(MEDIA_ROOT=self.media)
        override.enable()
        self.addCleanup(override.disable)

    def seed(self):
        with open(os.devnull, "w") as quiet:
            call_command("seed_menus", stdout=quiet)

    def test_seed_is_repeatable_and_puts_every_dish_in_a_category(self):
        self.seed()
        counts = (Restaurant.objects.count(), FoodCategory.objects.count(), FoodProduct.objects.count())
        self.seed()
        self.assertEqual(counts, (Restaurant.objects.count(), FoodCategory.objects.count(), FoodProduct.objects.count()))
        self.assertFalse(FoodProduct.objects.filter(category__isnull=True).exists())
        self.assertTrue(FoodProduct.objects.filter(name__icontains="cola", category__name="Drinks").exists())

    def test_bishkek_restaurants_have_photos_and_som_prices(self):
        self.seed()
        for name in ("Aliburger", "Nomad", "Navat", "Faiza"):
            restaurant = Restaurant.objects.get(name=name)
            self.assertTrue(restaurant.is_approved)
            self.assertTrue(restaurant.image, f"{name} has no photo")
            self.assertFalse(restaurant.products.filter(image="").exists(), f"{name} has dishes without photos")
        kuurdak = FoodProduct.objects.get(restaurant__name="Nomad", name="Kuurdak")
        self.assertEqual(kuurdak.price, Decimal("520"))
