"""Fill the demo platform with restaurants that have full, categorised menus.

Safe to run more than once: restaurants, categories and dishes are matched by
name and updated instead of duplicated.

    python manage.py seed_menus
"""
import re
from datetime import time
from decimal import Decimal
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from accounts.models import User
from restaurants.models import FoodCategory, FoodProduct, OpeningHour, Restaurant

DEMO_PASSWORD = "pass1234"

COLA = ("Coca-Cola 0.5L", "80", "Ice-cold classic cola.", True)
COLA_ZERO = ("Coca-Cola Zero 0.5L", "80", "All the taste, zero sugar.", True)
WATER = ("Still Water 0.5L", "48", "", True)
SPARKLING = ("Sparkling Water 0.5L", "60", "", True)

# owner username -> restaurant definition. `hours` is (open, close) for every day.
RESTAURANTS = [
    {
        "owner": ("owner_luca", "Luca", "Romano"),
        "name": "Napoli Wood-Fired Pizza",
        "description": "Neapolitan pizza from a 450°C wood oven, fresh mozzarella and San Marzano tomatoes.",
        "address": "45 Chuy Avenue",
        "phone": "+996555410001",
        "approved": True,
        "hours": (time(11, 0), time(23, 30)),
        "menu": {
            "Pizzas": [
                ("Margherita", "380", "San Marzano tomato, fior di latte, basil, olive oil.", True),
                ("Pepperoni", "460", "Spicy pepperoni, tomato, mozzarella.", False),
                ("Quattro Formaggi", "500", "Mozzarella, gorgonzola, parmesan, fontina.", True),
                ("Diavola", "480", "Spicy salami, chilli oil, tomato, mozzarella.", False),
                ("Funghi e Tartufo", "540", "Wild mushrooms, truffle cream, mozzarella.", True),
            ],
            "Starters": [
                ("Garlic Focaccia", "180", "Rosemary, sea salt, roasted garlic.", True),
                ("Burrata & Tomatoes", "320", "Creamy burrata, heritage tomatoes, pesto.", True),
                ("Arancini (3 pcs)", "260", "Crispy risotto balls with mozzarella.", True),
            ],
            "Desserts": [
                ("Tiramisu", "220", "Espresso-soaked savoiardi, mascarpone cream.", True),
                ("Nutella Pizza", "280", "Warm dough, Nutella, toasted hazelnuts.", True),
            ],
            "Drinks": [COLA, COLA_ZERO, ("San Pellegrino Limonata", "100", "Sparkling Italian lemonade.", True), SPARKLING],
        },
    },
    {
        "owner": ("owner_aida", "Aida", "Toktogulova"),
        "name": "Silk Road Plov House",
        "description": "Home-style Central Asian cooking: plov from a kazan, hand-pulled lagman and fresh lepyoshka.",
        "address": "12 Toktogul Street",
        "phone": "+996555410002",
        "approved": True,
        "hours": (time(9, 0), time(22, 0)),
        "menu": {
            "Plov & Mains": [
                ("Wedding Plov", "340", "Rice, lamb, yellow carrots, chickpeas, cooked in a kazan.", False),
                ("Beshbarmak", "400", "Hand-cut noodles with tender beef and onion broth.", False),
                ("Manty (5 pcs)", "280", "Steamed dumplings with lamb and pumpkin.", False),
                ("Lamb Shashlyk", "380", "Charcoal-grilled lamb skewers with pickled onion.", False),
            ],
            "Soups": [
                ("Lagman", "300", "Hand-pulled noodles, beef and vegetables in a rich broth.", False),
                ("Shorpo", "260", "Clear lamb soup with potatoes and herbs.", False),
            ],
            "Salads": [
                ("Achichuk", "140", "Tomato, onion and chilli salad.", True),
                ("Ashlyan-Fu", "200", "Cold noodles with starch jelly in a tangy broth.", True),
            ],
            "Bread": [
                ("Tandoor Lepyoshka", "60", "Fresh flatbread straight from the tandoor.", True),
                ("Boorsok", "100", "Golden fried dough pieces, a festive classic.", True),
            ],
            "Drinks": [
                COLA,
                ("Green Tea Pot", "80", "Freshly brewed, for sharing.", True),
                ("Kompot", "80", "House-made dried fruit drink.", True),
                ("Ayran", "72", "Chilled salted yoghurt drink.", True),
            ],
        },
    },
    {
        "owner": ("owner_sofia", "Sofia", "Lindqvist"),
        "name": "Green Bowl Kitchen",
        "description": "Colourful bowls, crunchy salads and cold-pressed juices. Mostly plant-based.",
        "address": "8 Manas Avenue",
        "phone": "+996555410003",
        "approved": True,
        "hours": (time(8, 0), time(21, 0)),
        "menu": {
            "Bowls": [
                ("Teriyaki Salmon Bowl", "500", "Salmon, sushi rice, edamame, avocado, sesame.", False),
                ("Falafel Power Bowl", "400", "Falafel, quinoa, hummus, pickled cabbage.", True),
                ("Chicken Burrito Bowl", "440", "Chipotle chicken, black beans, corn, salsa.", False),
            ],
            "Salads": [
                ("Caesar Salad", "340", "Romaine, parmesan, croutons, house Caesar dressing.", False),
                ("Greek Salad", "300", "Feta, olives, cucumber, tomato, oregano.", True),
            ],
            "Smoothies & Juices": [
                ("Green Detox Juice", "180", "Apple, celery, spinach, ginger, lime.", True),
                ("Berry Blast Smoothie", "200", "Strawberry, blueberry, banana, oat milk.", True),
            ],
            "Drinks": [COLA, COLA_ZERO, ("Kombucha", "140", "Raspberry & hibiscus.", True), WATER],
        },
    },
    {
        "owner": ("owner_noah", "Noah", "Bennett"),
        "name": "Sweet Crumb Bakery & Coffee",
        "description": "Specialty coffee, buttery pastries and cakes baked every morning.",
        "address": "3 Erkindik Boulevard",
        "phone": "+996555410004",
        "approved": True,
        "hours": (time(7, 0), time(20, 0)),
        "menu": {
            "Coffee": [
                ("Espresso", "80", "Double shot, single-origin beans.", True),
                ("Cappuccino", "128", "Espresso, steamed milk, silky foam.", True),
                ("Iced Caramel Latte", "160", "Espresso, milk, caramel, ice.", True),
            ],
            "Tea": [
                ("Matcha Latte", "168", "Ceremonial matcha with oat milk.", True),
                ("Earl Grey", "100", "Loose-leaf, bergamot.", True),
            ],
            "Pastries": [
                ("Butter Croissant", "112", "Laminated by hand, 27 layers.", True),
                ("Pain au Chocolat", "128", "Two bars of dark chocolate.", True),
                ("Cinnamon Roll", "140", "Brown sugar, cinnamon, cream-cheese glaze.", True),
            ],
            "Cakes": [
                ("New York Cheesecake", "200", "Baked, with berry compote.", True),
                ("Honey Cake (Medovik)", "192", "Layers of honey sponge and sour cream.", True),
            ],
            "Cold Drinks": [COLA, ("Fresh Orange Juice", "152", "Squeezed to order.", True), WATER],
        },
    },
    {
        "owner": ("owner_mateo", "Mateo", "Garcia"),
        "name": "Taco Fuego",
        "description": "Street tacos, loaded burritos and fresh salsas made in-house.",
        "address": "27 Ibraimov Street",
        "phone": "+996555410005",
        "approved": True,
        "hours": (time(12, 0), time(2, 0)),  # open past midnight
        "menu": {
            "Tacos": [
                ("Al Pastor Taco", "140", "Marinated pork, pineapple, onion, coriander.", False),
                ("Carne Asada Taco", "160", "Grilled steak, salsa verde.", False),
                ("Crispy Fish Taco", "160", "Beer-battered fish, chipotle mayo, slaw.", False),
                ("Mushroom Taco", "128", "Roasted mushrooms, black beans, pickled onion.", True),
            ],
            "Burritos": [
                ("Chicken Burrito", "360", "Chicken, rice, beans, cheese, pico de gallo.", False),
                ("Veggie Burrito", "320", "Grilled peppers, rice, beans, guacamole.", True),
            ],
            "Sides": [
                ("Nachos & Guacamole", "220", "Corn chips, fresh guacamole.", True),
                ("Elote", "140", "Grilled corn, chilli mayo, cotija.", True),
            ],
            "Drinks": [COLA, COLA_ZERO, ("Horchata", "120", "Rice, cinnamon and vanilla.", True), ("Jarritos Mango", "112", "Mexican mango soda.", True)],
        },
    },
    # Already in the demo data but waiting for admin approval: give them menus too.
    {
        "owner": ("owner_kenji", "Kenji", "Watanabe"),
        "name": "Tokyo Ramen Lab",
        "description": "Slow-simmered broths and hand-made noodles.",
        "address": "19 Kievskaya Street",
        "phone": "+996555410006",
        "approved": None,  # leave approval to the admin
        "hours": (time(11, 0), time(23, 0)),
        "menu": {
            "Ramen": [
                ("Tonkotsu Ramen", "440", "18-hour pork bone broth, chashu, ajitama egg.", False),
                ("Spicy Miso Ramen", "460", "Miso broth, chilli, minced pork, corn.", False),
                ("Shoyu Veggie Ramen", "400", "Soy broth, tofu, bok choy, mushrooms.", True),
            ],
            "Small Plates": [
                ("Gyoza (6 pcs)", "240", "Pan-fried pork dumplings.", False),
                ("Edamame", "140", "Sea salt.", True),
            ],
            "Drinks": [COLA, ("Ramune Soda", "120", "Japanese marble soda.", True), ("Iced Green Tea", "100", "", True)],
        },
    },
    {
        "owner": ("owner_amira", "Amira", "Haddad"),
        "name": "Beirut Shawarma & Mezze",
        "description": "Charcoal shawarma, warm pita and Lebanese mezze.",
        "address": "51 Moskovskaya Street",
        "phone": "+996555410007",
        "approved": None,
        "hours": (time(10, 0), time(0, 0)),
        "menu": {
            "Shawarma": [
                ("Chicken Shawarma Wrap", "260", "Garlic toum, pickles, fries inside.", False),
                ("Beef Shawarma Plate", "420", "With rice, salad, tahini.", False),
            ],
            "Mezze": [
                ("Hummus", "180", "With warm pita.", True),
                ("Falafel (6 pcs)", "200", "With tahini sauce.", True),
                ("Tabbouleh", "180", "Parsley, bulgur, lemon, mint.", True),
            ],
            "Desserts": [("Baklava (4 pcs)", "160", "Pistachio, syrup.", True)],
            "Drinks": [COLA, ("Mint Lemonade", "120", "Fresh lemon and mint.", True), ("Ayran", "72", "", True)],
        },
    },
    # Existing demo restaurant: split its mixed "Sides & Drinks" category.
    {
        "owner": ("owner_marco", "Marco", ""),
        "name": "Artisan Burger & Greens",
        "approved": None,
        "hours": None,  # keep the hours it already has
        "menu": {
            "Burgers": [
                ("Classic Cheeseburger", "380", "Beef patty, cheddar, pickles, house sauce.", False),
                ("Crispy Chicken Burger", "360", "Buttermilk chicken, slaw, spicy mayo.", False),
                ("Beyond Veggie Burger", "400", "Plant-based patty, vegan cheese, tomato.", True),
            ],
            "Sides": [
                ("Onion Rings", "160", "Beer-battered.", True),
                ("Sweet Potato Fries", "180", "With smoked paprika aioli.", True),
            ],
            "Drinks": [COLA, COLA_ZERO, ("Vanilla Milkshake", "180", "Thick and creamy.", True), WATER],
            "Desserts": [("Chocolate Brownie", "160", "Warm, with vanilla ice cream.", True)],
        },
    },
]


