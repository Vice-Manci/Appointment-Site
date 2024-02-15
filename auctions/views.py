from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponseRedirect
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.contrib.auth.decorators import login_required


from .models import User, listings, Category, comments, Bids
from .forms import *


def index(request):
    # Bugfix that ensures that the image is fetching correctly
    imageURL = str(listings.get_image)

    args = {
        "listings": listings.objects.all(),
        "listing.image": imageURL,
        "category": Category.objects.all()
    }

    return render(request, "auctions/index.html", args)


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
            return render(request, "auctions/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "auctions/login.html")


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]

        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Passwords must match."
            })

        if len(password) < 8:
            return render(request, "auctions/register.html", {
                "message": "Password must be at least 8 characters."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(
                username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))

    else:
        return render(request, "auctions/register.html")


# Page that renders the listing itself
def listing(request, listing_id):
    try:
        listing = listings.objects.get(pk=listing_id)
    except listings.DoesNotExist:
        return HttpResponseRedirect(reverse("listing_deleted"))

    # Check if the listing has ended
    if timezone.now() > listing.end_time or listing.ended == True:
        # Redirect the user to the winner page
        return HttpResponseRedirect(reverse("winner", args=[listing_id]))

    user = request.user
    is_watched = False
    if user.is_authenticated:
        is_watched = user.watchlist.filter(id=listing.id).exists()

    # If request = POST, then is a comment, and it saves it into the database
    if request.method == 'POST':
        form = add_comment(data=request.POST, user=request.user)
        if form.is_valid():
            new_comment = form.save(commit=False)
            new_comment.user = request.user
            new_comment.listing_id = listing_id
            new_comment.save()
            return HttpResponseRedirect(request.path_info)
    # Else, this will render the actual form to create a comment
    else:
        form = add_comment(user=request.user)

    args = {
        "listing": listings.objects.get(pk=listing_id),
        "category": listing.category,
        "comments": comments.objects.filter(listing_id=listing_id),
        "is_watched": is_watched,
        "slug": listing.category.slug,
        "form": add_comment(user=request.user),
        "listing_id": listing_id,
        "form": form
    }
    return render(request, "auctions/auction.html", args)


def accounts(request):
    return HttpResponseRedirect(reverse("login"))


# Page that renders the listings of each category
def category(request, slug):
    category = Category.objects.get(slug=slug)
    listing = listings.objects.filter(category=category.id)

    args = {
        'category': category,
        'listings': listing
    }

    return render(request, 'auctions/category.html', args)


# Page that renders the categories on a grid
def categories(request):
    category_list = Category.objects.all()
    args = {
        "category_list": category_list
    }
    return render(request, 'auctions/categories.html', args)


@ login_required
def logout_view(request):
    logout(request)
    return render(request, "auctions/index.html", {
        "message": "Logged out"
    })


@login_required
def add_auction(request):
    if request.method == 'POST':
        form = create_auction(data=request.POST,
                              files=request.FILES, user=request.user)
        if form.is_valid():
            form.instance.user = request.user
            form.save()
            return HttpResponseRedirect(reverse("index"))
    else:
        form = create_auction(user=request.user)
    return render(request, "auctions/add_auction.html", {'form': form})


def media(request):
    return HttpResponseRedirect(reverse("index"))


# Page that renders the watchlisted auctions, (almost 1:1 code from index)
@login_required
def watchlist(request):
    user = request.user
    watchlist = user.watchlist.all()
    imageURL = str(listings.get_image)

    args = {
        'watchlist': watchlist,
        'imageURL': imageURL
    }
    return render(request, 'auctions/watchlist.html', args)


# Adds the auction to the watchlist
@login_required
def watchlist_add(request, listing_id):
    listing = get_object_or_404(listings, pk=listing_id)
    user = request.user
    user.watchlist.add(listing)
    return HttpResponseRedirect(reverse('listing', args=[str(listing_id)]))


# Removes the auction from watchlist
@login_required
def watchlist_remove(request, listing_id):
    listing = get_object_or_404(listings, pk=listing_id)
    user = request.user
    user.watchlist.remove(listing)
    return HttpResponseRedirect(reverse('listing', args=[str(listing_id)]))

# Hell on earth


@login_required
def bids_view(request, listing_id):
    try:
        listing = listings.objects.get(pk=listing_id)
    except listings.DoesNotExist:
        return HttpResponseRedirect(reverse("listing_deleted"))

    eraseAuctionForm = end_auction_form()
    bid_form = add_bid(user=request.user, listing=listing)

    # Check if the listing has ended
    if timezone.now() > listing.end_time:
        # Determine the winner of the auction
        highest_bid = Bids.objects.filter(
            listing=listing).order_by('-amount').first()
        if highest_bid:
            winner = highest_bid.user
            # Update the listing's status in the database
            listing.winner = winner
            listing.ended = True
            listing.save()
            # Redirect everyone to a page that displays who's the winner
            return HttpResponseRedirect(reverse("winner", args=[listing_id]))

    if listing.ended:
        return HttpResponseRedirect(reverse("winner", args=[listing_id]))

    # If the request method is POST, verify who's the one submitting the form
    if request.method == "POST":
        # If the one who's submitting the form, is not the owner, then it's a bid
        if 'place_bid' in request.POST:
            bid_form = add_bid(data=request.POST,
                               user=request.user, listing=listing)
            if bid_form.is_valid():
                bid_form.instance.user = request.user
                bid_form.instance.listing_id = listing_id
                bid_form.save()
                return HttpResponseRedirect(reverse("bids_view", args=[listing_id]))

        # Else, if the owner is the one who submits the form, the auction will end before the estipulated time, therefore highest bidder will win

        elif 'end_auction' in request.POST and request.user == listing.user:
            eraseAuctionForm = end_auction_form(data=request.POST)
            # If the form is valid, the auction will end, and return everyone to the winner page
            if eraseAuctionForm.is_valid():
                listing.ended = True
                listing.save()
                return HttpResponseRedirect(reverse("winner", args=[listing_id]))
            # If this is not the case (impossible using the UI), the page will redirect to the index page
            else:
                return HttpResponseRedirect(reverse("index"))

    # If the request method is not POST, render the page normally and display the delete button if the request.user is also the owner
    else:
        bid_form = add_bid(user=request.user, listing=listing)
        if request.user == listing.user:
            eraseAuctionForm = end_auction_form()

    args = {
        "slug": listing.category,
        "bid_form": bid_form,
        "end_auction_form": eraseAuctionForm,
        "listing": listing,
        "bids": Bids.objects.filter(listing_id=listing_id),
    }

    return render(request, 'auctions/listing_detail.html', args)


@login_required
def winner(request, listing_id):
    # Helper function
    def end_auction(request, listing_id):
        # Delete auction form
        if request.method == "POST":
            eraseAuctionForm = end_auction_form(data=request.POST)
            # If the form is valid, the auction will delete itself, and return everyone to the index page
            if eraseAuctionForm.is_valid():
                listing.delete()
                confirmation = "Auction ended"
                return confirmation
            # If this is not the case (impossible using the UI), the page will redirect to the index page
            else:
                return HttpResponseRedirect(reverse("index"))

    # Bugfix, referencing the variable as None.
    delete_auction = None

    try:
        listing = listings.objects.get(pk=listing_id)
    except listings.DoesNotExist:
        return HttpResponseRedirect(reverse("listing_deleted"))

    # Get highest bid for this listing
    highest_bid = Bids.objects.filter(
        listing_id=listing_id).order_by('-amount').first()

    # Check if someone won
    if highest_bid:
        if request.user == highest_bid.user:
            message = "You won!"
            delete_auction = end_auction_form()
            helper = end_auction(request, listing_id)

            if helper == "Auction ended":
                return HttpResponseRedirect(reverse("index"))

        else:
            message = f'{highest_bid.user} won!'
        if 'message' in request.session:
            message = request.session['message']
            del request.session['message']
    # And if nobody won, check if the owner is the one to open the page, so he can delete it.
    else:
        if request.user == listing.user:
            delete_auction = end_auction_form()
            helper = end_auction(request, listing_id)

            if helper == "Auction ended":
                return HttpResponseRedirect(reverse("index"))

        message = "Nobody won"

    args = {
        "listing": listing,
        "bids": Bids.objects.filter(listing_id=listing_id),
        "highest_bid": highest_bid,
        "message": message,
        "delete_auction": delete_auction,
    }

    return render(request, "auctions/listing_winner.html", args)


def listing_deleted(request):
    return render(request, "auctions/listing_deleted.html")
