from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts import views as accounts_views
from FreshRoute import views as core_views
from orders import views as orders_views

# Custom Admin Site Branding
admin.site.site_header = "FreshRoute Operations HQ"
admin.site.site_title = "FreshRoute Admin Portal"
admin.site.index_title = "Platform Operations & Management"

urlpatterns = [
    # Active Home Page (Mehrovar's page from orders app)
    path('', orders_views.home, name='home'),

    # Platform Hub & Directory (Renamed from home)
    path('hub/', core_views.hub, name='hub'),

    # Django Administration
    path('admin/', admin.site.urls),

    # Role-based Authentication & Accounts
    path('accounts/', include('accounts.urls')),
    path('accounts/', include('django.contrib.auth.urls')),

    # Domain Portals
    path('customers/', include('customers.urls')),
    path('restaurants/', include('restaurants.urls')),
    path('delivery/', include('delivery.urls')),
    path('dashboard/', include('dashboard.urls', namespace='dashboard')),
    path('', include('orders.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