# ---------------------------------------------------------------------------
# Bishkek restaurants. Names and cuisines are real; dishes and prices are
# typical for Bishkek but are demo data, not the restaurants' actual menus.
# Prices are in som.
# ---------------------------------------------------------------------------
KG_COLA = ("Coca-Cola 0.5L", "90", "Ice-cold classic cola.", True)
KG_TEA = ("Black Tea Pot", "120", "With lemon and sugar, for the whole table.", True)
KYMYZ = ("Kymyz 0.5L", "160", "Fermented mare's milk from the jailoo.", True)
MAKSYM = ("Maksym 0.5L", "70", "Traditional cereal drink, served cold.", True)
CHALAP = ("Chalap 0.5L", "70", "Salted yoghurt drink with sparkling water.", True)

BISHKEK_RESTAURANTS = [
    {
        "owner": ("owner_ali", "Ali", "Asanov"),
        "name": "Aliburger",
        "description": "Bishkek burger spot: juicy beef burgers, crispy chicken and combos made to order.",
        "address": "Chui Avenue, Bishkek",
        "phone": "+996555420001",
        "approved": True,
        "hours": (time(10, 0), time(2, 0)),
        "image": "rest_aliburger",
        "menu": {
            "Burgers": [
                ("Ali Classic Burger", "320", "Beef patty, cheddar, tomato, pickles, house sauce.", False),
                ("Double Cheeseburger", "420", "Two beef patties, double cheddar, onion.", False),
                ("BBQ Bacon Burger", "450", "Beef, crispy beef bacon, onion rings, BBQ sauce.", False),
                ("Spicy Jalapeño Burger", "390", "Beef, pepper jack, jalapeños, chipotle mayo.", False),
                ("Crispy Chicken Burger", "290", "Fried chicken fillet, lettuce, garlic mayo.", False),
            ],
            "Chicken": [
                ("Chicken Strips (5 pcs)", "330", "With honey-mustard dip.", False),
                ("Chicken Wings (8 pcs)", "390", "Buffalo or BBQ glaze.", False),
                ("Chicken Nuggets (9 pcs)", "260", "With sweet chilli sauce.", False),
            ],
            "Combos": [
                ("Classic Combo", "520", "Ali Classic Burger, fries and a cola.", False),
                ("Double Combo", "620", "Double Cheeseburger, fries and a cola.", False),
            ],
            "Sides": [
                ("French Fries", "130", "Crispy and salted.", True),
                ("Cheese Fries", "190", "Fries with melted cheese sauce.", True),
                ("Onion Rings", "170", "Golden and crunchy.", True),
            ],
            "Drinks": [
                KG_COLA,
                ("Fanta 0.5L", "90", "", True),
                ("Sprite 0.5L", "90", "", True),
                ("Chocolate Milkshake", "220", "Thick shake with real ice cream.", True),
                ("Bonaqua Water 0.5L", "60", "", True),
            ],
        },
    },
    {
        "owner": ("owner_nomad", "Bakyt", "Usenov"),
        "name": "Nomad",
        "description": "Kyrgyz cuisine done properly: kuurdak, beshbarmak and fresh tandoor bread.",
        "address": "Erkindik Boulevard, Bishkek",
        "phone": "+996555420002",
        "approved": True,
        "hours": (time(10, 0), time(23, 0)),
        "image": "rest_nomad",
        "menu": {
            "Hot Dishes": [
                ("Kuurdak", "520", "The house favourite: fried lamb, onion and potatoes.", False),
                ("Beshbarmak", "560", "Hand-cut noodles, boiled lamb and onion sauce.", False),
                ("Plov", "380", "Rice with lamb, yellow carrots and garlic.", False),
                ("Manty (5 pcs)", "360", "Steamed dumplings with minced lamb and onion.", False),
                ("Lamb Shashlyk", "450", "Charcoal-grilled lamb skewer with onion.", False),
            ],
            "Soups": [
                ("Shorpo", "340", "Clear lamb broth with potatoes and herbs.", False),
                ("Chuchpara", "300", "Small dumplings in a light broth.", False),
            ],
            "Salads": [
                ("Achichuk", "180", "Tomato, onion and chilli salad.", True),
                ("Funchoza Salad", "220", "Glass noodles with crunchy vegetables.", True),
            ],
            "Bread & Pastry": [
                ("Tandoor Samsa", "120", "Flaky pastry with lamb and onion.", False),
                ("Lepyoshka", "50", "Round bread from the tandoor.", True),
                ("Boorsok", "150", "Fried dough pieces, served with honey.", True),
            ],
            "Drinks": [KYMYZ, MAKSYM, CHALAP, KG_TEA, KG_COLA],
        },
    },
    {
        "owner": ("owner_navat", "Aigul", "Mamatova"),
        "name": "Navat",
        "description": "Kyrgyz national cuisine in a richly decorated setting: classics, grill and kymyz.",
        "address": "Abdrakhmanov Street, Bishkek",
        "phone": "+996555420003",
        "approved": True,
        "hours": (time(9, 0), time(0, 0)),
        "image": "rest_navat",
        "menu": {
            "Kyrgyz Classics": [
                ("Beshbarmak", "590", "Hand-cut noodles, tender meat, onion broth.", False),
                ("Kuurdak", "540", "Fried meat with onion and potatoes.", False),
                ("Oromo", "380", "Steamed rolled dough with meat and pumpkin.", False),
                ("Manty (5 pcs)", "380", "Steamed dumplings, served with sour cream.", False),
            ],
            "Grill": [
                ("Lamb Shashlyk", "480", "Marinated lamb on the charcoal grill.", False),
                ("Chicken Shashlyk", "380", "Juicy chicken thigh skewer.", False),
                ("Lyulya Kebab", "400", "Minced lamb kebab with herbs.", False),
            ],
            "Soups": [
                ("Shorpo", "360", "Rich lamb soup with vegetables.", False),
                ("Lagman", "380", "Hand-pulled noodles with beef and vegetable sauce.", False),
            ],
            "Desserts": [
                ("Chak-Chak", "200", "Honey-glazed fried dough.", True),
                ("Kurut", "120", "Dried salty yoghurt balls.", True),
            ],
            "Drinks": [KYMYZ, MAKSYM, CHALAP, ("Green Tea Pot", "120", "", True), KG_COLA],
        },
    },
    {
        "owner": ("owner_faiza", "Faiza", "Yusupova"),
        "name": "Faiza",
        "description": "Bishkek favourite since 1998. Famous for plov, lagman and manty.",
        "address": "Jibek Jolu Avenue, Bishkek",
        "phone": "+996555420004",
        "approved": True,
        "hours": (time(9, 0), time(22, 0)),
        "image": "rest_faiza",
        "menu": {
            "Plov": [
                ("Faiza Plov", "350", "The signature: rice, beef, carrots and chickpeas.", False),
                ("Plov with Kazy", "450", "Served with slices of horse-meat sausage.", False),
            ],
            "Lagman & Noodles": [
                ("Guiru Lagman", "350", "Hand-pulled noodles with stir-fried beef and vegetables.", False),
                ("Boso Lagman", "360", "Fried lagman noodles, wok style.", False),
                ("Ganfan", "330", "Rice topped with beef and vegetable stir-fry.", False),
            ],
            "Manty & Dumplings": [
                ("Manty (5 pcs)", "330", "Steamed beef and onion dumplings.", False),
                ("Pelmeni", "300", "Boiled meat dumplings with sour cream.", False),
            ],
            "Salads": [
                ("Achichuk", "150", "Tomato, onion and chilli salad.", True),
                ("Ashlyan-Fu", "200", "Cold noodles and starch jelly in tangy broth.", True),
            ],
            "Bread & Samsa": [
                ("Tandoor Samsa", "110", "Flaky pastry with beef and onion.", False),
                ("Lepyoshka", "45", "Fresh round bread from the tandoor.", True),
            ],
            "Drinks": [KG_COLA, KG_TEA, ("Kompot", "80", "House-made fruit drink.", True), ("Ayran", "70", "Chilled yoghurt drink.", True)],
        },
    },
]

