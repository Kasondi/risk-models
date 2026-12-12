from django.urls import path

from . import views

app_name = "pensions"
urlpatterns = [
    path("", views.valuation, name="valuation"),
    path("members/<int:pk>/delete/", views.delete_member, name="delete_member"),
]
