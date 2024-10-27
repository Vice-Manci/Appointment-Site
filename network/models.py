from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.exceptions import ValidationError


class User(AbstractUser):
    def __str__(self):
        return f"{self.username}"


class Follow(models.Model):
    user = models.ForeignKey(
        User, related_name='is_followed', on_delete=models.CASCADE)
    follower = models.ForeignKey(
        User, related_name='follows', on_delete=models.CASCADE)

    def clean(self):
        if self.user == self.follower:
            raise ValidationError("You can't follow yourself")

    def __str__(self):
        return f"{self.follower} is following {self.user}."


class Post(models.Model):
    body = models.CharField(max_length=500, blank=False, editable=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    time_posted = models.DateTimeField(auto_now_add=True)
    like = models.ManyToManyField(User, related_name='liked_posts', blank=True)

    class Meta:
        ordering = ('-time_posted',)

    def __str__(self):
        return f"{self.author} posted on {self.time_posted.strftime('%b %d, %Y at %I:%M %p')}."

    def serialize(self, user=None):
        return {
            "id": self.id,
            "body": self.body,
            "author": self.author.username,
            "author_id": f"{self.author.id}",
            "time_posted": self.time_posted.strftime("%b %d, %Y at %I:%M %p"),
            "likes": self.like.count(),
            "liked_by_user": user in self.like.all() if user else False,
        }
