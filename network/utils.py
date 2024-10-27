from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Post


def JSONResponse(request, Posts, **kwargs):
    # Sort the posts in reverse chronological order
    posts = Posts.order_by("-time_posted").all()
    if posts.exists():
        # Create a Paginator instance
        paginator = Paginator(posts, per_page=10)

        # Get the requested page
        page_number = request.GET.get("page", 1)

        try:
            paginated_posts = paginator.page(page_number)
        except (EmptyPage, PageNotAnInteger):
            paginated_posts = paginator.page(1)  # Default to first page

        serialized_posts = [Post.serialize(
            user=request.user) for Post in paginated_posts]

        def showing(posts, paginator_count):
            post_count = 0

            for post in posts:
                post_count += 1

            if post_count > paginator_count:
                return paginator_count
            else:
                return post_count

        response = {
            "showing": showing(posts, paginator.per_page),
            "count": paginator.count,
            "next": paginated_posts.next_page_number() if paginated_posts.has_next() else None,
            "previous": paginated_posts.previous_page_number() if paginated_posts.has_previous() else 0,
            "posts": serialized_posts,
        }

    else:
        if kwargs.get("mode") == "following":
            body = "You have to have an account in order to see this page."
        else:
            body = "There are no posts available right now."
        response = {
            "showing": 1,
            "count": 1,
            "next": None,
            "previous": 0,
            "posts": [
                {
                    "id": "0",
                    "author": "admin",
                    "author_id": "1",
                    "time_posted": "Now",
                    "body": body,
                    "likes": 0,
                },
            ]
        }

    return response
