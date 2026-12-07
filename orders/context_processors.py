from .cart import Cart


def cart(request):
    user = getattr(request, "user", None)
    can_order = user is not None and (
        not user.is_authenticated or getattr(user, "role", None) == "CUSTOMER"
    )
    if not can_order or not hasattr(request, "session"):
        return {"show_cart": False}
    return {"show_cart": True, "cart_state": Cart(request).as_dict()}
