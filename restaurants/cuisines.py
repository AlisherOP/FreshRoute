"""Cuisine filters used by the quick-filter pills on the home page.

A restaurant belongs to a cuisine when a keyword appears in its name or
description, or in at least three of its dishes (so one brownie on a burger
menu doesn't make it a dessert place, and a side salad doesn't make a Kyrgyz
restaurant a salad bar). A dish belongs to
a cuisine when a keyword appears in its own name or its category name.
"""
import re

CUISINES = [
    # (slug, label, emoji, keywords)
    ("kyrgyz", "Kyrgyz", "🥘", ("kyrgyz", "central asian", "plov", "beshbarmak", "kuurdak", "manty", "lagman",
                               "shorpo", "samsa", "lepyoshka", "boorsok", "kymyz", "oromo", "ashlyan", "shashlyk",
                               "chuchpara", "ganfan", "maksym", "chalap", "kurut", "chak-chak")),
    ("burgers", "Burgers", "🍔", ("burger", "combo")),
    ("pizza", "Pizza", "🍕", ("pizza", "margherita", "pepperoni", "quattro formaggi", "diavola")),
    ("noodles", "Noodles & Ramen", "🍜", ("ramen", "lagman", "noodle", "funchoza", "ashlyan")),
    ("mexican", "Tacos & Mexican", "🌮", ("taco", "burrito", "nachos", "mexican", "elote")),
    ("chicken", "Chicken", "🍗", ("chicken", "wings", "nuggets")),
    ("healthy", "Salads & Bowls", "🥗", ("salad", "bowl", "smoothie", "juice", "healthy", "plant-based")),
    ("desserts", "Desserts & Bakery", "🍰", ("dessert", "cake", "cheesecake", "tiramisu", "brownie", "croissant",
                                            "pastries", "bakery", "baklava", "chak-chak", "cinnamon roll")),
    ("coffee", "Coffee & Tea", "☕", ("coffee", "espresso", "cappuccino", "latte", "matcha", "tea")),
    ("drinks", "Drinks", "🥤", ("drink", "cola", "coca-cola", "fanta", "sprite", "water", "juice", "lemonade", "limonata",
                               "soda", "milkshake", "smoothie", "kymyz", "maksym", "chalap", "kompot", "ayran",
                               "horchata", "kombucha", "jarritos")),
]

MIN_MATCHING_DISHES = 3


def _keyword_in(keyword, text):
    # Short keywords must start a word ("tea" shouldn't match "steak");
    # longer ones may sit inside one ("burger" in "Aliburger", "cheeseburger").
    if len(keyword) <= 4:
        return re.search(r"\b" + re.escape(keyword), text) is not None
    return keyword in text


def _matches(text, keywords):
    return any(_keyword_in(keyword, text) for keyword in keywords)


def dish_cuisines(product):
    text = f"{product.name} {product.category.name if product.category else ''}".lower()
    return [slug for slug, _, _, keywords in CUISINES if _matches(text, keywords)]


def restaurant_cuisines(restaurant, products):
    """`products`: the restaurant's orderable dishes (already loaded)."""
    own_text = f"{restaurant.name} {restaurant.description or ''}".lower()
    dish_names = [p.name.lower() for p in products]
    slugs = []
    for slug, _, _, keywords in CUISINES:
        if _matches(own_text, keywords) or sum(_matches(name, keywords) for name in dish_names) >= MIN_MATCHING_DISHES:
            slugs.append(slug)
    return slugs


def cuisine_pills(restaurants):
    """Pills to show, with how many restaurants each one matches (empty ones hidden)."""
    counts = {slug: 0 for slug, *_ in CUISINES}
    for restaurant in restaurants:
        for slug in restaurant.cuisines:
            counts[slug] += 1
    return [
        {"slug": slug, "label": label, "emoji": emoji, "count": counts[slug]}
        for slug, label, emoji, _ in CUISINES
        if counts[slug]
    ]
