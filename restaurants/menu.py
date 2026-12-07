# Material icon shown for a dish without a photo, picked from its category name.
CATEGORY_ICONS = (
    (("drink", "beverage", "juice", "soda", "lemonade", "smoothie", "shake"), "local_bar"),
    (("coffee", "tea"), "local_cafe"),
    (("dessert", "cake", "sweet", "pastr", "bakery", "ice cream"), "cake"),
    (("salad", "bowl", "vegan", "green"), "eco"),
    (("soup", "ramen", "noodle"), "ramen_dining"),
    (("pizza",), "local_pizza"),
    (("taco", "burrito", "mexican"), "local_dining"),
    (("bread", "naan", "flatbread"), "bakery_dining"),
    (("side", "fries", "starter", "snack", "mezze"), "tapas"),
    (("sushi", "roll"), "set_meal"),
    (("breakfast",), "egg_alt"),
)


def category_icon(name):
    name = (name or "").lower()
    for keywords, icon in CATEGORY_ICONS:
        if any(word in name for word in keywords):
            return icon
    return "lunch_dining"


def menu_sections(restaurant, products):
    """Group products under their category, in the owner's chosen order.

    Dishes without a category are collected in a final section (``category`` is None).
    """
    sections = [
        {"category": c, "products": [], "icon": category_icon(c.name)}
        for c in restaurant.categories.all()
    ]
    by_id = {section["category"].pk: section for section in sections}
    loose = []
    for product in products:
        section = by_id.get(product.category_id)
        (section["products"] if section else loose).append(product)
    if loose:
        sections.append({"category": None, "products": loose, "icon": "lunch_dining"})
    return sections
