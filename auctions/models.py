from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
from django.conf import settings

import math


categoryChoices = [
    [0, 'Books'],
    [1, 'Clothing'],
    [2, 'Electronics'],
    [3, 'Furniture'],
    [4, 'Games'],
    [5, 'Movies'],
    [6, 'Music'],
    [7, 'Sports'],
    [8, 'Tickets'],
    [9, 'Toys'],
    [10, 'Vehicles'],
    [11, 'Others']
]


class User(AbstractUser):
    watchlist = models.ManyToManyField(
        'auctions.listings', blank=True, related_name='watchers')

    def __str__(self):
        return f"{self.username}"


class Category(models.Model):
    id = models.IntegerField(primary_key=True, default=0)  # custom primary key
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return f"{self.name}"

    def save(self, *args, **kwargs):
        self.slug = slugify(self.name)
        super(Category, self).save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('category', args=[self.slug])


class listings(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField(max_length=750)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    user = models.ForeignKey(to=User, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='uploads/', blank='True', null='True')
    time_posted = models.DateTimeField(auto_now_add=True)
    bid_increment = models.DecimalField(
        max_digits=10, decimal_places=2, default=0.01)
    end_time = models.DateTimeField(null=True, blank=True)
    ended = models.BooleanField(default=False)
    winner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True,
                               blank=True, on_delete=models.SET_NULL, related_name="winning_bids")

    class Meta:
        ordering = ('-time_posted',)

    def get_image(self):
        if self.image:
            return 'http://127.0.0.1:8000' + self.image.url
        return ''

    def __str__(self):
        return f"{self.id}: {self.title}"


class comments(models.Model):
    user = models.ForeignKey(to=User, on_delete=models.CASCADE)
    listing = models.ForeignKey(listings, on_delete=models.CASCADE)
    comment = models.TextField(max_length=700)
    pub_date = models.DateTimeField(auto_now_add=True)

    def when_published(self):
        now = timezone.now()

        diff = now - self.pub_date

        if diff.days == 0 and diff.seconds >= 0 and diff.seconds < 60:
            seconds = diff.seconds

            if seconds == 1:
                return str(seconds) + "second ago"

            else:
                return str(seconds) + " seconds ago"

        if diff.days == 0 and diff.seconds >= 60 and diff.seconds < 3600:
            minutes = math.floor(diff.seconds/60)

            if minutes == 1:
                return str(minutes) + " minute ago"

            else:
                return str(minutes) + " minutes ago"

        if diff.days == 0 and diff.seconds >= 3600 and diff.seconds < 86400:
            hours = math.floor(diff.seconds/3600)

            if hours == 1:
                return str(hours) + " hour ago"

            else:
                return str(hours) + " hours ago"

        # 1 day to 30 days
        if diff.days >= 1 and diff.days < 30:
            days = diff.days

            if days == 1:
                return str(days) + " day ago"

            else:
                return str(days) + " days ago"

        if diff.days >= 30 and diff.days < 365:
            months = math.floor(diff.days/30)

            if months == 1:
                return str(months) + " month ago"

            else:
                return str(months) + " months ago"

        if diff.days >= 365:
            years = math.floor(diff.days/365)

            if years == 1:
                return str(years) + " year ago"

            else:
                return str(years) + " years ago"

    def __str__(self):
        return "Author: " + self.user.username + ". Auction: " + self.listing.title

    def __repr__(self):
        return "Author: " + self.user.username + ". Auction: " + self.listing.title


class Bids(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='bids')
    listing = models.ForeignKey(listings, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} {self.listing.title} {self.amount}"
