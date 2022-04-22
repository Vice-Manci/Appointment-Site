from django.urls import path

from . import views, util

urlpatterns = [
    path("", views.index, name="index"),
    path("wiki/<str:entry>", views.entries, name="entry"),
    path("search/", views.search, name="search"),
    path("random/", views.random_page, name="index"),
    path("edit/<str:entry>", views.edit, name="edit"),
    path("new/", views.new, name="new")
]

handler404 = 'encyclopedia.views.error_404_view'
