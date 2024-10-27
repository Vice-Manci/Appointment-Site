from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect, HttpResponse
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt

import json

from .models import User, Post, Follow
from .utils import JSONResponse


def index(request, **kwargs):
    args = {
        "posts": Post.objects.all(),
        "message": kwargs,
    }
    return render(request, "network/index.html", args)


def feed(request, mode):
    # Filter the feed
    if mode == "featured":
        posts = Post.objects.all()
    elif mode == "following" and request.user.is_authenticated:
        # See who are the followers
        follow_list_query = Follow.objects.filter(follower=request.user)
        user_list = [follow.user for follow in follow_list_query]
        follow_list = [user.id for user in user_list]

        if not follow_list:
            response = {
                "showing": 1,
                "count": 1,
                "next": None,
                "previous": None,
                "posts": [
                    {
                        "id": "0",
                        "author": "admin",
                        "author_id": "1",
                        "time_posted": "Now",
                        "body": "You haven't followed anyone yet. Try following me!",
                    },
                ]
            }

            return JsonResponse(response, safe=False)
        posts = Post.objects.filter(author__in=follow_list)

    return JsonResponse(JSONResponse(request, posts, mode=mode), safe=False)


def user_posts(request, user_id):
    try:
        posts = Post.objects.filter(author=user_id)
        return JsonResponse(JSONResponse(request, posts), safe=False)
    except Post.DoesNotExist:
        print(404)


def manage_post(request, post_id, user_id):
    if user_id == request.user.id:
        try:
            post = Post.objects.get(id=post_id)
            user = User.objects.get(id=user_id)
        except Post.DoesNotExist:
            return JsonResponse({"error": "Post not found."}, status=404)
        except User.DoesNotExist:
            return JsonResponse({"error": "User not found."}, status=404)

        if request.method == "POST":
            data = json.loads(request.body)
            action = data.get("action")
            if action == "EDIT" and request.user.id == post.author.id:
                try:
                    body = data.get("body", "").strip()

                    if not body:
                        return JsonResponse({"error": "Body cannot be blank."}, status=400)
                    else:
                        post.body = body
                        post.save()
                        return HttpResponse(status=204)
                except Exception as e:
                    return JsonResponse({"error": str(e)}, status=400)

            elif action == "LIKE":
                if post.like.filter(username=user.username).exists():
                    post.like.remove(user)
                else:
                    post.like.add(user)

                return HttpResponse(status=204)

            else:
                return JsonResponse({"error": "Unauthorized."}, status=400)


def user_page(request, user_id):
    try:
        user = User.objects.get(id=user_id)
        followers = Follow.objects.filter(user=user_id)
        follows = Follow.objects.filter(follower=user_id)
    except User.DoesNotExist or Follow.DoesNotExist:
        messages.error(request, "That user doesn't exist.")
        return HttpResponseRedirect(reverse("index"))
    follow = False
    # Check if current user is following the page of the requested user
    for follower in followers:
        follower = str(follower)
        follower_user = []
        for letter in follower:
            if letter == " ":
                break
            follower_user.append(letter)
        follower_user = ''.join(follower_user)
        print(f"{follower_user} is equal to {request.user}?")
        if follower_user == str(request.user):
            print("Yes")
            follow = True
            break

    if request.POST:
        action = request.POST["action"]

        if action == "follow":
            try:
                follow = Follow.objects.create(
                    follower=request.user, user=user)
                return HttpResponseRedirect(reverse("user", kwargs={"user_id": user_id}))
            except Exception as e:
                print(f"An error ocurred: {e}")
        else:
            try:
                follow = Follow.objects.get(follower=request.user, user=user)
                follow.delete()
                messages.success(
                    request,
                    f"You have succesfully unfollowed {user.username}!")
                return HttpResponseRedirect(reverse("user", kwargs={"user_id": user_id}))
            except Exception as e:
                print(f"An error ocurred: {e}")
    args = {
        "user_page": user,
        "followers": followers,
        "follows": follows,
        "follow": follow,
    }
    return render(request, "network/user.html", args)


def login_view(request):
    if request.method == "POST":
        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "network/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "network/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "network/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "network/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "network/register.html")


@ login_required
def new_post(request):
    if request.method == "POST":
        body = request.POST["body"]
        author = request.user

        if not body:
            print("hello")
            messages.error(request, "You can't post a blank text!")
            return redirect("index")
        try:
            post = Post.objects.create(body=body, author=author)
            post.save()
        except IntegrityError:
            return render(request, "network/new_post.html", {
                "message": "Message too long (?)"
            })
        return HttpResponseRedirect(reverse("index"))
    else:
        return HttpResponseRedirect(reverse("index"))


# I was lazy sorryy
def redirect_user(request, user_id):
    return HttpResponseRedirect(reverse("user", kwargs={'user_id': user_id}))


def get_one_post(request, post_id):
    try:
        post = Post.objects.filter(id=post_id)
        print(post)
        return JsonResponse(JSONResponse(request, post), safe=False)
    except Post.DoesNotExist:
        messages.error(request, "The post does not exist.")
        return redirect("index")