RESTAURANTS = BISHKEK_RESTAURANTS + RESTAURANTS


# ---------------------------------------------------------------------------
# Photos. Files live in restaurants/seed_images/ (downloaded once from
# Wikimedia Commons by `manage.py fetch_seed_images`, credits in CREDITS.md).
# ---------------------------------------------------------------------------
SEED_IMAGE_DIR = Path(__file__).resolve().parents[2] / "seed_images"

# Dishes that share one picture (every cola looks the same).
SHARED_DISH_IMAGES = [
    (("coca-cola zero",), "cola-zero"),
    (("coca-cola",), "cola"),
    (("fanta",), "fanta"),
    (("sprite",), "sprite"),
    (("water", "bonaqua"), "water"),
    (("black tea pot", "earl grey"), "black-tea"),
    (("green tea pot", "iced green tea"), "green-tea"),
    (("lepyoshka", "lepyoshka"), "lepyoshka"),
    (("manty",), "manty"),
    (("achichuk",), "achichuk"),
    (("samsa",), "samsa"),
    (("ayran",), "ayran"),
    (("kompot",), "kompot"),
    (("beshbarmak",), "beshbarmak"),
    (("kuurdak",), "kuurdak"),
    (("shorpo",), "shorpo"),
    (("lamb shashlyk",), "lamb-shashlyk"),
    (("onion rings",), "onion-rings"),
    (("ashlyan-fu",), "ashlyan-fu"),
    (("boorsok",), "boorsok"),
    (("kymyz",), "kymyz"),
    (("maksym",), "maksym"),
    (("chalap",), "chalap"),
]

