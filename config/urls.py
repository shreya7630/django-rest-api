from django.contrib import admin
from django.urls import path, include

from .views import api_home

urlpatterns = [
    path('', api_home, name='api-home'),
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/', api_home, name='api-home-alt'),
    path('api/', include('shop.urls')),
]
