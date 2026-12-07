"""One place that decides what each kind of user sees.

Customers get the marketplace, owners get their restaurant tools, couriers get
their deliveries, and staff can reach everything.
"""
from django.urls import reverse


def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def role_of(user):
    if not user.is_authenticated:
        return "ANONYMOUS"
    if is_admin(user):
        return "ADMIN"
    return getattr(user, "role", "") or "CUSTOMER"


def role_home_url(user):
    """Where a user lands after logging in, or when they open a page that isn't for them."""
    role = role_of(user)
    if role == "ADMIN":
        return reverse("admin:index")
    if role == "OWNER":
        return reverse("restaurants:owner_dashboard")
    if role == "COURIER":
        return reverse("delivery:courier_dashboard")
    return reverse("home")


def account_url(user):
    """Target of the avatar button in the header."""
    role = role_of(user)
    if role in ("OWNER", "COURIER", "ADMIN"):
        return role_home_url(user)
    return reverse("customers:home")


def _link(label, url, icon, exact=False):
    return {"label": label, "url": url, "icon": icon, "exact": exact, "active": False}


def _owner_restaurant(user):
    from restaurants.models import Restaurant

    return Restaurant.objects.filter(owner=user).order_by("name").only("pk").first()


def nav_links(user):
    role = role_of(user)
    explore = _link("Explore", reverse("home"), "explore", exact=True)
    browse = _link("Restaurants", reverse("orders:restaurant_list"), "storefront")

    if role == "ANONYMOUS":
        return [explore, browse, _link("Platform Hub", reverse("hub"), "hub")]

    if role == "CUSTOMER":
        return [explore, browse, _link("My Orders", reverse("orders:my_orders"), "receipt_long")]

    if role == "OWNER":
        links = [_link("My Restaurant", reverse("restaurants:owner_dashboard"), "storefront", exact=True)]
        restaurant = _owner_restaurant(user)
        if restaurant:
            links += [
                _link("Kitchen", reverse("orders:incoming_orders", args=[restaurant.pk]), "skillet"),
                _link("Menu", reverse("restaurants:menu_list", args=[restaurant.pk]), "menu_book"),
                _link("Opening Hours", reverse("restaurants:opening_hours", args=[restaurant.pk]), "schedule"),
            ]
        return links

    if role == "COURIER":
        return [_link("My Deliveries", reverse("delivery:courier_dashboard"), "two_wheeler", exact=True)]

    # Staff: everything.
    return [
        explore,
        browse,
        _link("Owners", reverse("restaurants:owner_dashboard"), "storefront", exact=True),
        _link("Couriers", reverse("delivery:courier_dashboard"), "two_wheeler", exact=True),
        _link("Platform Hub", reverse("hub"), "hub"),
        _link("Ops HQ", reverse("dashboard:ops_dashboard"), "monitoring"),
        _link("Admin", reverse("admin:index"), "admin_panel_settings"),
    ]


def mark_active(links, path):
    """Highlight the link whose URL best matches the current page."""
    best, best_len = None, -1
    for link in links:
        url = link["url"]
        matches = path == url if link["exact"] else path.startswith(url)
        if matches and len(url) > best_len:
            best, best_len = link, len(url)
    if best:
        best["active"] = True
    return links