RESTAURANT_IMAGES = {
    "Aliburger": "rest-aliburger",
    "Nomad": "rest-nomad",
    "Navat": "rest-navat",
    "Faiza": "rest-faiza",
    "Napoli Wood-Fired Pizza": "rest-napoli",
    "Silk Road Plov House": "rest-silk-road",
    "Green Bowl Kitchen": "rest-green-bowl",
    "Sweet Crumb Bakery & Coffee": "rest-sweet-crumb",
    "Taco Fuego": "rest-taco-fuego",
    "Tokyo Ramen Lab": "rest-tokyo-ramen",
    "Beirut Shawarma & Mezze": "rest-beirut",
    "Artisan Burger & Greens": "rest-artisan-burger",
}


FALLBACK_PHOTOS = [
    ("bacon", "bbq-bacon-burger"),
    ("mushroom", "beyond-veggie-burger"),
    ("burger", "classic-cheeseburger"),
    ("fries", "french-fries"),
    ("pizza", "margherita"),
    ("salad", "greek-salad"),
    ("plov", "plov"),
]


def dish_image_key(name):
    lower = name.lower()
    for words, key in SHARED_DISH_IMAGES:
        if any(word in lower for word in words):
            return key
    # Drop "(5 pcs)" and sizes like "0.5L" so the key describes the dish itself.
    cleaned = re.sub(r"\(.*?\)|\b\d+(\.\d+)?\s*l\b", "", lower)
    return slugify(cleaned)


