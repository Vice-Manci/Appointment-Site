from django.test import TestCase
from .models import Post, User
# Create your tests here.

dummyText = "Lorem ipsum dolor sit amet consectetur, adipisicing elit. Consectetur impedit officiis quia? Quisquam incidunt saepe sapiente molestiae quae modi eligendi provident blanditiis voluptas laborum alias, consectetur rerum architecto."


class LikeTest(TestCase):
    def setUp(self):
        User.objects.create(username="Ron", password="ron1234")
        User.objects.create(username="Harry", password="supersafepassword")
        Post.objects.create(
            body=dummyText, author=User.objects.get(username="Ron"))

    def testLike(self):
        ron = User.objects.get(username="Ron")
        post = Post.objects.get(author=ron)

        post.like.add(ron)
        self.assertIn(ron, post.like.all())

    def testLikeCount(self):
        ron = User.objects.get(username="Ron")
        harry = User.objects.get(username="Harry")
        post = Post.objects.get(author=ron)

        post.like.add(ron, harry)
        self.assertEqual(post.like.count(), 2)
        post.like.remove(ron)
        self.assertEqual(post.like.count(), 1)

    def testLikeTwice(self):
        ron = User.objects.get(username="Ron")
        post = Post.objects.get(author=ron)

        post.like.add(ron)
        self.assertEqual(post.like.count(), 1)
        post.like.add(ron)
        self.assertEqual(post.like.count(), 1)
