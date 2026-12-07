from django.urls import path

from . import views

app_name = "restaurants"

urlpatterns = [
    path("", views.owner_dashboard, name="owner_dashboard"),
    path("dashboard/", views.owner_dashboard, name="owner_dashboard_alias"),
    path("<int:restaurant_id>/menu/", views.menu_list, name="menu_list"),
    path("<int:restaurant_id>/menu/add/", views.product_add, name="product_add"),
    path("<int:restaurant_id>/categories/add/", views.category_add, name="category_add"),
    path(
        "<int:restaurant_id>/categories/<int:category_id>/rename/",
        views.category_rename,
        name="category_rename",
    ),
    path(
        "<int:restaurant_id>/categories/<int:category_id>/delete/",
        views.category_delete,
        name="category_delete",
    ),
    path(
        "<int:restaurant_id>/categories/<int:category_id>/move/",
        views.category_move,
        name="category_move",
    ),
    path(
        "<int:restaurant_id>/opening-hours/",
        views.opening_hours_edit,
        name="opening_hours",
    ),
    path(
        "<int:restaurant_id>/menu/<int:product_id>/edit/",
        views.product_edit,
        name="product_edit",
    ),
    path(
        "<int:restaurant_id>/menu/<int:product_id>/availability/",
        views.product_toggle_availability,
        name="product_toggle_availability",
    ),
]
