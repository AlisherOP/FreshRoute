from django.urls import path
from . import views

app_name = "customers"

urlpatterns = [
    path("", views.profile_and_addresses, name="home"),
    path("address/add/", views.add_address, name="add_address"),
]
