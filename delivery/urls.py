from django.urls import path

from . import views

app_name = "delivery"

urlpatterns = [
    path("", views.courier_dashboard, name="courier_dashboard"),
    path("orders/<int:order_id>/claim/", views.claim_order, name="claim_order"),
    path("orders/<int:order_id>/advance/", views.advance_delivery, name="advance_delivery"),
]
