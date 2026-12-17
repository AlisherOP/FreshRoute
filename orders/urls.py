from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path(
        "restaurants/<int:restaurant_id>/orders/",
        views.incoming_orders,
        name="incoming_orders",
    ),
    path(
        "restaurants/<int:restaurant_id>/orders/<int:order_id>/status/",
        views.change_order_status,
        name="change_order_status",
    ),
    path("menu/", views.restaurant_list, name="restaurant_list"),
    path("menu/<int:restaurant_id>/",views.restaurant_menu, name="restaurant_menu"),
    path("cart/add/", views.cart_add, name="cart_add"),
    path("cart/update/", views.cart_update, name="cart_update"),
    path("checkout/", views.checkout, name="checkout"),
    path("my-orders/", views.my_orders, name="my_orders"),
    path("my-orders/<int:order_id>/cancel/", views.cancel_order, name="cancel_order"),
    path("my-orders/<int:order_id>/review/", views.leave_review, name="leave_review"),
    path(
        "",
        views.home,
        name="home",
    ),
]
