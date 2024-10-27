
from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),
    path("post", views.new_post, name="new_post"),
    path("user/<int:user_id>", views.user_page, name="user"),
    path("<int:user_id>", views.redirect_user, name="redirect"),

    # API Routes
    path("posts/<str:mode>", views.feed, name="feed"),
    path("posts/user/<int:user_id>", views.user_posts, name="user_posts"),
    path("posts/manage/<int:post_id>/<int:user_id>",
         views.manage_post, name="manage"),
    path("post/get/<int:post_id>", views.get_one_post, name="get")
]
