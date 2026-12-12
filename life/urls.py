from django.urls import path

from . import views

app_name = "life"
urlpatterns = [
    path("", views.quote, name="quote"),
    path("table/", views.table, name="table"),
]
