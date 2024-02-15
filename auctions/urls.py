from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("accounts/login/", views.accounts, name="accounts"),
    path("add-auction", views.add_auction, name="add_auction"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("media/", views.media, name="media"),
    path("category/<slug:slug>/", views.category, name="category"),
    path("category", views.categories, name="categories"),
    path("<int:listing_id>", views.listing, name="listing"),
    path("watchlist/", views.watchlist, name="watchlist"),
    path("add_watchlist/<int:listing_id>/",
         views.watchlist_add, name="watchlist_add"),
    path("remove_watchlist/<int:listing_id>/",
         views.watchlist_remove, name="watchlist_remove"),
    path("bids/<int:listing_id>/", views.bids_view, name="bids_view"),
    path("register", views.register, name="register"),
    path("deleted", views.listing_deleted, name="listing_deleted"),
    path("winner/<int:listing_id>/", views.winner, name="winner"),
]
