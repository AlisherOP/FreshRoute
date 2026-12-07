from decimal import Decimal

from restaurants.models import FoodProduct

SESSION_KEY = "cart"
MAX_QTY = 50


class CartRestaurantConflict(Exception):
    """Raised when adding a dish from a different restaurant than the one already in the cart."""


def orderable_products():
    return FoodProduct.objects.filter(
        is_available=True,
        is_archived=False,
        restaurant__is_approved=True,
        restaurant__is_active=True,
    ).select_related("restaurant")


class Cart:
    """Session-backed cart holding {product_id: quantity} for a single restaurant."""

    def __init__(self, request):
        self.session = request.session
        raw = self.session.get(SESSION_KEY, {})
        self.items = {str(k): int(v) for k, v in raw.items() if int(v) > 0}
        self._lines = None

    def _save(self):
        self.session[SESSION_KEY] = self.items
        self.session.modified = True
        self._lines = None

    def add(self, product, quantity=1, replace=False):
        current = self.restaurant
        if current and current.pk != product.restaurant_id:
            if not replace:
                raise CartRestaurantConflict(current.name)
            self.items = {}
        key = str(product.pk)
        self.items[key] = min(self.items.get(key, 0) + quantity, MAX_QTY)
        self._save()

    def set_quantity(self, product_id, quantity):
        key = str(product_id)
        if quantity <= 0:
            self.items.pop(key, None)
        elif key in self.items:
            self.items[key] = min(quantity, MAX_QTY)
        self._save()

    def clear(self):
        self.items = {}
        self._save()

    @property
    def lines(self):
        if self._lines is None:
            products = orderable_products().filter(pk__in=self.items.keys())
            self._lines = [
                {
                    "product": p,
                    "quantity": self.items[str(p.pk)],
                    "line_total": p.price * self.items[str(p.pk)],
                }
                for p in sorted(products, key=lambda p: p.name)
            ]
        return self._lines

    @property
    def restaurant(self):
        lines = self.lines
        return lines[0]["product"].restaurant if lines else None

    @property
    def count(self):
        return sum(line["quantity"] for line in self.lines)

    @property
    def subtotal(self):
        return sum((line["line_total"] for line in self.lines), Decimal("0.00"))

    def __bool__(self):
        return bool(self.lines)

    def as_dict(self):
        restaurant = self.restaurant
        return {
            "restaurant": {"id": restaurant.pk, "name": restaurant.name} if restaurant else None,
            "count": self.count,
            "subtotal": f"{self.subtotal:.2f}",
            "items": [
                {
                    "id": line["product"].pk,
                    "name": line["product"].name,
                    "price": f"{line['product'].price:.2f}",
                    "quantity": line["quantity"],
                    "line_total": f"{line['line_total']:.2f}",
                    "image": line["product"].image.url if line["product"].image else "",
                }
                for line in self.lines
            ],
        }
