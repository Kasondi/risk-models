from django.contrib import admin
from django.urls import include, path

from core import views as core_views

urlpatterns = [
    path("", core_views.home, name="home"),
    path("life/", include("life.urls")),
    path("pricing/", include("pricing.urls")),
    path("pensions/", include("pensions.urls")),
    path("risk/", include("risk.urls")),
    path("admin/", admin.site.urls),
]
