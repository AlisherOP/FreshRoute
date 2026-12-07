from types import SimpleNamespace

from django.test import SimpleTestCase

from restaurants.cuisines import dish_cuisines, restaurant_cuisines


def dish(name, category=None):
    return SimpleNamespace(name=name, category=SimpleNamespace(name=category) if category else None)


def restaurant(name, description=""):
    return SimpleNamespace(name=name, description=description)


class CuisineFilterTests(SimpleTestCase):
    def test_dishes_are_tagged_by_name_and_category(self):
        self.assertEqual(dish_cuisines(dish("Kuurdak", "Hot Dishes")), ["kyrgyz"])
        self.assertIn("burgers", dish_cuisines(dish("Classic Combo", "Combos")))
        self.assertIn("drinks", dish_cuisines(dish("Black Tea Pot", "Drinks")))
        self.assertNotIn("desserts", dish_cuisines(dish("Tandoor Samsa", "Bread & Pastry")))
        self.assertNotIn("coffee", dish_cuisines(dish("Steak Bowl", "Mains")))  # "tea" inside "steak"

    def test_one_side_dish_does_not_change_a_restaurants_cuisine(self):
        menu = [dish("Kuurdak"), dish("Beshbarmak"), dish("Achichuk Salad"), dish("Chocolate Brownie")]
        tags = restaurant_cuisines(restaurant("Nomad", "Kyrgyz cuisine"), menu)
        self.assertIn("kyrgyz", tags)
        self.assertNotIn("healthy", tags)
        self.assertNotIn("desserts", tags)

    def test_three_matching_dishes_are_enough(self):
        menu = [dish("Chicken Wings"), dish("Chicken Nuggets"), dish("Chicken Strips"), dish("Cheeseburger")]
        tags = restaurant_cuisines(restaurant("Aliburger"), menu)
        self.assertEqual(tags, ["burgers", "chicken"])