def seed_image_path(key):
    path = SEED_IMAGE_DIR / f"{key}.jpg"
    return path if path.exists() else None


DRINK_WORDS = ("cola", "coke", "soda", "drink", "juice", "water", "lemonade", "shake", "tea", "coffee", "sprite", "fanta")


class Command(BaseCommand):
    help = "Add demo restaurants with full menus organised into categories."

    @transaction.atomic
    def handle(self, *args, **options):
        for spec in RESTAURANTS:
            restaurant, created = self._restaurant(spec)
            self._split_mixed_categories(restaurant)
            dish_count = self._menu(restaurant, spec["menu"])
            status = "created" if created else "updated"
            self.stdout.write(f"{status:>7}  {restaurant.name}: {restaurant.categories.count()} categories, {dish_count} dishes")
        self.stdout.write(self.style.SUCCESS(f"Done. New owner accounts use the password '{DEMO_PASSWORD}'."))

    def _owner(self, username, first, last):
        owner, created = User.objects.get_or_create(
            username=username,
            defaults={"email": f"{username}@freshroute.local", "role": User.Role.OWNER, "first_name": first, "last_name": last},
        )
        if created:
            owner.set_password(DEMO_PASSWORD)
            owner.save(update_fields=["password"])
        return owner

    def _restaurant(self, spec):
        existing = Restaurant.objects.filter(name=spec["name"]).first()
        if existing:
            restaurant, created = existing, False
        else:
            restaurant = Restaurant.objects.create(
                owner=self._owner(*spec["owner"]),
                name=spec["name"],
                description=spec.get("description", ""),
                address=spec.get("address", ""),
                phone=spec.get("phone", ""),
                is_approved=bool(spec.get("approved")),
                is_active=True,
            )
            created = True
        if not existing or not restaurant.description:
            restaurant.description = spec.get("description") or restaurant.description
            restaurant.save(update_fields=["description"])

        self._attach_image(restaurant, RESTAURANT_IMAGES.get(restaurant.name))

        hours = spec.get("hours")
        if hours and (created or not restaurant.opening_hours.exists()):
            for day, _ in OpeningHour.DayOfWeek.choices:
                OpeningHour.objects.update_or_create(
                    restaurant=restaurant, day_of_week=day,
                    defaults={"open_time": hours[0], "close_time": hours[1], "is_closed": False},
                )
        return restaurant, created

    def _attach_image(self, obj, key):
        """Give a dish/restaurant its seed photo, unless it already has one."""
        path = seed_image_path(key) if key else None
        if not path or obj.image:
            return
        with path.open("rb") as handle:
            obj.image.save(path.name, File(handle), save=True)

    def _category(self, restaurant, name):
        category = FoodCategory.objects.filter(restaurant=restaurant, name__iexact=name).first()
        if category:
            return category
        return FoodCategory.objects.create(restaurant=restaurant, name=name, position=restaurant.categories.count())

    def _split_mixed_categories(self, restaurant):
        """Move dishes out of an "X & Drinks" category into proper ones."""
        for mixed in restaurant.categories.filter(name__icontains="& drinks"):
            other_name = mixed.name.split("&")[0].strip() or "Sides"
            for product in mixed.products.all():
                is_drink = any(word in product.name.lower() for word in DRINK_WORDS)
                product.category = self._category(restaurant, "Drinks" if is_drink else other_name)
                product.save(update_fields=["category"])
            mixed.delete()

    def _menu(self, restaurant, menu):
        for position, (category_name, dishes) in enumerate(menu.items()):
            category = self._category(restaurant, category_name)
            if category.position != position:
                category.position = position
                category.save(update_fields=["position"])
            for name, price, description, vegetarian in dishes:
                product, _ = FoodProduct.objects.update_or_create(
                    restaurant=restaurant,
                    name=name,
                    defaults={
                        "category": category,
                        "price": Decimal(price),
                        "description": description,
                        "is_vegetarian": vegetarian,
                        "is_available": True,
                        "is_archived": False,
                    },
                )
                self._attach_image(product, dish_image_key(name))
        # Older dishes in this restaurant that aren't in the list above: use a
        # photo of the same kind of food.
        for product in restaurant.products.filter(is_archived=False, image=""):
            key = dish_image_key(product.name)
            if not seed_image_path(key):
                lower = product.name.lower()
                key = next((photo for word, photo in FALLBACK_PHOTOS if word in lower), None)
            self._attach_image(product, key)

        # Categories the seed doesn't know about (e.g. ones the owner made) go after ours.
        extra = restaurant.categories.exclude(name__in=list(menu)).order_by("position", "name")
        for offset, category in enumerate(extra, start=len(menu)):
            if category.position != offset:
                category.position = offset
                category.save(update_fields=["position"])
        return restaurant.products.filter(is_archived=False).count()
